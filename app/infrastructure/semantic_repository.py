"""Local, append-only history of semantic drafts, their checks and their state changes.

It is a file of its own: ``schema-v1.sqlite3`` is a cache that can be rebuilt at any time, this history cannot.
Nothing here approves a definition, and the chat server does not read this file.
"""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from app.infrastructure.schema_catalog import ROOT
from app.infrastructure.schema_repository import canonical, digest


DEFAULT_PATH = ROOT / ".ai-poc/knowledge/semantic-v1.sqlite3"
FORMAT = 1
DRAFT, REVIEW_REQUIRED, INVALID, DEPRECATED = "DRAFT", "REVIEW_REQUIRED", "INVALID", "DEPRECATED"
OPEN = (DRAFT, REVIEW_REQUIRED, INVALID)  # what a newer revision replaces and a check may change
KEYS = {"definition": "id = NEW.id", "revision": "definition_id = NEW.definition_id AND number = NEW.number",
        "validation": "id = NEW.id", "event": "id = NEW.id"}
# INSERT OR REPLACE removes the old row without a DELETE trigger, so an existing key is refused as well.
APPEND_ONLY = "".join(f"""
    CREATE TRIGGER IF NOT EXISTS {table}_no_{action.lower()} BEFORE {action} ON {table} {when}
    BEGIN SELECT RAISE(ABORT, 'append-only'); END;"""
                      for table, key in KEYS.items()
                      for action, when in (("UPDATE", ""), ("DELETE", ""),
                                           ("INSERT", f"WHEN EXISTS (SELECT 1 FROM {table} WHERE {key})")))


class RevisionConflict(Exception):
    """The caller worked from another revision than the latest one. ``latest`` is 0 for an unknown definition."""

    def __init__(self, latest):
        super().__init__(f"최신 개정본은 {latest}번입니다.")
        self.latest = latest


def source_key(source):
    """What stays the same between collections. A live source also carries a version and a time."""
    return source if isinstance(source, str) else [source["kind"], source["id"]]


class SemanticRepository:
    def __init__(self, path=DEFAULT_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            if self._ready(db):
                return
            db.executescript(f"""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS definition (
                    id TEXT PRIMARY KEY, source TEXT NOT NULL, domain TEXT NOT NULL, table_name TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS revision (
                    definition_id TEXT NOT NULL REFERENCES definition(id), number INTEGER NOT NULL, parent INTEGER,
                    payload_hash TEXT NOT NULL, payload TEXT NOT NULL, saved_at TEXT NOT NULL,
                    PRIMARY KEY (definition_id, number)
                );
                CREATE TABLE IF NOT EXISTS validation (
                    id INTEGER PRIMARY KEY, definition_id TEXT NOT NULL, number INTEGER NOT NULL,
                    passed INTEGER NOT NULL, schema_version TEXT NOT NULL, policy_version TEXT NOT NULL,
                    validator_version TEXT NOT NULL, report TEXT NOT NULL, checked_at TEXT NOT NULL,
                    FOREIGN KEY (definition_id, number) REFERENCES revision(definition_id, number)
                );
                CREATE TABLE IF NOT EXISTS event (
                    id INTEGER PRIMARY KEY, definition_id TEXT NOT NULL, number INTEGER NOT NULL,
                    from_status TEXT, to_status TEXT NOT NULL, reason TEXT NOT NULL,
                    validation_id INTEGER REFERENCES validation(id), at TEXT NOT NULL,
                    FOREIGN KEY (definition_id, number) REFERENCES revision(definition_id, number)
                );
                {APPEND_ONLY}
                PRAGMA user_version = {FORMAT};
                COMMIT;
            """)

    @staticmethod
    def _ready(db):
        found, objects = db.execute(
            "SELECT user_version, (SELECT COUNT(*) FROM sqlite_master) FROM pragma_user_version").fetchone()
        if found not in (0, FORMAT) or found == 0 and objects:
            raise ValueError("업무 정의 저장소가 아니거나 지원하지 않는 형식입니다.")
        return found == FORMAT

    def connect(self):
        db = sqlite3.connect(self.path, timeout=4)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @staticmethod
    def definition_id(draft):
        return digest([source_key(draft["source"]), draft["domain"], draft["table"]])[:16]

    def save(self, draft, expected_revision=0):
        """Store a new revision and return ``(definition id, number)``. The latest content again is not a new revision.

        ``expected_revision`` is the latest revision the author has seen, 0 for a new definition.
        """
        key, payload = self.definition_id(draft), canonical(draft)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            latest = _latest(db, key)
            if latest and db.execute("SELECT payload_hash FROM revision WHERE definition_id = ? AND number = ?",
                                     (key, latest)).fetchone()[0] == digest(draft):
                return key, latest
            if latest != expected_revision:
                raise RevisionConflict(latest)
            if not latest:
                db.execute("INSERT INTO definition VALUES (?, ?, ?, ?)",
                           (key, canonical(source_key(draft["source"])), draft["domain"], draft["table"]))
            number = latest + 1
            db.execute("INSERT INTO revision VALUES (?, ?, ?, ?, ?, ?)",
                       (key, number, latest or None, digest(draft), payload, _now()))
            _event(db, key, number, None, DRAFT, "saved")
            if latest and (status := _status(db, key, latest)) in OPEN:
                _event(db, key, latest, status, DEPRECATED, f"replaced by {number}")
        return key, number

    def record(self, key, number, report):
        """Store a check of the latest revision and return its state after the check."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            latest = _latest(db, key)
            if not latest or latest != number:
                raise RevisionConflict(latest)
            before = _status(db, key, number)
            if before not in OPEN:
                raise ValueError(f"{before} 상태는 이 검사로 바꿀 수 없습니다.")
            validation = db.execute(
                "INSERT INTO validation(definition_id, number, passed, schema_version, policy_version, validator_version,"
                " report, checked_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (key, number, not report["blocking"], report["schema_version"], report["policy_version"],
                 report["validator_version"], canonical(report), _now())).lastrowid
            after = INVALID if report["blocking"] else REVIEW_REQUIRED
            if after != before:
                _event(db, key, number, before, after, "checked", validation)
        return after

    def latest(self):
        """The latest revision of every definition, without its content."""
        with closing(self.connect()) as db:
            rows = db.execute("SELECT id, domain, table_name FROM definition ORDER BY domain, table_name, id").fetchall()
            return [{"id": key, "domain": domain, "table": table, "revision": (number := _latest(db, key)),
                     "status": _status(db, key, number)} for key, domain, table in rows]

    def load(self, key, number):
        with closing(self.connect()) as db:
            row = db.execute("SELECT payload FROM revision WHERE definition_id = ? AND number = ?", (key, number)).fetchone()
        return json.loads(row[0]) if row else None

    def history(self, key):
        """Every revision with its checks and state changes, oldest first."""
        with closing(self.connect()) as db:
            revisions = [{"revision": number, "parent": parent, "hash": payload_hash, "saved_at": saved_at,
                          "status": _status(db, key, number), "validations": [], "events": []}
                         for number, parent, payload_hash, saved_at in db.execute(
                             "SELECT number, parent, payload_hash, saved_at FROM revision WHERE definition_id = ?"
                             " ORDER BY number", (key,)).fetchall()]
            for item in revisions:
                where = (key, item["revision"])
                item["validations"] = [{"checked_at": at, "passed": bool(passed), "report": json.loads(report)}
                                       for at, passed, report in db.execute(
                                           "SELECT checked_at, passed, report FROM validation"
                                           " WHERE definition_id = ? AND number = ? ORDER BY id", where)]
                item["events"] = [{"at": at, "from": before, "to": after, "reason": reason}
                                  for at, before, after, reason in db.execute(
                                      "SELECT at, from_status, to_status, reason FROM event"
                                      " WHERE definition_id = ? AND number = ? ORDER BY id", where)]
        return revisions


def _now():
    return datetime.now(timezone.utc).isoformat()


def _latest(db, key):
    return db.execute("SELECT COALESCE(MAX(number), 0) FROM revision WHERE definition_id = ?", (key,)).fetchone()[0]


def _status(db, key, number):
    """The state is the last event, so it can never disagree with the history."""
    return db.execute("SELECT to_status FROM event WHERE definition_id = ? AND number = ? ORDER BY id DESC LIMIT 1",
                      (key, number)).fetchone()[0]


def _event(db, key, number, before, after, reason, validation=None):
    db.execute("INSERT INTO event(definition_id, number, from_status, to_status, reason, validation_id, at)"
               " VALUES (?, ?, ?, ?, ?, ?, ?)", (key, number, before, after, reason, validation, _now()))

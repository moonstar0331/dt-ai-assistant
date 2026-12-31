"""Local, append-only history of semantic drafts, their checks and their state changes.

It is a file of its own: ``schema-v1.sqlite3`` is a cache that can be rebuilt at any time, this history cannot.
Only ``approve`` makes a revision active, and it needs a person. Chat answers do not read this file yet.
"""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3

from app.infrastructure.schema_catalog import ROOT
from app.infrastructure.schema_repository import canonical, digest


DEFAULT_PATH = ROOT / ".ai-poc/knowledge/semantic-v1.sqlite3"
FORMAT = 2
DRAFT, REVIEW_REQUIRED, APPROVED = "DRAFT", "REVIEW_REQUIRED", "APPROVED"
INVALID, DEPRECATED = "INVALID", "DEPRECATED"
OPEN = (DRAFT, REVIEW_REQUIRED, INVALID)  # what a newer revision replaces and a check may change
KEYS = {"definition": "id = NEW.id", "revision": "definition_id = NEW.definition_id AND number = NEW.number",
        "validation": "id = NEW.id", "event": "id = NEW.id"}
# INSERT OR REPLACE removes the old row without a DELETE trigger, so an existing key is refused as well.
APPEND_ONLY = [f"""CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} {when}
                   BEGIN SELECT RAISE(ABORT, 'append-only'); END"""
               for table, key in KEYS.items()
               for action, when in (("UPDATE", ""), ("DELETE", ""),
                                    ("INSERT", f"WHEN EXISTS (SELECT 1 FROM {table} WHERE {key})"))]
# The statements that lead from each format to the next one. Older files are upgraded in place.
UPGRADES = [
    ["""CREATE TABLE definition (
            id TEXT PRIMARY KEY, source TEXT NOT NULL, domain TEXT NOT NULL, table_name TEXT NOT NULL)""",
     """CREATE TABLE revision (
            definition_id TEXT NOT NULL REFERENCES definition(id), number INTEGER NOT NULL, parent INTEGER,
            payload_hash TEXT NOT NULL, payload TEXT NOT NULL, saved_at TEXT NOT NULL,
            PRIMARY KEY (definition_id, number))""",
     """CREATE TABLE validation (
            id INTEGER PRIMARY KEY, definition_id TEXT NOT NULL, number INTEGER NOT NULL,
            passed INTEGER NOT NULL, schema_version TEXT NOT NULL, policy_version TEXT NOT NULL,
            validator_version TEXT NOT NULL, report TEXT NOT NULL, checked_at TEXT NOT NULL,
            FOREIGN KEY (definition_id, number) REFERENCES revision(definition_id, number))""",
     """CREATE TABLE event (
            id INTEGER PRIMARY KEY, definition_id TEXT NOT NULL, number INTEGER NOT NULL,
            from_status TEXT, to_status TEXT NOT NULL, reason TEXT NOT NULL,
            validation_id INTEGER REFERENCES validation(id), at TEXT NOT NULL,
            FOREIGN KEY (definition_id, number) REFERENCES revision(definition_id, number))""",
     *APPEND_ONLY],
    # The platform member id of the person who acted. Commands leave it empty.
    ["ALTER TABLE event ADD COLUMN member_id INTEGER",
     """CREATE TABLE active (
            definition_id TEXT PRIMARY KEY, number INTEGER NOT NULL, validation_id INTEGER NOT NULL REFERENCES validation(id),
            FOREIGN KEY (definition_id, number) REFERENCES revision(definition_id, number))"""],
]


class RevisionConflict(Exception):
    """The caller worked from another revision than the latest one. ``latest`` is 0 for an unknown definition."""

    def __init__(self, latest):
        super().__init__(f"최신 개정본은 {latest}번입니다.")
        self.latest = latest


class NotReviewable(Exception):
    """The state of the revision does not allow this decision."""


def source_key(source):
    """What stays the same between collections. A live source also carries a version and a time."""
    return source if isinstance(source, str) else [source["kind"], source["id"]]


class SemanticRepository:
    def __init__(self, path=DEFAULT_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            if self._format(db) == FORMAT:
                return
            with db:
                db.execute("BEGIN IMMEDIATE")
                for number, statements in enumerate(UPGRADES[self._format(db):], self._format(db) + 1):
                    for statement in statements:
                        db.execute(statement)
                    db.execute(f"PRAGMA user_version = {number}")

    @staticmethod
    def _format(db):
        found, objects = db.execute(
            "SELECT user_version, (SELECT COUNT(*) FROM sqlite_master) FROM pragma_user_version").fetchone()
        if not 0 <= found <= FORMAT or found == 0 and objects:
            raise ValueError("업무 정의 저장소가 아니거나 지원하지 않는 형식입니다.")
        return found

    def connect(self):
        db = sqlite3.connect(self.path, timeout=4)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @staticmethod
    def definition_id(draft):
        return digest([source_key(draft["source"]), draft["domain"], draft["table"]])[:16]

    def save(self, draft, expected_revision=0, member_id=None, report=None):
        """Store a new revision and return ``(definition id, number)``. The latest content again is not a new revision.

        ``expected_revision`` is the latest revision the author has seen, 0 for a new definition. With ``report`` the
        check of the draft is stored in the same transaction.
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
            _event(db, key, number, None, DRAFT, "saved", member_id=member_id)
            if latest and (status := _status(db, key, latest)) in OPEN:
                _event(db, key, latest, status, DEPRECATED, f"replaced by {number}")
            if report is not None:
                _checked(db, key, number, report)
        return key, number

    def record(self, key, number, report):
        """Store a check of the latest or the active revision and return its state after the check."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            latest = _latest(db, key)
            if not latest or number not in (latest, _active(db, key)):
                raise RevisionConflict(latest)
            return _checked(db, key, number, report)

    def approve(self, key, number, report, member_id, note):
        """Approve the latest revision with a check made just now, and make it the active one in the same transaction."""
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            latest, active = _latest(db, key), _active(db, key)
            if not latest or latest != number:
                raise RevisionConflict(latest)
            before = _status(db, key, number)
            if before != REVIEW_REQUIRED:
                raise NotReviewable(before)
            validation = _validation(db, key, number, report)
            if report["blocking"]:
                _event(db, key, number, before, INVALID, "checked", validation)
                return INVALID
            _event(db, key, number, before, APPROVED, note, validation, member_id)
            if active:
                _event(db, key, active, APPROVED, DEPRECATED, f"replaced by {number}")
            db.execute("INSERT INTO active VALUES (?, ?, ?) ON CONFLICT (definition_id) DO UPDATE"
                       " SET number = excluded.number, validation_id = excluded.validation_id", (key, number, validation))
        return APPROVED

    def send_back(self, key, number, seen, member_id, note):
        """Reject a revision under review, or withdraw the approval of the active one.

        ``seen`` is the state the person decided on. A late rejection must not undo an approval made in the meantime.
        """
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            latest, active = _latest(db, key), _active(db, key)
            if not latest or number not in (latest, active):
                raise RevisionConflict(latest)
            before = _status(db, key, number)
            if before != seen or before not in (REVIEW_REQUIRED, APPROVED):
                raise NotReviewable(before)
            after = DRAFT if number == latest else DEPRECATED
            _event(db, key, number, before, after, note, member_id=member_id)
            if number == active:
                db.execute("DELETE FROM active WHERE definition_id = ?", (key,))
        return after

    def latest(self):
        """The latest revision of every definition, without its content."""
        with closing(self.connect()) as db:
            rows = db.execute("SELECT id, domain, table_name FROM definition ORDER BY domain, table_name, id").fetchall()
            return [{"id": key, "domain": domain, "table": table, "revision": (number := _latest(db, key)),
                     "status": _status(db, key, number), "active": _active(db, key)} for key, domain, table in rows]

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
                item["events"] = [{"at": at, "from": before, "to": after, "reason": reason, "member": member}
                                  for at, before, after, reason, member in db.execute(
                                      "SELECT at, from_status, to_status, reason, member_id FROM event"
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


def _active(db, key):
    row = db.execute("SELECT number FROM active WHERE definition_id = ?", (key,)).fetchone()
    return row[0] if row else None


def _returned(db, key, number):
    return db.execute("SELECT from_status FROM event WHERE definition_id = ? AND number = ? ORDER BY id DESC LIMIT 1",
                      (key, number)).fetchone()[0] is not None


def _checked(db, key, number, report):
    before = _status(db, key, number)
    validation = _validation(db, key, number, report)
    if before == DRAFT and _returned(db, key, number):
        return before  # a person sent it back, so only a new revision can be reviewed again
    after = INVALID if report["blocking"] else APPROVED if before == APPROVED else REVIEW_REQUIRED
    if after != before:
        _event(db, key, number, before, after, "checked", validation)
        if number == _active(db, key):
            db.execute("DELETE FROM active WHERE definition_id = ?", (key,))
    return after


def _validation(db, key, number, report):
    return db.execute(
        "INSERT INTO validation(definition_id, number, passed, schema_version, policy_version, validator_version,"
        " report, checked_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (key, number, not report["blocking"], report["schema_version"], report["policy_version"],
         report["validator_version"], canonical(report), _now())).lastrowid


def _event(db, key, number, before, after, reason, validation=None, member_id=None):
    db.execute("INSERT INTO event(definition_id, number, from_status, to_status, reason, validation_id, at, member_id)"
               " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
               (key, number, before, after, reason, validation, _now(), member_id))

"""Local storage for scoped schema metadata and reusable embedding vectors."""

from contextlib import closing
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from app.infrastructure.schema_catalog import ROOT


DEFAULT_PATH = ROOT / ".ai-poc/knowledge/schema-v1.sqlite3"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


class SchemaRepository:
    def __init__(self, path=DEFAULT_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS snapshot (
                    source TEXT PRIMARY KEY, version TEXT NOT NULL, metadata TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY, source TEXT NOT NULL, version TEXT NOT NULL,
                    collected_at TEXT NOT NULL, changes TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS document (
                    source TEXT NOT NULL, id TEXT NOT NULL, model TEXT NOT NULL,
                    fingerprint TEXT NOT NULL, content TEXT NOT NULL, vector BLOB NOT NULL,
                    PRIMARY KEY (source, id)
                );
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=4)
        db.execute("PRAGMA secure_delete = ON")
        return db

    def load(self, source):
        with closing(self.connect()) as db:
            row = db.execute("SELECT metadata FROM snapshot WHERE source = ?", (source,)).fetchone()
        return json.loads(row[0]) if row else None

    def vectors(self, source, model):
        with closing(self.connect()) as db:
            rows = db.execute("SELECT id, fingerprint, vector FROM document WHERE source = ? AND model = ?",
                              (source, model))
            return {key: (fingerprint, vector) for key, fingerprint, vector in rows}

    def publish(self, source, metadata, model, documents):
        """Replace the current facts and index together. History keeps only the version and change summary."""
        version = digest(metadata)
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT version, metadata FROM snapshot WHERE source = ?", (source,)).fetchone()
            if not current or current[0] != version:
                previous = json.loads(current[1]) if current else {"tables": {}, "relations": []}
                before, after = previous["tables"], metadata["tables"]
                changes = {"added": sorted(after.keys() - before.keys()), "removed": sorted(before.keys() - after.keys()),
                           "changed": sorted(key for key in before.keys() & after.keys() if before[key] != after[key]),
                           "relationsChanged": previous["relations"] != metadata["relations"]}
                db.execute("INSERT INTO history(source, version, collected_at, changes) VALUES (?, ?, ?, ?)",
                           (source, version, datetime.now(timezone.utc).isoformat(), canonical(changes)))
                db.execute("INSERT OR REPLACE INTO snapshot VALUES (?, ?, ?)", (source, version, canonical(metadata)))
            previous_docs = dict(db.execute("SELECT id, fingerprint FROM document WHERE source = ?", (source,)))
            db.executemany("DELETE FROM document WHERE source = ? AND id = ?",
                           [(source, key) for key in previous_docs.keys() - documents.keys()])
            db.executemany("INSERT OR REPLACE INTO document VALUES (?, ?, ?, ?, ?, ?)",
                           [(source, key, model, fingerprint, content, vector)
                            for key, (fingerprint, content, vector) in documents.items()
                            if previous_docs.get(key) != fingerprint])
        return version

"""Publish coherent source snapshots for the planner and the management view."""

from collections.abc import Callable
from copy import copy
from dataclasses import dataclass, replace
from sqlite3 import Error as StorageError
from threading import Event, Lock, Thread

from app.api.assistant_inspector import AssistantInspector
from app.infrastructure.postgres_schema import PostgresUnavailable
from app.retrieval.schema_knowledge import SchemaKnowledge


@dataclass(frozen=True)
class SchemaSnapshot:
    plan: Callable[..., dict]
    inspector: AssistantInspector
    status: str = "ready"


class LiveSchema:
    def __init__(self, connector, scope, make_plan, *, statistics_enabled, refresh_seconds,
                 repository=None, encoder=None):
        self.connector = connector
        self.scope = scope
        self.make_plan = make_plan
        self.statistics_enabled = statistics_enabled
        self.refresh_seconds = refresh_seconds
        self.repository = repository
        self.encoder = encoder
        self.stop = Event()
        self.refresh_lock = Lock()
        self.worker = Thread(target=self.watch, name="postgres-schema", daemon=True)
        empty_erd = {"tables": [], "relations": [], "source": {
            "id": connector.source_id, "kind": "postgres", "version": None,
            "collectedAt": None, "status": "unavailable"}}
        self.empty = self.build(empty_erd, "unavailable")
        self.current = self.empty

    def build(self, erd, status="ready"):
        schema = SchemaKnowledge.load(live_erd=erd, live_scope=self.scope)
        if status == "ready" and self.repository is not None:
            schema.build_index(self.repository, self.encoder, "postgres:" + self.connector.source_id)
        view = AssistantInspector(schema, live_erd=erd, statistics_enabled=self.statistics_enabled)
        return SchemaSnapshot(self.make_plan(schema), view, status)

    def refresh(self):
        if not self.refresh_lock.acquire(blocking=False):
            return self.current
        try:
            erd = self.connector.read(self.scope)
            version = erd["source"].get("version")
            if (version and self.current.status == "ready"
                    and version == self.current.inspector.catalog["source"]["version"]):
                view = copy(self.current.inspector)
                view.catalog = {**view.catalog, "source": erd["source"]}
                self.current = replace(self.current, inspector=view)
            else:
                self.current = self.build(erd)
        except (PostgresUnavailable, StorageError, OSError, ValueError, RuntimeError):
            old = self.current
            if old.status != "unavailable":
                self.current = SchemaSnapshot(self.empty.plan, old.inspector, "stale")
        finally:
            self.refresh_lock.release()
        return self.current

    def watch(self):
        while not self.stop.wait(self.refresh_seconds):
            self.refresh()

    def __enter__(self):
        self.refresh()
        self.worker.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.worker.join(timeout=9)

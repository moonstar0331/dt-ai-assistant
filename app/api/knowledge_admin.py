"""Review of stored semantic drafts by an administrator. The caller has already verified the session.

A draft is checked against the approved DDL that it was made from, not against the database the chat server reads.
"""

from copy import deepcopy
from http import HTTPStatus
import re
import sqlite3
import sys

from app.infrastructure.schema_repository import canonical, digest
from app.infrastructure.schema_scope import load_scope
from app.infrastructure.semantic_repository import (APPROVED, DEFAULT_PATH, NotReviewable, RevisionConflict,
                                                    SemanticRepository)
from app.retrieval.schema_knowledge import SchemaKnowledge
from app.retrieval.semantic_generator import LANGUAGES, describe, park_evidence, review_questions
from app.retrieval.semantic_layer import trilingual
from app.retrieval.semantic_validator import check_shape, validate
from app.retrieval.vocabulary import Vocabulary


ERROR_STATUS = {"invalid_input": HTTPStatus.BAD_REQUEST, "not_found": HTTPStatus.NOT_FOUND,
                "revision_conflict": HTTPStatus.CONFLICT, "report_changed": HTTPStatus.CONFLICT,
                "not_reviewable": HTTPStatus.CONFLICT, "unchanged": HTTPStatus.CONFLICT,
                "unavailable": HTTPStatus.SERVICE_UNAVAILABLE}
FIELDS = {"list": set(), "detail": {"id"}, "save": {"id", "revision", "changes"},
          "approve": {"id", "revision", "report", "note"}, "send-back": {"id", "revision", "status", "note"},
          "check": {"id", "revision"}}
CHANGES = {"title", "aliases", "fields", "dimensions", "spatialField", "metrics"}
MAX_TEXT, MAX_NOTE = 200, 500
CONTROL = re.compile(r"[\x00-\x1f\x7f\ud800-\udfff]")
LINES = re.compile(r"[\t\r\n]")


class KnowledgeError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class KnowledgeAdmin:
    def __init__(self, path=DEFAULT_PATH, load=lambda: (SchemaKnowledge.load(), load_scope(), Vocabulary())):
        self.path = path
        self.load = load

    def run(self, action, payload, member_id):
        if action not in FIELDS:
            raise KnowledgeError("not_found")
        if (not isinstance(payload, dict) or payload.keys() != FIELDS[action]
                or "id" in payload and not isinstance(payload["id"], str)
                or "revision" in payload and type(payload["revision"]) is not int):
            raise KnowledgeError("invalid_input")
        try:
            if not self.path.is_file():
                if action == "list":
                    return {"definitions": []}
                raise KnowledgeError("not_found")
            repository = SemanticRepository(self.path)
            if action == "list":
                return {"definitions": repository.latest()}
            item = next((item for item in repository.latest() if item["id"] == payload["id"]), None)
            if item is None:
                raise KnowledgeError("not_found")
            if action == "detail":
                return self.detail(repository, item)
            if action == "save":
                self.save(repository, item, payload, member_id)
            elif action == "check":
                repository.record(item["id"], payload["revision"],
                                  self.report(repository, item["id"], payload["revision"]))
            else:
                note = text(payload["note"], MAX_NOTE, multiline=True)
                if action == "approve":
                    self.approve(repository, item, payload, member_id, note)
                else:
                    repository.send_back(item["id"], payload["revision"], payload["status"], member_id, note)
            return {"ok": True}
        except RevisionConflict as error:
            raise KnowledgeError("revision_conflict") from error
        except NotReviewable as error:
            raise KnowledgeError("not_reviewable") from error
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
            # KeyError, TypeError: a draft that was stored before the shape check covered the part.
            print(f"Knowledge admin failed ({type(error).__name__})", file=sys.stderr)
            raise KnowledgeError("unavailable") from error

    def report(self, repository, key, number):
        draft = repository.load(key, number)
        if draft is None:
            raise KnowledgeError("revision_conflict")
        return validate(draft, *self.load())

    def detail(self, repository, item):
        draft = repository.load(item["id"], item["revision"])
        schema, scope, vocabulary = self.load()
        report = validate(draft, schema, scope, vocabulary)
        history = repository.history(item["id"])
        parent = history[item["revision"] - 1]["parent"]
        facts, proposal = draft["facts"], draft["proposal"]
        return {
            **item, "source": draft["source"], "model": draft["model"]["id"], "createdAt": draft["created_at"],
            "title": proposal["title"], "aliases": proposal["aliases"], "description": proposal["description"],
            "dimensions": proposal["dimensions"], "spatialField": proposal["spatial_field"],
            "metrics": proposal["metrics"], "metricOptions": list(park_evidence(schema, draft["table"])[1].values()),
            "primaryKey": facts["primary_key"], "uniqueKeys": facts["unique_keys"], "relations": facts["relations"],
            "fields": [{"name": name, "type": fact["type"], "comment": fact.get("comment"), "spatial": bool(fact.get("spatial")),
                        **{key: proposal["fields"].get(name, {}).get(key) for key in ("label", "role", "source", "inferred")}}
                       for name, fact in facts["fields"].items()],
            "report": {"id": digest(report), "blocking": report["blocking"], "review": report["review"]},
            "changes": difference(repository.load(item["id"], parent), draft) if parent else [],
            "history": [{"revision": entry["revision"], "status": entry["status"], "savedAt": entry["saved_at"],
                         "events": entry["events"],
                         "checks": [{"at": check["checked_at"], "passed": check["passed"],
                                     "schemaVersion": check["report"]["schema_version"][:12],
                                     "blocking": len(check["report"]["blocking"]), "review": len(check["report"]["review"])}
                                    for check in entry["validations"]]} for entry in reversed(history)],
        }

    def save(self, repository, item, payload, member_id):
        if payload["revision"] != item["revision"]:
            raise KnowledgeError("revision_conflict")
        before = repository.load(item["id"], item["revision"])
        schema, scope, vocabulary = self.load()
        draft = edited(before, payload["changes"], park_evidence(schema, before["table"])[1])
        if canonical(draft) == canonical(before):
            raise KnowledgeError("unchanged")
        report = validate(draft, schema, scope, vocabulary)
        repository.save(draft, payload["revision"], member_id, report)

    def approve(self, repository, item, payload, member_id, note):
        if payload["revision"] != item["revision"]:
            raise KnowledgeError("revision_conflict")
        report = self.report(repository, item["id"], item["revision"])
        # The person must have seen these findings, not the ones from before a schema or rule change.
        if payload["report"] != digest(report):
            raise KnowledgeError("report_changed")
        if repository.approve(item["id"], item["revision"], report, member_id, note) != APPROVED:
            raise KnowledgeError("not_reviewable")


def text(value, limit=MAX_TEXT, *, multiline=False):
    if (not isinstance(value, str) or not 0 < len(value.strip()) <= limit
            or CONTROL.search(LINES.sub("", value) if multiline else value)):
        raise KnowledgeError("invalid_input")
    return value.strip()


def labels(value, *, partial=False):
    """The three languages, each with a text. With ``partial`` a language may be left out."""
    if (not isinstance(value, dict) or not value.keys() <= set(LANGUAGES)
            or not partial and value.keys() != set(LANGUAGES)):
        raise KnowledgeError("invalid_input")
    return {lang: text(value[lang]) for lang in LANGUAGES if lang in value}


def edited(draft, changes, evidence):
    """Apply the choices a person may make. The facts, the metric rules and the sources cannot be sent."""
    if not isinstance(changes, dict) or not changes or not changes.keys() <= CHANGES:
        raise KnowledgeError("invalid_input")
    result = deepcopy(draft)
    proposal, fields = result["proposal"], result["proposal"]["fields"]
    if "title" in changes:
        proposal["title"] = labels(changes["title"])
    if "aliases" in changes:
        proposal["aliases"] = labels(changes["aliases"], partial=True)
    if "fields" in changes:
        if not isinstance(changes["fields"], dict) or not changes["fields"].keys() <= fields.keys():
            raise KnowledgeError("invalid_input")
        for name, value in changes["fields"].items():
            label = labels(value)
            if {lang: (fields[name]["label"] or {}).get(lang) for lang in LANGUAGES} != label:
                fields[name].update(label=label, source="manual", inferred=False)
    if "dimensions" in changes:
        names = changes["dimensions"]
        if (not isinstance(names, list) or len(names) > 3 or not all(isinstance(name, str) for name in names)
                or len(set(names)) != len(names)):
            raise KnowledgeError("invalid_input")
        proposal["dimensions"] = names
    if "spatialField" in changes:
        if changes["spatialField"] is not None and changes["spatialField"] not in list(fields):
            raise KnowledgeError("invalid_input")
        proposal["spatial_field"] = changes["spatialField"]
    if "metrics" in changes:
        names = changes["metrics"]
        if (not isinstance(names, list) or not all(isinstance(name, str) and name in evidence for name in names)
                or len(set(names)) != len(names)):
            raise KnowledgeError("invalid_input")
        kept = {metric["id"]: metric for metric in proposal["metrics"]}
        proposal["metrics"] = [kept.get(name, evidence[name]) for name in names]
    spatial = proposal["spatial_field"]
    # The description names these columns, so each needs a label.
    if not trilingual(proposal["title"]) or any(name not in fields or not trilingual(fields[name]["label"])
           for name in [*proposal["dimensions"], *([spatial] if spatial else [])]):
        raise KnowledgeError("invalid_input")
    if canonical(proposal) != canonical(draft["proposal"]):
        proposal["description"] = describe(proposal["title"], fields, proposal["dimensions"], spatial)
        result["review"] = review_questions(draft["domain"], evidence, proposal["metrics"], fields, spatial)
    check_shape(result)
    return result


def difference(before, after):
    """What a revision changed, as (path, before, after)."""
    def flat(draft):
        proposal = draft["proposal"]
        values = {"dimensions": proposal["dimensions"], "spatialField": proposal["spatial_field"],
                  "metrics": [metric["id"] for metric in proposal["metrics"]]}
        for key, texts in (("title", proposal["title"]), ("aliases", proposal["aliases"]),
                           *((f"fields.{name}", field["label"] or {}) for name, field in proposal["fields"].items())):
            values |= {f"{key}.{lang}": texts.get(lang) for lang in LANGUAGES}
        values["facts"] = digest(draft["facts"])[:12]
        return values

    old, new = flat(before), flat(after)
    return [{"path": path, "before": old.get(path), "after": new.get(path)}
            for path in dict.fromkeys([*old, *new]) if old.get(path) != new.get(path)]

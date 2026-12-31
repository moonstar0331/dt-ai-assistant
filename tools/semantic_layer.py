"""Check semantic definitions against the platform DDL, and check and store review drafts.

Without a command: compare knowledge/semantics/domains with the DDL (--ddl for another file).
  check FILE [--ddl DDL]     check a draft without storing anything
  import FILE [--expect N]   store a draft as a new revision and check it; N is the latest revision you have seen
  list                       the latest revision and state of every stored definition
  history ID                 revisions, checks and state changes of one definition
  revalidate [ID]            check the stored definitions again with the current schema
"""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

if not __package__:
    import _bootstrap  # noqa: F401

from app.infrastructure.schema_scope import load_scope
from app.infrastructure.semantic_repository import DEFAULT_PATH, RevisionConflict, SemanticRepository
from app.retrieval.card_format import unique_object
from app.retrieval.schema_knowledge import SchemaKnowledge
from app.retrieval.semantic_layer import main as compare_domains
from app.retrieval.semantic_validator import check_shape, validate
from app.retrieval.vocabulary import Vocabulary

COMMANDS = ("check", "import", "list", "history", "revalidate")
MAX_BYTES = 1024 * 1024


def read_draft(path):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("초안 파일이 너무 큽니다.")
    draft = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    check_shape(draft)
    return draft


def show(report):
    for kind, label in (("blocking", "차단"), ("review", "검토")):
        for item in report[kind]:
            print(f"  [{label}] {item['path']}: {item['message']}")


def run(args):
    if args.command == "check":
        draft = read_draft(args.file)
        report = validate(draft, SchemaKnowledge.load(ddl_path=args.ddl), load_scope(), Vocabulary())
        print(f"{draft['domain']} {draft['table']} · 차단 {len(report['blocking'])} · 검토 {len(report['review'])} (저장하지 않음)")
        show(report)
        return int(bool(report["blocking"]))
    if args.command == "import":
        draft = read_draft(args.file)
        # Check with the approved DDL only: a stored state must not depend on a file someone passed once.
        report = validate(draft, SchemaKnowledge.load(), load_scope(), Vocabulary())
        repository = SemanticRepository(args.store)
        key, number = repository.save(draft, args.expect)
        return record(repository, key, number, draft["table"], report)
    if not args.store.is_file():
        raise ValueError("저장된 정의가 없습니다.")
    repository = SemanticRepository(args.store)
    if args.command == "list":
        for item in repository.latest():
            active = f"  활성 {item['active']}" if item["active"] else ""
            print(f"{item['id']}  {item['domain']:<16} {item['table']:<32} 개정본 {item['revision']}  {item['status']}{active}")
        return 0
    if args.command == "history":
        revisions = repository.history(args.id)
        if not revisions:
            raise ValueError("저장된 정의가 없습니다.")
        for item in revisions:
            print(f"개정본 {item['revision']} · {item['status']} · {item['saved_at']} · {item['hash'][:12]}")
            for event in item["events"]:
                print(f"  {event['at']} {event['from'] or '-'} → {event['to']} ({event['reason']})")
            for check in item["validations"]:
                report = check["report"]
                print(f"  {check['checked_at']} 검사 {'통과' if check['passed'] else '실패'} · 스키마 {report['schema_version'][:12]}"
                      f" · 차단 {len(report['blocking'])} · 검토 {len(report['review'])}")
        return 0
    # An approved revision stays in use while a newer draft waits, so both are checked.
    targets = [(item["id"], number) for item in repository.latest() if args.id in (None, item["id"])
               for number in sorted({item["revision"], item["active"] or item["revision"]})]
    if args.id and not targets:
        raise ValueError("저장된 정의가 없습니다.")
    schema, scope, vocabulary, failed = SchemaKnowledge.load(), load_scope(), Vocabulary(), 0
    for key, number in targets:
        draft = repository.load(key, number)
        failed += record(repository, key, number, draft["table"], validate(draft, schema, scope, vocabulary))
    return int(failed > 0)


def record(repository, key, number, table, report):
    try:
        status = repository.record(key, number, report)
    except RevisionConflict as error:
        print(f"{key} {table} 개정본 {number} · 검사하는 동안 개정본 {error.latest}이(가) 저장되어 결과를 기록하지 않았습니다.",
              file=sys.stderr)
        return 1
    print(f"{key} {table} 개정본 {number} · {status} · 차단 {len(report['blocking'])} · 검토 {len(report['review'])}")
    show(report)
    return int(bool(report["blocking"]))


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in (*COMMANDS, "-h", "--help"):
        return compare_domains()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in COMMANDS:
        command = commands.add_parser(name)
        if name in ("check", "import"):
            command.add_argument("file", type=Path)
        if name == "check":
            command.add_argument("--ddl", type=Path)
        else:
            command.add_argument("--store", type=Path, default=DEFAULT_PATH)
        if name == "import":
            command.add_argument("--expect", type=int, default=0)
        if name in ("history", "revalidate"):
            command.add_argument("id", nargs="?" if name == "revalidate" else None)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # a Korean Windows pipe cannot encode Arabic
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        return run(args)
    except RevisionConflict as error:
        print(f"저장하지 않았습니다. {error} 내용을 확인한 뒤 --expect {error.latest}로 다시 실행하세요.", file=sys.stderr)
    except (OSError, ValueError, RecursionError, sqlite3.Error) as error:
        print(f"실패: {error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())

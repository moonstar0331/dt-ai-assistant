"""Draft semantic domain files from the vocabulary or run isolated local authoring with --generate.

Inputs (tools/authoring/translations/):
  comments.tsv  DDL comment -> en, ar (and an optional ko replacement); comments are Korean, so they are the ko source.
  words.tsv     word -> ko, en, ar (optional 5th column `tail`: stays at the end of an Arabic phrase)
  names.tsv     column name -> space-separated words, for names that cannot be split automatically
  tables.tsv    table -> ko, en, ar title
  aliases.tsv   domain -> search aliases separated by |

A label comes from the column comment when there is one, otherwise from the name rules. Each label records which one
produced it in `by`. Existing domain files are never overwritten unless --force is given.
The local model mode only writes review drafts under .ai-poc/knowledge/drafts.
"""

import argparse
from hashlib import file_digest
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.infrastructure.schema_catalog import ROOT  # noqa: E402
from app.infrastructure.schema_scope import SCOPE_PATH, build_catalog, load_scope  # noqa: E402
from app.llm.llama_server import MODELS  # noqa: E402
from app.retrieval.semantic_layer import DOMAINS  # noqa: E402

TRANSLATIONS = Path(__file__).resolve().with_name("translations")
LANGS = ("ko", "en", "ar")
LIMITS = {
    "ko": "테이블 정의의 컬럼 이름과 코멘트를 번역해 항목 의미를 설명합니다. 실제 데이터 범위, 행 수, 개별 기록과 원본 갱신일은 이 설명으로 확인할 수 없습니다.",
    "en": "This describes field meanings translated from the table column names and comments. It does not establish data coverage, row counts, individual records, or the source refresh date.",
    "ar": "يشرح هذا الوصف معاني الحقول المترجمة من أسماء أعمدة الجدول وتعليقاتها. ولا يحدد نطاق البيانات الفعلي أو عدد الصفوف أو السجلات الفردية أو تاريخ تحديث المصدر.",
}


def read_tsv(name, columns):
    rows = {}
    for number, line in enumerate((TRANSLATIONS / name).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if not 2 <= len(cells) <= columns or not all(cell.strip() for cell in cells[:2]):
            raise ValueError(f"{name}:{number}: 열 구성이 올바르지 않습니다.")
        if cells[0] in rows:
            raise ValueError(f"{name}:{number}: {cells[0]!r}이(가) 중복됩니다.")
        rows[cells[0]] = [cell.strip() for cell in cells[1:]]
    return rows


class Vocabulary:
    def __init__(self):
        self.comments = read_tsv("comments.tsv", 4)
        self.words = read_tsv("words.tsv", 5)
        self.names = read_tsv("names.tsv", 2)
        self.tables = read_tsv("tables.tsv", 4)
        for word, cells in self.words.items():
            if len(cells) < 3 or word != word.lower():
                raise ValueError(f"words.tsv: {word!r} 항목에 ko·en·ar가 필요합니다.")
        for name, (phrase,) in self.names.items():
            unknown = [part for part in phrase.split() if part not in self.words and not part.isdigit()]
            if unknown:
                raise ValueError(f"names.tsv: {name!r}에 words.tsv에 없는 단어 {unknown}이(가) 있습니다.")

    def split(self, name):
        """Words of a column name, or None when some part is not in the vocabulary."""
        key = name.lower()
        if key in self.names:
            return self.names[key][0].split()
        result = []
        for chunk in re.findall(r"[a-z]+|\d+", key):
            if chunk.isdigit():
                result.append(chunk)
            elif (pieces := self._segment(chunk)) is None:
                return None
            else:
                result.extend(pieces)
        return result or None

    def _segment(self, chunk):
        @lru_cache(maxsize=None)
        def best(start):
            if start == len(chunk):
                return ()
            options = []
            for end in range(len(chunk), start, -1):
                if chunk[start:end] in self.words and (rest := best(end)) is not None:
                    options.append((chunk[start:end], *rest))
            return min(options, key=len) if options else None
        result = best(0)
        return None if result is None else list(result)

    def label(self, name, comment, sibling_comment=None):
        """`sibling_comment` is the comment of a same-named column in another table of the domain."""
        if comment is not None or sibling_comment is not None:
            text = comment if comment is not None else sibling_comment
            if text not in self.comments:
                raise ValueError(f"comments.tsv에 없는 코멘트입니다: {text!r}")
            en, ar, *ko = self.comments[text]
            return {"ko": ko[0] if ko else text, "en": en, "ar": ar,
                    "by": "comment" if comment is not None else "comment-of-same-name"}
        parts = self.split(name)
        if parts is None:
            return None
        return {**self.compose(parts), "by": "name-rule"}

    def compose(self, parts):
        if "of" in parts:
            # "date of license": the head comes first in English and Arabic, the modifier first in Korean.
            cut = parts.index("of")
            head, modifier = self.compose(parts[:cut]), self.compose(parts[cut + 1:])
            return {"en": f"{head['en']} of {modifier['en'][:1].lower() + modifier['en'][1:]}",
                    "ko": f"{modifier['ko']} {head['ko']}", "ar": f"{head['ar']} {modifier['ar']}"}
        entries = [self.words.get(part, [part, part, part]) for part in parts]
        head = [entry for entry, part in zip(entries, parts) if len(entry) < 4 and not part.isdigit()]
        tail = [entry for entry, part in zip(entries, parts) if len(entry) >= 4 or part.isdigit()]
        phrase = {
            "ko": " ".join(entry[0] for entry in (*head, *tail)),
            "en": " ".join(entry[1] for entry in (*head, *tail)),
            # Arabic puts the head noun first, so the modifiers that come first in English go last.
            "ar": " ".join(entry[2] for entry in (*reversed(head), *tail)),
        }
        return {lang: text[:1].upper() + text[1:] if lang == "en" else text for lang, text in phrase.items()}


def dataset_id(table):
    return re.sub(r"[^a-z0-9]+", "-", table.split(".", 1)[-1].lower()).strip("-")


def draft_domain(scope, scope_domain, catalog_tables, vocabulary):
    datasets, missing = [], []
    sibling = {column["name"].lower(): column["comment"] for name in scope_domain["tables"]
               for column in catalog_tables[name]["columns"] if column.get("comment")}
    for table_name in scope_domain["tables"]:
        table = catalog_tables[table_name]
        if table_name not in vocabulary.tables:
            missing.append(f"table {table_name}")
            continue
        title = dict(zip(LANGS, vocabulary.tables[table_name]))
        fields = {}
        for column in table["columns"]:
            label = vocabulary.label(column["name"], column.get("comment"), sibling.get(column["name"].lower()))
            if label is None:
                missing.append(f"{table_name}.{column['name']}")
            else:
                fields[column["name"]] = label
        datasets.append({"id": dataset_id(table_name), "table": table_name, "source": scope["source"],
                         "title": title, "fields": fields, "limits": LIMITS})
    return datasets, missing


def generate_drafts(args):
    """Run local authoring separately from the chat server and curated domain files."""
    scope = load_scope(SCOPE_PATH)
    domains = {domain["id"]: domain["tables"] for domain in scope["domains"]}
    if args.domain not in domains:
        raise ValueError("--generate에는 허용된 --domain이 필요합니다.")
    tables = args.table or domains[args.domain]
    if len(set(tables)) != len(tables) or not set(tables) <= set(domains[args.domain]):
        raise ValueError("선택한 테이블이 중복되거나 허용 범위를 벗어났습니다.")

    import torch
    from app.infrastructure.schema_repository import SchemaRepository, digest
    from app.llm.embeddings import E5Encoder
    from app.llm.llama_server import LlamaServer
    from app.retrieval.schema_knowledge import SchemaKnowledge
    from app.retrieval.semantic_generator import SemanticGenerator

    source = (args.ddl or ROOT.parent / scope["source"]).resolve()
    schema = SchemaKnowledge.load(ddl_path=source)
    if schema.layer.status[args.domain] != "verified":
        raise ValueError("도메인과 DDL의 일치 여부를 먼저 확인해 주세요.")
    torch.set_num_threads(6)
    schema.build_index(SchemaRepository(), E5Encoder("cpu"), "ddl:" + digest(str(source)))
    model_path = MODELS[args.model]
    with model_path.open("rb") as stream:
        model_version = file_digest(stream, "sha256").hexdigest()
    output = ROOT / ".ai-poc/knowledge/drafts" / uuid4().hex
    output.mkdir(parents=True)
    print(f"초안 폴더 {output}", flush=True)
    failures = 0
    with LlamaServer(args.model) as model:
        generator = SemanticGenerator(schema, Vocabulary(), model, model_id=model_path.name, model_version=model_version)
        for number, name in enumerate(tables, 1):
            try:
                draft = generator.generate(args.domain, name)
            except (ValueError, RuntimeError, TimeoutError, OSError) as error:
                failures += 1
                reason = str(error) if str(error) in {"context_limit", "invalid_reference", "invalid_output",
                                                      "incomplete_output"} else type(error).__name__
                print(f"{name} 검토 필요 ({reason})", file=sys.stderr)
                continue
            path = output / f"{number:03d}-{dataset_id(name)}.json"
            with path.open("x", encoding="utf-8") as stream:
                json.dump(draft, stream, ensure_ascii=False, indent=2)
            print(f"{name} · {len(draft['facts']['fields'])}개 컬럼 · {len(draft['proposal']['metrics'])}개 지표", flush=True)
    return int(failures > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", help="only this domain id")
    parser.add_argument("--missing", action="store_true", help="list names without a translation and exit")
    parser.add_argument("--force", action="store_true", help="overwrite an existing domain file")
    parser.add_argument("--generate", action="store_true", help="use the local model to write isolated review drafts")
    parser.add_argument("--table", action="append", help="qualified table in the selected domain (repeatable)")
    parser.add_argument("--ddl", type=Path, help="local DDL for --generate")
    parser.add_argument("--model", choices=MODELS, help="local model for --generate (default: A)")
    args = parser.parse_args()
    if args.generate:
        args.model = args.model or "A"
        if args.force or args.missing:
            parser.error("--generate cannot be combined with --force or --missing")
        try:
            return generate_drafts(args)
        except (ValueError, RuntimeError, OSError) as error:
            parser.exit(1, f"초안 생성 실패 ({type(error).__name__})\n")
    if args.table or args.ddl or args.model:
        parser.error("--table, --ddl and --model require --generate")
    scope = load_scope(SCOPE_PATH)
    catalog = build_catalog(scope, ROOT.parent / scope["source"])
    tables = {table["name"]: table for domain in catalog["domains"] for table in domain["tables"]}
    vocabulary = Vocabulary()
    aliases = read_tsv("aliases.tsv", 2)
    problems = []
    for scope_domain in scope["domains"]:
        if args.domain and scope_domain["id"] != args.domain:
            continue
        path = DOMAINS / f"{scope_domain['id']}.json"
        datasets, missing = draft_domain(scope, scope_domain, tables, vocabulary)
        problems.extend(missing)
        if args.missing or missing:
            continue
        if path.exists() and not args.force:
            print(f"{path.name}: 이미 있어 건너뜁니다(--force로 덮어씁니다).")
            continue
        domain = {"version": 1, "domain": scope_domain["id"], "aliases": [alias for alias in aliases[scope_domain["id"]][0].split("|")], "datasets": datasets}
        path.write_text(json.dumps(domain, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{path.name}: 데이터셋 {len(datasets)} · 항목 {sum(len(d['fields']) for d in datasets)}")
    if problems:
        print(f"번역이 없는 항목 {len(problems)}개:", file=sys.stderr)
        words = sorted({problem.rsplit(".", 1)[-1].lower() for problem in problems if not problem.startswith("table ")})
        print(" ".join(words), file=sys.stderr)
        print([problem for problem in problems if problem.startswith("table ")], file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    sys.exit(main())

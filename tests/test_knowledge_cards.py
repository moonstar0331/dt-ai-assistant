from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from tools import build_knowledge_cards as cards


class KnowledgeCardsTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.registry_path = root / "features.json"
        self.registry_path.write_bytes(cards.REGISTRY.read_bytes())
        self.cards_dir = root / "cards"
        self.cards_dir.mkdir()
        self.card_path = self.cards_dir / "sunlight-analysis.md"
        self.card_path.write_bytes((cards.CARDS / self.card_path.name).read_bytes())
        self.review_path = root / "REVIEW.md"

    def command(self, mode, *, cards_dir=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = cards.main([mode], cards_dir=cards_dir or self.cards_dir,
                                registry_path=self.registry_path, review_path=self.review_path)
        return result, stdout.getvalue(), stderr.getvalue()

    def change_grid_limit(self):
        registry = json.loads(self.registry_path.read_bytes())
        grid = next(feature for feature in registry["features"] if feature["id"] == "sunlight.setGrid")
        grid["input"][0]["max"] = 25
        self.registry_path.write_text(json.dumps(registry), encoding="utf-8")

    def change_metadata(self, **changes):
        start, metadata, body = self.card_path.read_text(encoding="utf-8").split("---\n", 2)
        values = json.loads(metadata)
        values.update(changes)
        self.card_path.write_text(start + "---\n" + json.dumps(values, ensure_ascii=False) + "\n---\n" + body,
                                  encoding="utf-8")

    def add_review_question(self):
        document = self.card_path.read_text(encoding="utf-8")
        heading = f"### {cards.SECTIONS['ko'][-1]}"
        self.assertIn(heading, document)
        with_question = document.replace(heading, f"{cards.TODO} 시험용 질문을 확인했는가?\n\n{heading}", 1)
        self.card_path.write_text(with_question, encoding="utf-8")

    def test_all_card_formats_and_generated_facts_match_the_registry(self):
        status, _, error = self.command("--check", cards_dir=cards.CARDS)
        self.assertEqual(status, 0, error)

    def test_check_rejects_changed_registry_limit_without_writing(self):
        original = self.card_path.read_bytes()
        self.change_grid_limit()
        status, _, error = self.command("--check")
        self.assertEqual(status, 1)
        self.assertIn(self.card_path.name, error)
        self.assertEqual(self.card_path.read_bytes(), original)
        self.assertFalse(self.review_path.exists())

    def test_write_preserves_human_bytes_and_is_idempotent(self):
        def outside_facts(data):
            return re.sub(rb"(?ms)(^<!-- generated:start facts -->\r?\n).*?(^<!-- generated:end facts -->)",
                          rb"\1\2", data)

        original = self.card_path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        self.card_path.write_bytes(b"\xef\xbb\xbf" + original)
        original = self.card_path.read_bytes()
        self.change_grid_limit()
        status, _, error = self.command("--write")
        self.assertEqual(status, 0, error)
        written = self.card_path.read_bytes()
        self.assertNotEqual(written, original)
        self.assertEqual(outside_facts(written), outside_facts(original))
        self.assertIn(b"1~25", written)
        self.assertNotIn(b"1~20", written)
        self.assertEqual(self.command("--check")[0], 0)

        mtime = self.card_path.stat().st_mtime_ns
        self.assertEqual(self.command("--write")[0], 0)
        self.assertEqual(self.card_path.read_bytes(), written)
        self.assertEqual(self.card_path.stat().st_mtime_ns, mtime)

    def test_reviewed_card_rejects_unanswered_review_questions(self):
        self.add_review_question()
        self.change_metadata(reviewed=True, reviewed_by="reviewer", reviewed_at="2026-12-10")
        status, _, error = self.command("--check")
        self.assertEqual(status, 1)
        self.assertIn("reviewed: true", error)

    def test_review_generates_checkboxes_without_editing_cards(self):
        # 실제 카드가 감수 완료여도, 이 시험은 감수 전 카드(`reviewed: false`)를 직접 만든다.
        self.change_metadata(reviewed=False, reviewed_by=None, reviewed_at=None)
        self.add_review_question()
        original = self.card_path.read_bytes()
        status, _, error = self.command("--review")
        self.assertEqual(status, 0, error)
        card = cards.read_card(self.card_path, cards.Registry.load(), cards.WORKSPACE)
        report = self.review_path.read_text(encoding="utf-8")
        self.assertIn("| false |", report)
        self.assertEqual(report.count("- [ ] "), len(card.questions))
        self.assertGreater(len(card.questions), 0)
        self.assertTrue(all(f"- [ ] {question}" in report for question in card.questions))
        self.assertEqual(self.card_path.read_bytes(), original)

    def test_check_rejects_unknown_tool_and_missing_source(self):
        sources = ["dt-ai-assistant/knowledge/not-a-source.ts"]
        for change, detail in (({"related_tools": ["sunlight.notRegistered"]}, "sunlight.notRegistered"),
                               ({"related_tools": ["sunlight.setGrid"], "sources": sources}, sources[0])):
            with self.subTest(detail=detail):
                self.change_metadata(**change)
                status, _, error = self.command("--check")
                self.assertEqual(status, 1)
                self.assertIn(detail, error)

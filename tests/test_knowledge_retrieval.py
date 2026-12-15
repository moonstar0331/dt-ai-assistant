import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.retrieval.knowledge_retrieval import CardParseError, KnowledgeIndex


class FakeEncoder:
    def __init__(self):
        self.passages = []

    def encode(self, texts, prefix):
        if prefix != "passage: ":
            raise AssertionError(prefix)
        self.passages.append(tuple(texts))
        return [(1.0, 0.0) if "vector choice" in text else (0.0, 1.0) for text in texts]

    def scores(self, query, passages):
        query_vector = (1.0, 0.0) if query else (0.0, 1.0)
        return [sum(a * b for a, b in zip(vector, query_vector)) for vector in passages]


class KnowledgeRetrievalTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.encoder = FakeEncoder()

    def card(self, id_, title, *, reviewed=False, overview="An ordinary map view.", example="A map example."):
        metadata = {"id": id_, "title": {"ko": "지도 안내", "en": title}, "reviewed": reviewed}
        body = f"""---
{json.dumps(metadata, ensure_ascii=False)}
---

## 한국어
### 무엇을 알려 주나
지도에서 장면을 봅니다.
### 언제 쓰나
장소를 살펴봅니다.
### 입력과 제한
<!-- generated:start facts -->
do not index this generated phrase
<!-- generated:end facts -->
### 이렇게 물어볼 수 있다
- 지도는 어떻게 열어요?

## English
### What it shows
{overview}
### When to use it
Use the map to inspect an area.
### Questions you can ask
- {example}
"""
        path = self.folder / f"{id_}.md"
        path.write_text(body, encoding="utf-8")
        return path

    def index(self, **options):
        return KnowledgeIndex(self.folder, encoder=self.encoder, **options)

    def test_ranking_components_k_and_id_ties(self):
        self.card("zulu", "Ridge", overview="vector choice")
        self.card("bravo", "Ridge", overview="vector choice")
        self.card("alpha", "Ridge")
        index = self.index()
        self.assertEqual([hit[0] for hit in index.search("Ridge", k=2)], ["bravo", "zulu"])
        self.assertEqual(index.search("Ridge", k=0), [])
        self.assertEqual(len(index.search("Ridge", k=99)), 3)
        card_id, score, parts = index.search("Ridge", k=1)[0]
        self.assertEqual((card_id, score), ("bravo", 1.0))
        self.assertEqual(parts, {"lexical": 1.0, "e5": 1.0, "cosine": 1.0})

    def test_weights_zero_and_one(self):
        self.card("lexical", "Ridge")
        self.card("dense", "Wind", overview="vector choice")
        id_, score, parts = self.index(lexical_weight=0).search("Ridge", k=1)[0]
        self.assertEqual(id_, "dense")
        self.assertEqual(score, parts["e5"])
        id_, score, parts = self.index(lexical_weight=1).search("Ridge", k=1)[0]
        self.assertEqual(id_, "lexical")
        self.assertEqual(score, parts["lexical"])

    def test_reviewed_filter_and_empty_candidate_set(self):
        self.card("draft", "Ridge", overview="vector choice")
        index = self.index(only_reviewed=True)
        self.assertEqual(index.search("Ridge"), [])
        self.assertEqual(self.encoder.passages, [])
        self.card("verified", "Ridge", reviewed=True)
        self.assertEqual([hit[0] for hit in index.search("Ridge")], ["verified"])
        self.assertEqual(len(self.index().search("Ridge")), 2)

    def test_reindexes_on_byte_change_even_with_same_size_and_mtime(self):
        path = self.card("ridge", "Ridge", overview="vector choice")
        index = self.index(lexical_weight=0)
        self.assertEqual(index.search("Ridge")[0][1], 1.0)
        self.assertEqual(len(self.encoder.passages), 1)
        original = path.read_bytes()
        stat = path.stat()
        path.write_bytes(original.replace(b"vector choice", b"plain terrain"))
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertEqual(len(original), path.stat().st_size)
        self.assertEqual(index.search("Ridge")[0][1], 0.5)
        self.assertEqual(len(self.encoder.passages), 2)
        path.unlink()
        self.assertEqual(index.search("Ridge"), [])

    def test_invalid_header_names_the_file_after_an_edit(self):
        path = self.card("ridge", "Ridge")
        index = self.index()
        path.write_text("---\n{broken\n---\n", encoding="utf-8")
        with self.assertRaisesRegex(CardParseError, r"ridge\.md"):
            index.search("Ridge")
        with self.assertRaisesRegex(CardParseError, r"ridge\.md"):
            self.index()

    def test_examples_are_optional_and_generated_facts_always_excluded(self):
        self.card("ridge", "Ridge", example="Rare word")
        self.assertEqual(self.index(lexical_weight=1).search("rare word")[0][1], 1.0)
        result = self.index(lexical_weight=1, include_examples=False).search("rare word")
        self.assertLess(result[0][1], 1.0)
        joined = ["\n".join(passages) for passages in self.encoder.passages]
        self.assertIn("Rare word", joined[0])
        self.assertNotIn("Rare word", joined[1])
        self.assertTrue(all("do not index" not in text for text in joined))

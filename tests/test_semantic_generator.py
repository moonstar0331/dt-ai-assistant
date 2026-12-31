from copy import deepcopy
import json
import unittest
from unittest.mock import Mock, patch

from app.infrastructure.schema_catalog import PLATFORM_DDL
from app.llm.llama_server import Completion, CONTEXT
from app.prompts.semantic import authoring_request
from app.retrieval.schema_knowledge import SchemaKnowledge
from app.retrieval.semantic_generator import SemanticGenerator, candidate_fields, parse_selection, park_evidence
from tools.authoring.semantic_draft import Vocabulary, generate_drafts


PARK = "ncdt.asset_park"
BUILDING = "ncdt.buBuildingFootPrintS"
SELECTION = {"ko": "", "en": "", "ar": "", "dimensions": [], "spatial": "", "metric": ""}


def completion(value, *, finish="stop", thinking=False):
    return Completion(json.dumps(value), 100, 50, finish, thinking)


class SelectionTest(unittest.TestCase):
    def setUp(self):
        _, self.schema = authoring_request({
            "fields": {"c0": {"role": "spatial"}, "c1": {"role": "dimension"}},
            "aliases": {"ko": ["공원"], "en": ["park"], "ar": ["حديقة"]}, "metrics": {"count": "rows"},
        })

    def test_rejects_unknown_identifiers_and_rules(self):
        for invalid in ({"table": "other"}, {"join": "unknown"}, {"sql": "SELECT 1"}, {"metric": "distinct"},
                        {"dimensions": ["c2"]}, {"dimensions": ["c1", "c1"]}, {"dimensions": ["c0"]},
                        {"dimensions": [None]}, {"spatial": "c1"}, {"ko": "other"}, {"en": "park; SQL"}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_selection(completion({**SELECTION, **invalid}), self.schema)

    def test_rejects_truncated_duplicate_and_non_object_output(self):
        for reply in (completion(SELECTION, finish="length"), completion(SELECTION, thinking=True),
                      completion([]), Completion('{"ko":"","ko":"공원"}', 100, 10, "stop", False)):
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                parse_selection(reply, self.schema)

    def test_language_variants_share_one_candidate(self):
        names = ("status_ar", "status_en", "status_ar_resolved", "status_ko", "buildingtype", "buildingtype_resolved")
        fields = {name: {"role": "dimension", "label": name} for name in names}
        self.assertEqual(candidate_fields(fields), ["buildingtype", "status_ar"])

    def test_cli_rejects_out_of_scope_tables_before_model_load(self):
        args = Mock(domain="building", table=[PARK])
        with self.assertRaises(ValueError):
            generate_drafts(args)


@unittest.skipUnless(PLATFORM_DDL.is_file(), "Platform DB repository is outside this checkout")
class GeneratorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = SchemaKnowledge.load()
        cls.vocabulary = Vocabulary()

    def setUp(self):
        self.schema.retriever = Mock(version="schema-version")
        self.schema.retriever.search.side_effect = lambda name, **options: [
            {"table": name, "passage": "schema evidence", "relations": []}]
        self.model = Mock()
        self.model.count_tokens.return_value = 100
        self.model.complete.return_value = completion(SELECTION)
        self.generator = SemanticGenerator(self.schema, self.vocabulary, self.model, model_id="A", model_version="v1")

    def test_park_draft_preserves_verified_joins_and_grouped_rows(self):
        self.model.complete.return_value = completion({**SELECTION, "metric": "park-count-definition",
                                                       "spatial": "c0", "en": "park"})
        draft = self.generator.generate("asset-park", PARK)
        self.assertEqual(draft["approval_status"], "DRAFT")
        self.assertEqual(draft["schema_version"], "schema-version")
        self.assertEqual(draft["model"]["version"], "v1")
        self.assertEqual(len(draft["facts"]["relations"]), 2)
        metric = draft["proposal"]["metrics"][0]
        self.assertFalse(metric["distinct"])
        self.assertEqual(metric["grain"], "joined_rows")
        self.assertEqual(metric["group_by"][0]["rule"]["value"], "99")
        self.assertEqual(draft["proposal"]["spatial_field"], "geom")
        self.assertEqual(draft["facts"]["fields"]["geom"]["spatial"]["srid"], 4326)
        self.assertNotIn("label", draft["facts"]["fields"]["geom"])
        self.assertNotIn("OWNER", draft["proposal"]["fields"])
        self.assertNotIn("OWNER", str(self.model.complete.call_args))
        self.assertEqual(set(draft["proposal"]["description"]), {"ko", "en", "ar"})

    def test_building_does_not_invent_metrics_or_keys(self):
        draft = self.generator.generate("building", BUILDING)
        self.assertEqual(draft["proposal"]["metrics"], [])
        self.assertEqual(draft["facts"]["primary_key"], [])
        self.assertTrue(any("중복" in item for item in draft["review"]))
        self.model.complete.return_value = completion({**SELECTION, "metric": "building-count"})
        with self.assertRaisesRegex(ValueError, "invalid_reference"):
            self.generator.generate("building", BUILDING)

    def test_invalid_scope_or_wrong_retrieval_hit_stops_before_model(self):
        with self.assertRaises(ValueError):
            self.generator.generate("building", PARK)
        self.schema.retriever.search.side_effect = None
        self.schema.retriever.search.return_value = [{"table": PARK}]
        with self.assertRaises(ValueError):
            self.generator.generate("building", BUILDING)
        self.model.complete.assert_not_called()

    def test_missing_join_column_or_changed_mapper_removes_evidence(self):
        schema = deepcopy(self.schema)
        schema.keys["ncdt.bbistrictS"]["columns"] = []
        self.assertEqual(park_evidence(schema, PARK), ([], {}))
        with patch("app.api.assistant_inspector.park_mapper_sql", return_value="SELECT COUNT(*)"):
            self.assertEqual(park_evidence(self.schema, PARK), ([], {}))

    def test_context_reduces_candidates_and_fails_closed(self):
        self.model.count_tokens.side_effect = [CONTEXT, 120]
        draft = self.generator.generate("building", BUILDING)
        self.assertEqual(len(draft["proposal"]["evidence"]["candidate_fields"]), 8)
        self.assertEqual(len(draft["proposal"]["fields"]), len(self.schema.keys[BUILDING]["columns"]))
        self.model.complete.reset_mock()
        self.model.count_tokens.side_effect = None
        self.model.count_tokens.return_value = CONTEXT
        with self.assertRaisesRegex(ValueError, "context_limit"):
            self.generator.generate("building", BUILDING)
        self.model.complete.assert_not_called()

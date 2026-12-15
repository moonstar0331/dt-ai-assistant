"""Locations of the datasets used by the evaluation tools."""

from pathlib import Path


EVALUATION = Path(__file__).resolve().parents[1] / "evaluation"
KNOWLEDGE_ANSWERS = EVALUATION / "knowledge-answers"
MAP_PLANNER = EVALUATION / "map-planner"
LEGACY_INTENT = EVALUATION / "legacy-intent"
CATALOG_FIXTURE = LEGACY_INTENT / "catalog-fixture.json"

"""Shared knowledge-card format used by retrieval and authoring."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
CARDS = ROOT / "knowledge/cards"
CARD_ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
START = "<!-- generated:start facts -->"
END = "<!-- generated:end facts -->"
SECTIONS = {
    "ko": ("한국어", "무엇을 알려 주나", "언제 쓰나", "사용 순서", "입력과 제한", "결과 읽기", "한계", "이렇게 물어볼 수 있다"),
    "en": ("English", "What it shows", "When to use it", "How to use it", "Inputs and limits",
           "Reading the result", "Limitations", "Questions you can ask"),
}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("머리글에 중복된 키가 있습니다.")
    return result

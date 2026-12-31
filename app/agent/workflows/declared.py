"""Deterministic workflow for a tool whose sentences, labels and note are written in its declaration (``answer``).

Code puts the figures of the API into the declared sentence. No model is involved, so no number can be invented.
"""

from app.agent.runner import RunOutput
from app.tools.park_statistics import CITY_TITLES

CITY_REQUIRED = {
    "ko": "메카와 메디나 중 한 도시씩 볼 수 있습니다. 질문에 도시 이름을 하나만 넣어 다시 입력해 주세요.",
    "en": "I can answer this for one city at a time, Makkah or Madinah. Please ask again with one city name.",
    "ar": "يمكنني الإجابة عن مدينة واحدة في كل مرة، مكة أو المدينة المنورة. يرجى إعادة السؤال مع اسم مدينة واحدة.",
}
EMPTY = {"ko": "{city}에서 조회된 자료가 없습니다({source}).", "en": "There is no data for {city} ({source}).",
         "ar": "لا توجد بيانات عن {city} ({source})."}


def city_required(lang):
    return RunOutput(answer=CITY_REQUIRED[lang], sources=[], warnings=["city_required"])


def run(ctx, skill, tools, tool, *, lang, city, cities, session_cookie):
    ctx.set_skill(skill)
    figures = tools.call(ctx, tool.name, {"city": city}, cities, session_cookie)
    answer, name = tool.answer, CITY_TITLES[city][lang]
    source = {"id": answer.source_id, "title": answer.source_title}
    if figures is None:
        return RunOutput(answer=EMPTY[lang].format(city=name, source=answer.source_title[lang]), sources=[source],
                         warnings=["empty"])
    labels = dict(answer.figures)
    if answer.total is not None:
        figures, labels = {"total": sum(figures.values()), **figures}, {"total": answer.total, **labels}
    sentence = answer.text[lang].format(city=name, **{field: f"{count:,}" for field, count in figures.items()})
    label_title, count_title = answer.columns
    # The browser expects the name ``assetType`` for the key of a row, whatever the row is about.
    return RunOutput(
        answer=f"{sentence} {answer.note[lang]}", sources=[source],
        table={"columns": [{"key": "label", "title": label_title[lang]}, {"key": "count", "title": count_title[lang]}],
               "rows": [{"assetType": field, "label": labels[field][lang], "count": figures[field]} for field in labels]},
        chart={"kind": "bar", "x": "label", "y": "count"})

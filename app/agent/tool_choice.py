"""Let the local model choose a tool for a question that the word rules of ``router`` did not recognize.

The prompt is built from the ``choice`` part of the declarations in ``registry/apps``. The model names a tool and two
conditions of the question: how the figures are divided and whether they are limited to a period. Code refuses a
condition the tool does not support, so an ignored year or district cannot become a wrong figure. The model never
gives a figure, a city or an address.
"""

import http.client
import json

NONE = "none"
OTHER = "other"
MAX_TOKENS = 60
TIMEOUT = 3  # seconds; the existing path still needs its own time after a slow choice
INTRO = """You choose which data tool answers a question about a Saudi city. Questions are in Korean, English or Arabic.
Choose a tool only if its result directly contains the figure or area the user asks for. Otherwise choose "none".
Choose "none" for: showing, hiding or styling map layers, showing places on the map, moving the map, opening a service or screen, how to use something, what a word or field means, where data comes from, and any figure the tools do not have."""
FIELDS = """Also write what the question asks for:
- "group_by": how the figures are divided. "other" for a district, neighbourhood, zone, licence type, year, month, school or anything not listed. "none" if they are not divided. Naming one city (Madinah, Makkah) does not divide the figures: that is "none".
- "period": true if the question limits the figures to a year, month or other time."""
# Questions for no tool: (question, how it is divided, limited to a period). They hold for every app.
NO_TOOL_EXAMPLES = (
    ("병원 침대 수를 지자체별로", "municipality", False),
    ("올해 발급된 건축 허가 수", NONE, True),
    ("turn on the school layer", NONE, False),
    ("building violations by type", OTHER, False),
    ("park sizes by municipality", "municipality", False),
    ("كيف أستخدم هذه الخدمة؟", NONE, False),
    ("عدد الرخص الصادرة", NONE, False),
    ("اعرض المستشفيات على الخريطة", NONE, False),
)


class ToolChooser:
    """``enabled`` holds the names of the apps that are on; the tools of the others are not offered.

    A tool with a subject (``choice.words``) is offered only for a question that names it, and then without the other
    tools. A new declaration of that kind therefore leaves the prompt of every other question as it was.
    """

    def __init__(self, apps, enabled, model):
        self._model = model
        self._tools = [tool for name, app in apps.items() if name in enabled
                       for tool in app.tools.values() if tool.choice is not None]
        self._prompts = {}

    @property
    def ready(self):
        return bool(self._tools)

    def choose(self, text, subjects=frozenset()):
        """Return ``(declared tool, group)``, or ``None`` when no tool answers or the model fails or is slow.

        ``subjects`` are the names of the tools whose subject the question names (``subject_tools``).
        """
        offered = {tool.name: tool for tool in self._tools
                   if (tool.name in subjects if subjects else tool.choice.words is None)}
        if not offered:
            return None
        names = tuple(offered)
        if names not in self._prompts:
            self._prompts[names] = _prompt(offered)
        messages, schema = self._prompts[names]
        try:
            completion = self._model.complete([*messages, {"role": "user", "content": text}], schema,
                                              max_tokens=MAX_TOKENS, timeout=TIMEOUT)
            reply = json.loads(completion.reply)
            tool, group, period = offered.get(reply["tool"]), reply["group_by"], reply["period"]
        except (RuntimeError, OSError, http.client.HTTPException, ValueError, TypeError, KeyError, RecursionError):
            return None  # the question takes the existing path
        if tool is None or period is not False or group not in tool.choice.group_by:
            return None
        return tool, group


def _prompt(tools):
    """The messages before the question and the JSON schema of the reply."""
    groups = [NONE, *dict.fromkeys(group for tool in tools.values() for group in tool.choice.group_by if group != NONE), OTHER]
    lines = "\n".join(f"- {tool.name}: {tool.choice.summary or tool.description} {tool.choice.use_when} "
                      f"It does not have: {tool.choice.lacks}." for tool in tools.values())
    messages = [{"role": "system", "content": f"{INTRO}\n\nTools:\n{lines}\n\n{FIELDS}"}]
    examples = [(question, group, period, tool.name) for tool in tools.values()
                for question, group, period in tool.choice.examples]
    for question, group, period, name in (*examples, *((*example, NONE) for example in NO_TOOL_EXAMPLES)):
        reply = {"group_by": group if group in groups else OTHER, "period": period, "tool": name}
        messages += [{"role": "user", "content": question},
                     {"role": "assistant", "content": json.dumps(reply, separators=(",", ":"))}]
    return messages, {
        "type": "object", "additionalProperties": False, "required": ["group_by", "period", "tool"],
        "properties": {"group_by": {"type": "string", "enum": groups}, "period": {"type": "boolean"},
                       "tool": {"type": "string", "enum": [*tools, NONE]}}}

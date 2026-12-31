"""Declarations of the apps whose APIs this server reads: ``registry/apps/<app>.json``.

A declaration says where an app is on the platform, which menu grants access to it and which read-only API each
tool uses. ``name``, ``description`` and ``inputSchema`` follow the MCP tool format; ``request``, ``limits`` and
``adapter`` tell ``ToolExecutor`` how to call the API and read its reply. ``choice`` tells ``ToolChooser`` when a
question belongs to the tool; a tool without it is never offered to the model. A tool that only shows a few figures
of one city needs no Python: it declares ``read`` and ``answer`` instead of an adapter. A wrong file stops the start.
"""

from dataclasses import dataclass
import json
from pathlib import Path
import re
from string import Formatter
from urllib.parse import urlsplit

from app.retrieval.card_format import unique_object
from app.tools.adapters import ADAPTERS
from app.tools.asset import fold_arabic
from app.tools.record import RecordSource

APPS_DIR = Path(__file__).resolve().parents[2] / "registry" / "apps"
APP_NAME = re.compile(r"[a-z][a-z0-9-]*")
# Plain segments only: no host, "..", query, fragment, escape or trailing slash can appear.
URL_PATH = re.compile(r"(?:/[A-Za-z0-9_-]+)+")
GROUP_NAME = re.compile(r"[a-z][a-z_]*")
FIELD_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
LANGUAGES = {"ko", "en", "ar"}
MAX_LABEL, MAX_FIGURES = 64, 10  # the browser refuses longer labels
# The part of JSON Schema that ``valid_input`` checks. Any other keyword is refused, so no rule is silently ignored.
INPUT_KEYWORDS = {"string": {"enum", "minLength", "maxLength"}, "integer": {"minimum", "maximum"},
                  "array": {"items", "minItems", "maxItems"}}
LIMIT_MAX = {"timeoutSeconds": 30, "maxResponseBytes": 16 * 1024 * 1024, "cacheSeconds": 24 * 60 * 60}


@dataclass(frozen=True)
class ToolChoice:
    use_when: str
    lacks: str
    group_by: tuple  # how the answer can divide its figures; "none" for one figure
    examples: tuple  # (question, group, limited to a period)
    summary: str | None  # replaces the description when the answer uses more than this one tool
    words: re.Pattern | None  # the subject: a question must name one, and no other tool may answer a question that does
    refuse: re.Pattern | None  # a question with one of these asks for something else


@dataclass(frozen=True)
class ToolAnswer:
    source_id: str
    source_title: dict  # every text is {language: text}
    columns: tuple  # titles of the label and the count
    figures: dict  # field -> label
    total: dict | None  # label of the sum, for figures that do not overlap
    text: dict  # "{field}", "{total}" and "{city}" are filled by code
    note: dict  # what the figures are not: live, or comparable with another screen


@dataclass(frozen=True)
class AppTool:
    name: str
    description: str
    input_schema: dict
    method: str
    path: str
    arguments: dict  # API field -> tool input
    constants: dict  # API field -> fixed text
    timeout_seconds: int
    max_response_bytes: int
    cache_seconds: int
    adapter: str | None
    choice: ToolChoice | None
    read: RecordSource | None  # with ``answer``, instead of an adapter
    answer: ToolAnswer | None


@dataclass(frozen=True)
class AppDeclaration:
    name: str
    base_path: str
    menu_path: str | None
    tools: dict


def load_apps(directory=APPS_DIR):
    """Return ``{app: AppDeclaration}``. Tool names are unique over all apps."""
    apps, declared = {}, []
    for path in sorted(directory.glob("*.json")):
        try:
            app = _app(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object))
            if app.name != path.stem:
                raise ValueError("app은 파일 이름과 같아야 합니다.")
        except (OSError, ValueError) as error:
            raise ValueError(f"앱 선언 {path.name}: {error}") from None
        apps[app.name] = app
        declared.extend(app.tools)
    menus = [app.menu_path for app in apps.values() if app.menu_path is not None]
    if len(set(menus)) != len(menus):
        raise ValueError("두 앱의 menuPath가 같습니다. 한 메뉴의 권한으로 두 앱이 열릴 수 있습니다.")
    if len(set(declared)) != len(declared):
        raise ValueError("앱 선언에 같은 도구 이름이 두 번 있습니다.")
    return apps


def subject_tools(apps, text):
    """The tools whose subject (``choice.words``) a question names, also those of an app that is off."""
    if not isinstance(text, str):
        return frozenset()
    folded = fold_arabic(text)
    return frozenset(tool.name for app in apps.values() for tool in app.tools.values()
                     if tool.choice and tool.choice.words and tool.choice.words.search(folded))


def valid_platform_url(url):
    """Whether ``url`` is only a scheme, a host and an optional port."""
    try:
        parts = urlsplit(url)
        parts.port  # raises for a port that is not a number
    except ValueError:
        return False
    return (parts.scheme in {"http", "https"} and bool(parts.hostname) and "@" not in parts.netloc
            and parts.path in ("", "/") and not parts.query and not parts.fragment)


def valid_input(schema, value):
    """Whether ``value`` fits a declared ``inputSchema``."""
    properties = schema["properties"]
    return (isinstance(value, dict) and set(schema["required"]) <= value.keys() <= properties.keys()
            and all(_valid_value(properties[name], item) for name, item in value.items()))


def _valid_value(field, value):
    if field["type"] == "integer":
        return type(value) is int and field.get("minimum", value) <= value <= field.get("maximum", value)
    if field["type"] == "string":
        return (isinstance(value, str) and value in field.get("enum", (value,))
                and field.get("minLength", 0) <= len(value) <= field.get("maxLength", len(value)))
    return (isinstance(value, list) and field.get("minItems", 0) <= len(value) <= field.get("maxItems", len(value))
            and all(_valid_value(field["items"], item) for item in value))


def _fields(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() <= {*required, *optional}:
        raise ValueError(f"필드가 올바르지 않습니다. 필요한 필드: {', '.join(required)}")
    return value


def _text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name}에 내용이 필요합니다.")
    return value


def _path(value, name):
    if not isinstance(value, str) or not URL_PATH.fullmatch(value):
        raise ValueError(f"{name}은 /로 시작하는 단순한 경로여야 합니다.")
    return value


def _app(data):
    _fields(data, ("app", "basePath", "menuPath", "tools"))
    if not isinstance(data["app"], str) or not APP_NAME.fullmatch(data["app"]):
        raise ValueError("app은 영어 소문자, 숫자, -만 쓸 수 있습니다.")
    menu_path = None if data["menuPath"] is None else _text(data["menuPath"], "menuPath")
    # remoteEntry.js is ksa_service.remote_url. The session only carries ksa_menu.remote_path, so it could never match.
    if menu_path is not None and menu_path.endswith("remoteEntry.js"):
        raise ValueError("menuPath에는 remote_url이 아니라 메뉴의 remote_path를 적어야 합니다.")
    if not isinstance(data["tools"], list) or not data["tools"]:
        raise ValueError("tools에 도구가 하나 이상 필요합니다.")
    tools = [_tool(tool) for tool in data["tools"]]
    by_name = {tool.name: tool for tool in tools}
    if len(by_name) != len(tools):
        raise ValueError("같은 도구 이름이 두 번 있습니다.")
    return AppDeclaration(data["app"], _path(data["basePath"], "basePath"), menu_path, by_name)


def _tool(data):
    common = ("name", "description", "inputSchema", "request", "limits")
    declared = isinstance(data, dict) and "adapter" not in data
    # The model is the only way to a declared answer, so without a choice it could never be reached.
    _fields(data, (*common, "read", "answer", "choice") if declared else (*common, "adapter"), () if declared else ("choice",))
    request = _fields(data["request"], ("method", "path", "arguments"), ("constants", "readOnlyReason"))
    if request["method"] not in ("GET", "POST"):
        raise ValueError("request.method는 GET 또는 POST여야 합니다.")
    # A POST usually changes data, so a reading one has to say why it is safe.
    if request["method"] == "POST" or "readOnlyReason" in request:
        _text(request.get("readOnlyReason"), "POST의 readOnlyReason")
    schema = _input_schema(data["inputSchema"])
    arguments, constants = request["arguments"], request.get("constants", {})
    if (not isinstance(arguments, dict) or not isinstance(constants, dict) or arguments.keys() & constants.keys()
            or any(not FIELD_NAME.fullmatch(field) for field in (*arguments, *constants))
            or any(not isinstance(value, str) for value in constants.values())
            # A list has no single form in a query, and an optional input could be missing when the request is built.
            or any(not isinstance(source, str) or source not in schema["required"]
                   or schema["properties"][source]["type"] == "array" for source in arguments.values())):
        raise ValueError("request의 arguments나 constants가 올바르지 않습니다.")
    limits = _fields(data["limits"], ("timeoutSeconds", "maxResponseBytes"), ("cacheSeconds",))
    if any(type(value) is not int or not 0 < value <= LIMIT_MAX[name] for name, value in limits.items()):
        raise ValueError("limits가 올바르지 않습니다.")
    if declared:
        if schema["properties"].keys() != {"city"}:
            raise ValueError("answer를 선언한 도구의 입력은 city 하나여야 합니다.")
        # Without a subject, only the model would stand between any question and this answer.
        if not isinstance(data["choice"], dict) or "words" not in data["choice"]:
            raise ValueError("answer를 선언한 도구에는 choice.words가 필요합니다.")
    elif not isinstance(data["adapter"], str) or data["adapter"] not in ADAPTERS:
        raise ValueError("adapter가 서버에 등록된 이름이 아닙니다.")
    # Without this, the figures of every city could be shown as those of one. A declared read always picks the city.
    elif "city" not in arguments.values() and not ADAPTERS[data["adapter"]].filters_city:
        raise ValueError("request.arguments로 city를 보내거나 도시를 직접 고르는 adapter를 써야 합니다.")
    # A cached reply is served to every session that may read the city, and free text would grow the cache without end.
    if "cacheSeconds" in limits and set(arguments.values()) - {"city"}:
        raise ValueError("cacheSeconds는 city만 보내는 도구에 쓸 수 있습니다.")
    return AppTool(_text(data["name"], "name"), _text(data["description"], "description"), schema, request["method"],
                   _path(request["path"], "request.path"), arguments, constants, limits["timeoutSeconds"],
                   limits["maxResponseBytes"], limits.get("cacheSeconds", 0), data.get("adapter"),
                   _choice(data["choice"]) if "choice" in data else None, _read(data["read"]) if declared else None,
                   _answer(data["answer"]) if declared else None)


def _read(data):
    _fields(data, ("city",), ("where", "json"))
    where = data.get("where", {})
    if (not isinstance(where, dict) or any(not isinstance(value, str) for value in where.values())
            or any(not isinstance(field, str) or not FIELD_NAME.fullmatch(field)
                   for field in (data["city"], *where, data.get("json", data["city"])))):
        raise ValueError("read가 올바르지 않습니다.")
    return RecordSource(data["city"], where, data.get("json"))


def _answer(data):
    _fields(data, ("source", "columns", "figures", "text", "note"), ("total",))
    source = _fields(data["source"], ("id", "title"))
    columns = _fields(data["columns"], ("label", "count"))
    if not isinstance(data["figures"], list) or not 0 < len(data["figures"]) <= MAX_FIGURES:
        raise ValueError(f"answer.figures에는 숫자가 1개 이상 {MAX_FIGURES}개 이하 필요합니다.")
    figures = {}
    for figure in data["figures"]:
        _fields(figure, ("field", "label"))
        field = figure["field"]
        if not isinstance(field, str) or not FIELD_NAME.fullmatch(field) or field in ("city", "total", *figures):
            raise ValueError("answer.figures의 field가 올바르지 않거나 두 번 있습니다.")
        figures[field] = _texts(figure["label"], "answer.figures의 label", MAX_LABEL)
    total = _texts(data["total"], "answer.total", MAX_LABEL) if "total" in data else None
    text = _texts(data["text"], "answer.text")
    known = {"city", *figures, *(("total",) if total else ())}
    for sentence in text.values():
        used = [part[1:] for part in Formatter().parse(sentence) if part[1] is not None]
        # The city has to be visible in every answer, and code alone decides how a number looks.
        if any(name not in known or form or conversion for name, form, conversion in used) or "city" not in {
                name for name, _, _ in used}:
            raise ValueError("answer.text에는 {city}가 필요하고, figures의 field와 total만 {이름}으로 쓸 수 있습니다.")
    note = _texts(data["note"], "answer.note")
    if any("{" in line or "}" in line for line in note.values()):
        raise ValueError("answer.note에는 숫자를 넣을 수 없습니다.")
    return ToolAnswer(_text(source["id"], "answer.source의 id"), _texts(source["title"], "answer.source의 title"),
                      tuple(_texts(columns[name], "answer.columns", MAX_LABEL) for name in ("label", "count")),
                      figures, total, text, note)


def _texts(value, name, longest=None):
    _fields(value, LANGUAGES)
    for text in value.values():
        if longest is not None and len(_text(text, name)) > longest:
            raise ValueError(f"{name}은 {longest}자까지 쓸 수 있습니다.")
        _text(text, name)
    return value


def _choice(data):
    _fields(data, ("useWhen", "lacks", "groupBy", "examples"), ("summary", "words", "refuse"))
    groups, examples = data["groupBy"], data["examples"]
    if (not isinstance(groups, list) or not groups or len(set(map(str, groups))) != len(groups)
            or any(not isinstance(group, str) or not GROUP_NAME.fullmatch(group) or group == "other" for group in groups)):
        raise ValueError("choice.groupBy에는 none이나 구분 이름이 필요합니다. other는 쓸 수 없습니다.")
    if not isinstance(examples, list) or not examples:
        raise ValueError("choice.examples에 질문이 하나 이상 필요합니다.")
    for example in examples:
        _fields(example, ("question", "groupBy", "period"))
        _text(example["question"], "choice.examples의 question")
        if (type(example["period"]) is not bool or not isinstance(example["groupBy"], str)
                or not GROUP_NAME.fullmatch(example["groupBy"])):
            raise ValueError("choice.examples가 올바르지 않습니다.")
    return ToolChoice(_text(data["useWhen"], "choice.useWhen"), _text(data["lacks"], "choice.lacks"), tuple(groups),
                      tuple((example["question"], example["groupBy"], example["period"]) for example in examples),
                      _text(data["summary"], "choice.summary") if "summary" in data else None,
                      *(_word_pattern(data[name], f"choice.{name}") if name in data else None for name in ("words", "refuse")))


def _word_pattern(words, name):
    """Match any of the words in a folded text, with or without the spaces ("레드존", "레드 존", "red-zone")."""
    if not isinstance(words, list) or not words:
        raise ValueError(f"{name}에 말이 하나 이상 필요합니다.")
    patterns = []
    for word in words:
        parts = fold_arabic(_text(word, name)).split()
        if not parts:
            raise ValueError(f"{name}에 내용이 필요합니다.")
        # "covered zone" holds "red zone".
        start = r"(?<![a-z0-9])" if parts[0][0].isascii() else ""
        patterns.append(start + r"[\s_\u2010-\u2015-]*".join(map(re.escape, parts)))
    return re.compile("|".join(patterns))


def _input_schema(schema):
    """Accept a closed object whose fields use only the keywords ``valid_input`` checks."""
    _fields(schema, ("type", "properties", "required", "additionalProperties"))
    properties, required = schema["properties"], schema["required"]
    if (schema["type"] != "object" or schema["additionalProperties"] is not False or not isinstance(properties, dict)
            or not isinstance(required, list) or any(not isinstance(name, str) or name not in properties for name in required)
            or not all(_valid_field(field) for field in properties.values())):
        raise ValueError("inputSchema가 올바르지 않습니다.")
    if "city" not in required or properties["city"]["type"] != "string":
        raise ValueError("도구는 도시 권한을 확인하므로 inputSchema에 필수 문자열 city가 있어야 합니다.")
    return schema


def _valid_field(field, nested=False):
    kind = field.get("type") if isinstance(field, dict) else None
    if not isinstance(kind, str) or kind not in INPUT_KEYWORDS or not field.keys() - {"type"} <= INPUT_KEYWORDS[kind]:
        return False
    if kind == "array" and (nested or not _valid_field(field.get("items"), nested=True)):
        return False
    choices = field.get("enum", ["any"])
    return (isinstance(choices, list) and bool(choices) and all(isinstance(choice, str) for choice in choices)
            and all(type(value) is int for name, value in field.items() if name.startswith(("min", "max"))))

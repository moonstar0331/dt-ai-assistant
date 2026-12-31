"""Declarations of the apps whose APIs this server reads: ``registry/apps/<app>.json``.

A declaration says where an app is on the platform, which menu grants access to it and which read-only API each
tool uses. ``name``, ``description`` and ``inputSchema`` follow the MCP tool format; ``request``, ``limits`` and
``adapter`` tell ``ToolExecutor`` how to call the API and read its reply. ``choice`` tells ``ToolChooser`` when a
question belongs to the tool; a tool without it is never offered to the model. A wrong file stops the start.
"""

from dataclasses import dataclass
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from app.retrieval.card_format import unique_object
from app.tools.adapters import ADAPTERS

APPS_DIR = Path(__file__).resolve().parents[2] / "registry" / "apps"
APP_NAME = re.compile(r"[a-z][a-z0-9-]*")
# Plain segments only: no host, "..", query, fragment, escape or trailing slash can appear.
URL_PATH = re.compile(r"(?:/[A-Za-z0-9_-]+)+")
GROUP_NAME = re.compile(r"[a-z][a-z_]*")
FIELD_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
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
    adapter: str
    choice: ToolChoice | None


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
    _fields(data, ("name", "description", "inputSchema", "request", "limits", "adapter"), ("choice",))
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
    if not isinstance(data["adapter"], str) or data["adapter"] not in ADAPTERS:
        raise ValueError("adapter가 서버에 등록된 이름이 아닙니다.")
    # Without this, the figures of every city could be shown as those of one.
    if "city" not in arguments.values() and not ADAPTERS[data["adapter"]].filters_city:
        raise ValueError("request.arguments로 city를 보내거나 도시를 직접 고르는 adapter를 써야 합니다.")
    # A cached reply is served to every session that may read the city, and free text would grow the cache without end.
    if "cacheSeconds" in limits and set(arguments.values()) - {"city"}:
        raise ValueError("cacheSeconds는 city만 보내는 도구에 쓸 수 있습니다.")
    return AppTool(_text(data["name"], "name"), _text(data["description"], "description"), schema, request["method"],
                   _path(request["path"], "request.path"), arguments, constants, limits["timeoutSeconds"],
                   limits["maxResponseBytes"], limits.get("cacheSeconds", 0), data["adapter"],
                   _choice(data["choice"]) if "choice" in data else None)


def _choice(data):
    _fields(data, ("useWhen", "lacks", "groupBy", "examples"), ("summary",))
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
                      _text(data["summary"], "choice.summary") if "summary" in data else None)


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

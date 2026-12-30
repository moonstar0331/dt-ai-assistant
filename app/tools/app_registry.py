"""Declarations of the apps whose APIs this server reads: ``registry/apps/<app>.json``.

A declaration says where an app is on the platform, which menu grants access to it and which read-only API each
tool uses. ``name``, ``description`` and ``inputSchema`` follow the MCP tool format. A wrong file stops the start.
"""

from dataclasses import dataclass
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from app.retrieval.card_format import unique_object

APPS_DIR = Path(__file__).resolve().parents[2] / "registry" / "apps"
APP_NAME = re.compile(r"[a-z][a-z0-9-]*")
# Plain segments only: no host, "..", query, fragment, escape or trailing slash can appear.
URL_PATH = re.compile(r"(?:/[A-Za-z0-9_-]+)+")
INPUT_TYPES = {"string", "integer", "array"}


@dataclass(frozen=True)
class AppTool:
    name: str
    description: str
    input_schema: dict
    method: str
    path: str


@dataclass(frozen=True)
class AppDeclaration:
    name: str
    base_path: str
    menu_path: str | None
    tools: dict

    def url(self, platform_url, tool):
        return platform_url.rstrip("/") + self.base_path + self.tools[tool].path


def load_apps(tool_names, directory=APPS_DIR):
    """Return ``{app: AppDeclaration}``. Every tool in ``tool_names`` must be declared once, and no other tool."""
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
    if set(declared) != set(tool_names):
        raise ValueError(f"앱 선언과 서버 도구가 다릅니다: {sorted(set(declared) ^ set(tool_names))}")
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
    _fields(data, ("name", "description", "inputSchema", "request"))
    request = _fields(data["request"], ("method", "path"), ("readOnlyReason",))
    if request["method"] not in ("GET", "POST"):
        raise ValueError("request.method는 GET 또는 POST여야 합니다.")
    # A POST usually changes data, so a reading one has to say why it is safe.
    if request["method"] == "POST" or "readOnlyReason" in request:
        _text(request.get("readOnlyReason"), "POST의 readOnlyReason")
    return AppTool(_text(data["name"], "name"), _text(data["description"], "description"),
                   _input_schema(data["inputSchema"]), request["method"], _path(request["path"], "request.path"))


def _input_schema(schema):
    """Accept the part of JSON Schema the tools use: a closed object whose fields all name a simple type."""
    _fields(schema, ("type", "properties", "required", "additionalProperties"))
    properties, required = schema["properties"], schema["required"]
    if (schema["type"] != "object" or schema["additionalProperties"] is not False or not isinstance(properties, dict)
            or not isinstance(required, list) or any(not isinstance(name, str) or name not in properties for name in required)
            or any(not isinstance(field, dict) or not isinstance(field.get("type"), str)
                   or field["type"] not in INPUT_TYPES for field in properties.values())):
        raise ValueError("inputSchema가 올바르지 않습니다.")
    if "city" not in required:
        raise ValueError("도구는 도시 권한을 확인하므로 inputSchema에 필수 city가 있어야 합니다.")
    return schema

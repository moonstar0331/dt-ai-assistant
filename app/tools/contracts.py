"""Tool contracts: the only names a Skill may be allowed to use.

``ui`` tools are map-UI steps the browser executes (all ids in ``registry/features.json``).
``server_ui`` steps also run in the browser, but only the server can build them, so a Skill must list them by name.
``internal`` and ``data`` tools run on this server; a ``data`` tool reads one city and needs that city in the session.
``data`` tools are the declared tools of the apps (``registry/apps``).
A Skill cannot grant itself a tool that is not here.
"""

from dataclasses import dataclass

from app.tools.app_registry import load_apps
from app.tools.registry import Registry

KINDS = ("ui", "server_ui", "internal", "data")
RISKS = ("read", "screen")


@dataclass(frozen=True)
class ToolContract:
    name: str
    kind: str
    risk: str


SERVER_TOOLS = (
    ToolContract("search_document", "internal", "read"),
    ToolContract("search_semantic_definition", "internal", "read"),
)
# Browser steps the server builds itself. They are not user-selectable features, so they stay out of
# ``registry/features.json`` (the planner chooses from that list and cannot supply their arguments).
SERVER_BUILT_UI_TOOLS = (
    ToolContract("map.showGeoJson", "server_ui", "screen"),
    ToolContract("ncbm.selectCity", "server_ui", "screen"),
)


def builtin_tools(registry=None, apps=None):
    registry = Registry.load() if registry is None else registry
    tools = [ToolContract(feature["id"], "ui", "screen") for feature in registry.features]
    tools.extend(SERVER_TOOLS)
    tools.extend(ToolContract(name, "data", "read")
                 for app in (load_apps() if apps is None else apps).values() for name in app.tools)
    tools.extend(SERVER_BUILT_UI_TOOLS)
    by_name = {tool.name: tool for tool in tools}
    if len(by_name) != len(tools):
        raise ValueError("Tool 이름이 중복되었습니다.")
    return by_name

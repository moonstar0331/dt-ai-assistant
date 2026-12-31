"""Load Skill declarations from ``agent-skills/<name>/{SKILL.md,manifest.json}`` and enforce their tool scope."""

import json
from pathlib import Path
import re

from app.agent.runner import ToolNotAllowed
from app.retrieval.card_format import unique_object
from app.tools.contracts import KINDS

SKILLS_DIR = Path(__file__).resolve().parents[2] / "agent-skills"
NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
MANIFEST_KEYS = {"name", "version", "routes", "allowedTools", "allowedKinds", "limits"}
LIMIT_KEYS = {"maxSteps", "maxToolCalls", "timeoutSeconds"}
ROUTES = frozenset({"plan", "knowledge", "schema", "api_notice", "asset", "bvd"})
LIMIT_MAX = {"maxSteps": 6, "maxToolCalls": 4, "timeoutSeconds": 30}


class Skill:
    def __init__(self, name, version, description, routes, allowed_tools, limits):
        self.name = name
        self.version = version
        self.description = description
        self.routes = routes
        self.allowed_tools = allowed_tools  # name -> ToolContract
        self.limits = limits

    def allows(self, tool):
        return tool in self.allowed_tools


class SkillRegistry:
    def __init__(self, skills):
        self._skills = {skill.name: skill for skill in skills}
        self._by_route = {}
        for skill in skills:
            for route in skill.routes:
                if route in self._by_route:
                    raise ValueError(f"route '{route}' 를 가진 Skill 이 둘 이상입니다.")
                self._by_route[route] = skill

    @classmethod
    def load(cls, tools, directory=SKILLS_DIR):
        skills = []
        for folder in sorted(Path(directory).iterdir()):
            if folder.is_dir():
                skills.append(_load_skill(folder, tools))
        registry = cls(skills)
        if registry._by_route.keys() != ROUTES:
            raise ValueError("모든 답변 경로를 하나의 Skill 이 소유해야 합니다.")
        return registry

    def list(self):
        return tuple(self._skills.values())

    def get(self, name):
        return self._skills[name]

    def for_route(self, route):
        """The Skill that owns an existing answer route (plan, knowledge, schema, api_notice)."""
        return self._by_route.get(route)

    def for_tool(self, name):
        """The one Skill that lists a tool, or ``None`` when no Skill or several do."""
        owners = [skill for skill in self._skills.values() if skill.allows(name)]
        return owners[0] if len(owners) == 1 else None

    def check_steps(self, skill, result):
        """Reject a reply whose map steps use a tool the Skill may not use."""
        steps = result.get("steps") if isinstance(result, dict) else None
        for step in steps or ():
            tool = step.get("tool") if isinstance(step, dict) else None
            if not isinstance(tool, str) or not skill.allows(tool):
                raise ToolNotAllowed


def _frontmatter(text, path):
    lines = text.replace("\r\n", "\n").split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError(f"{path}: frontmatter 가 필요합니다.")
    fields = {}
    for line in lines[1:lines.index("---", 1)]:
        key, separator, value = line.partition(":")
        if not separator or key.strip() in fields:
            raise ValueError(f"{path}: frontmatter 형식이 잘못되었습니다.")
        fields[key.strip()] = value.strip()
    if fields.keys() != {"name", "description"} or not fields["description"]:
        raise ValueError(f"{path}: frontmatter 는 name 과 description 만 가집니다.")
    return fields


def _load_skill(folder, tools):
    where = folder.name
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        head = _frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"), where)
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError(f"Skill '{where}' 을 읽을 수 없습니다: {error}") from error
    if not isinstance(manifest, dict) or manifest.keys() != MANIFEST_KEYS:
        raise ValueError(f"Skill '{where}': manifest 키가 올바르지 않습니다.")
    name, version = manifest["name"], manifest["version"]
    if (not isinstance(name, str) or not NAME.fullmatch(name) or name != where or head["name"] != name
            or not isinstance(version, str) or not VERSION.fullmatch(version)):
        raise ValueError(f"Skill '{where}': name/version 이 폴더 또는 SKILL.md 와 맞지 않습니다.")
    routes, listed, kinds = manifest["routes"], manifest["allowedTools"], manifest["allowedKinds"]
    for value in (routes, listed, kinds):
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value) \
                or len(set(value)) != len(value):
            raise ValueError(f"Skill '{where}': 목록 값이 올바르지 않습니다.")
    unknown = [tool for tool in listed if tool not in tools]
    if unknown or any(kind not in KINDS for kind in kinds) or not (routes or listed):
        raise ValueError(f"Skill '{where}': 등록되지 않은 Tool/종류 또는 빈 routes·allowedTools 입니다.")
    limits = manifest["limits"]
    if (not isinstance(limits, dict) or limits.keys() != LIMIT_KEYS
            or any(type(limits[key]) is not int or not 0 < limits[key] <= LIMIT_MAX[key] for key in LIMIT_KEYS)):
        raise ValueError(f"Skill '{where}': limits 가 올바르지 않습니다.")
    # Names must be registered tools. allowedKinds grants a whole kind, so it is a reviewed manifest decision.
    allowed = {name_: tool for name_, tool in tools.items() if name_ in listed or tool.kind in kinds}
    return Skill(name, version, head["description"], tuple(routes), allowed, limits)

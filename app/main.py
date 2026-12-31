"""Configure and run the local map assistant."""

import argparse
from contextlib import nullcontext
import os
from pathlib import Path
import re
import sys
from urllib.request import ProxyHandler, build_opener

from app.agent.runner import AgentRunner
from app.agent.skills import SkillRegistry
from app.agent.workflow import create_plan
from app.api.routes import INFERENCE_TIMEOUT, NoRedirect, create_server, session_verifier
from app.llm.llama_server import MODELS
from app.tools.app_registry import load_apps, valid_platform_url
from app.tools.platform_api import same_platform

SERVER_ROOT = Path(__file__).resolve().parents[1]
SERVER_ENV_FILE = SERVER_ROOT / ".env.local"
# Old settings that give the full address of one tool: app -> (setting, tool). Removed when roadmap stage 7 ends.
OLD_APP_URLS = {"asset": ("asset_stats_url", "aggregate_assets"), "bvd": ("bvd_license_url", "building_license_status")}


def read_server_env(path):
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeError):
        raise ValueError("Could not read .env.local as UTF-8") from None
    settings = {}
    for number, line in enumerate(lines, start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.removeprefix("export ").partition("=")
        key = key.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"Invalid .env.local setting on line {number}")
        value = value.strip()
        if value.startswith(("'", '"')):
            if len(value) == 1 or value[-1] != value[0]:
                raise ValueError(f"Unclosed quote in .env.local on line {number}")
            value = value[1:-1]
        settings[key] = value
    return settings


def parse_server_args(argv=None, *, env_file=None, environ=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", help="default: 127.0.0.1")
    parser.add_argument("--port", type=int, help="default: 8012")
    parser.add_argument("--auth-url", help="trusted user-context URL, or MAP_ASSISTANT_AUTH_URL")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--schema-ddl", type=Path, help="override the local PostgreSQL schema snapshot")
    source.add_argument("--schema-postgres", metavar="SOURCE_ID", help="use MAP_ASSISTANT_POSTGRES_DSN")
    parser.add_argument("--schema-scope", type=Path, help="approved live PostgreSQL tables and domain titles")
    parser.add_argument("--schema-refresh-seconds", type=int, help="live PostgreSQL refresh interval, default: 60")
    parser.add_argument("--platform-url", help="address that serves every app in registry/apps, for example http://127.0.0.1:5100")
    parser.add_argument("--disabled-apps", help="comma-separated apps of registry/apps to leave off")
    parser.add_argument("--tool-choice", help="on (default): the local model chooses a tool when the word rules miss; off")
    parser.add_argument("--model", help=f"local model: {', '.join(MODELS)}; default: A")
    parser.add_argument("--asset-stats-url", help="read-only Asset Analysis statistics URL on the authentication origin")
    parser.add_argument("--asset-stats-source-id", help="bind the statistics API to this PostgreSQL source id")
    parser.add_argument("--asset-menu-path", help="exact authorized Asset Analysis remotePath for non-admin users")
    parser.add_argument("--bvd-license-url", help="read-only NCBM license URL on the authentication origin")
    parser.add_argument("--bvd-menu-path", help="exact authorized BVD (NCBM) remotePath for non-admin users")
    args = parser.parse_args(argv)
    environ = os.environ if environ is None else environ
    try:
        local = read_server_env(SERVER_ENV_FILE if env_file is None else env_file)
    except ValueError as error:
        parser.error(str(error))

    try:
        apps = load_apps()
    except ValueError as error:
        parser.error(str(error))
    for name, default, convert in (
        ("host", "127.0.0.1", str), ("port", 8012, int), ("auth_url", None, str),
        ("schema_refresh_seconds", 60, int),
        ("asset_stats_source_id", None, str), ("platform_url", None, str), ("disabled_apps", "", str),
        ("tool_choice", "on", str), ("model", "A", str),
    ):
        if getattr(args, name) is not None:
            continue
        key = "MAP_ASSISTANT_" + name.upper()
        value = environ.get(key, local.get(key))
        try:
            setattr(args, name, convert(value) if value else default)
        except ValueError:
            parser.error(f"Invalid value for {key}")

    if args.tool_choice not in ("on", "off"):
        parser.error("MAP_ASSISTANT_TOOL_CHOICE must be on or off")
    if args.model not in MODELS:
        parser.error(f"MAP_ASSISTANT_MODEL must be one of: {', '.join(MODELS)}")
    if args.platform_url and not valid_platform_url(args.platform_url):
        parser.error("MAP_ASSISTANT_PLATFORM_URL must be only a scheme, host and port")
    if args.platform_url and not same_platform(args.platform_url.rstrip("/"), args.auth_url or "", ""):
        parser.error("MAP_ASSISTANT_PLATFORM_URL and MAP_ASSISTANT_AUTH_URL must share one origin (localhost ports may differ)")
    disabled = {name.strip() for name in args.disabled_apps.split(",") if name.strip()}
    if not disabled <= apps.keys():
        parser.error(f"MAP_ASSISTANT_DISABLED_APPS has an unknown app; known: {', '.join(apps)}")
    args.apps, args.disabled_apps, args.app_urls, args.menu_paths = apps, disabled, {}, {}
    for name, app in apps.items():
        key = f"MAP_ASSISTANT_{name.upper().replace('-', '_')}_MENU_PATH"
        args.menu_paths[name] = (getattr(args, f"{name}_menu_path", None) or environ.get(key, local.get(key))
                                 or app.menu_path)
        if name in disabled:
            continue
        base = args.platform_url.rstrip("/") + app.base_path if args.platform_url else None
        if name in OLD_APP_URLS:
            setting, tool = OLD_APP_URLS[name]
            key = "MAP_ASSISTANT_" + setting.upper()
            given = getattr(args, setting)
            old = given or (None if base else environ.get(key, local.get(key)))
            if old:
                if not old.endswith(app.tools[tool].path):
                    parser.error(f"{key} must end with {app.tools[tool].path}")
                base = old.removesuffix(app.tools[tool].path)
        if base:
            args.app_urls[name] = base

    if args.schema_ddl is None and args.schema_postgres is None:
        ddl_key, postgres_key = "MAP_ASSISTANT_SCHEMA_DDL", "MAP_ASSISTANT_SCHEMA_POSTGRES"
        selected = environ if ddl_key in environ or postgres_key in environ else local
        ddl_path = selected.get(ddl_key)
        args.schema_ddl = SERVER_ROOT / ddl_path if ddl_path else None
        args.schema_postgres = selected.get(postgres_key) or None
        if args.schema_ddl and args.schema_postgres:
            parser.error(f"Set only one of {ddl_key} and {postgres_key}")
    if args.schema_postgres and args.schema_scope is None:
        scope_path = environ.get("MAP_ASSISTANT_SCHEMA_SCOPE", local.get("MAP_ASSISTANT_SCHEMA_SCOPE"))
        args.schema_scope = SERVER_ROOT / scope_path if scope_path else None
    args.postgres_dsn = environ.get("MAP_ASSISTANT_POSTGRES_DSN", local.get("MAP_ASSISTANT_POSTGRES_DSN"))
    if not args.auth_url:
        parser.error("Set --auth-url or MAP_ASSISTANT_AUTH_URL")
    if args.schema_refresh_seconds <= 0 or (args.schema_scope is not None and not args.schema_postgres):
        parser.error("A positive refresh interval and a PostgreSQL source are required for live scope")
    if args.schema_postgres and "asset" in args.app_urls and args.asset_stats_source_id != args.schema_postgres:
        parser.error("Set MAP_ASSISTANT_ASSET_STATS_SOURCE_ID to the active PostgreSQL source")
    return args


def main():
    args = parse_server_args()
    address = (args.host, args.port)

    import torch
    from app.api.assistant_inspector import AssistantInspector
    from app.agent.knowledge_answer import create_knowledge_index
    from app.agent.tool_choice import ToolChooser
    from app.llm.llama_server import LlamaServer
    from app.agent.results import ActionLedger, MemoryResultStore
    from app.tools.executor import ToolExecutor
    from app.tools.park_statistics import ParkStatistics
    from app.retrieval.schema_knowledge import SchemaKnowledge

    try:
        verify = session_verifier(args.auth_url, menu_paths=args.menu_paths)
        verify_admin = session_verifier(args.auth_url, admin_only=True)
        connector = None
        if args.schema_postgres:
            from app.infrastructure.postgres_schema import PostgresSchema
            from app.infrastructure.schema_scope import SCOPE_PATH, load_scope

            connector = PostgresSchema(args.schema_postgres, args.postgres_dsn)
            scope = load_scope(args.schema_scope or SCOPE_PATH)
        else:
            schema = SchemaKnowledge.load(ddl_path=args.schema_ddl)
        tools = ToolExecutor(args.apps, args.app_urls, args.auth_url, opener=build_opener(ProxyHandler({}), NoRedirect()))
        statistics = ParkStatistics(tools) if tools.enabled("asset") else None
        torch.set_num_threads(6)
        try:
            index = create_knowledge_index()
        except ValueError as error:
            detail = str(error).removeprefix("--knowledge를 시작하려면 ")
            raise ValueError(f"지식 색인 초기화 실패: {detail}") from error
        from app.tools.contracts import builtin_tools

        skills = SkillRegistry.load(builtin_tools(apps=args.apps))
        if orphans := [name for app in args.apps.values() for name, tool in app.tools.items()
                       if tool.answer and skills.for_tool(name) is None]:
            raise ValueError(f"answer를 선언한 도구는 Skill 하나의 allowedTools에 있어야 합니다: {', '.join(orphans)}")
        with LlamaServer(args.model, request_timeout=INFERENCE_TIMEOUT) as llama:
            def make_plan(knowledge):
                return create_plan(llama, index, schema_knowledge=knowledge)

            chooser = ToolChooser(args.apps, args.app_urls, llama)
            if args.tool_choice == "off" or not chooser.ready:
                chooser = None
            live = None
            if connector is not None:
                from app.infrastructure.live_schema import LiveSchema

                live = LiveSchema(connector, scope, make_plan, statistics_enabled=statistics is not None,
                                  refresh_seconds=args.schema_refresh_seconds)
            with (live or nullcontext()), create_server(
                    address, verify, plan=None if live else make_plan(schema), park_statistics=statistics,
                    inspector=None if live else AssistantInspector(schema, ddl_path=args.schema_ddl,
                                                                    statistics_enabled=statistics is not None),
                    verify_admin=verify_admin, live_schema=live,
                    agent_runner=AgentRunner(), skills=skills,
                    app_tools=tools, result_store=MemoryResultStore(), action_ledger=ActionLedger(),
                    tool_chooser=chooser) as server:
                for name in args.apps:
                    status = (f"on ({args.app_urls[name]})" if name in args.app_urls else
                              "OFF - in MAP_ASSISTANT_DISABLED_APPS" if name in args.disabled_apps else
                              "OFF - set MAP_ASSISTANT_PLATFORM_URL")
                    print(f"App {name}: {status}", flush=True)
                print(f"Model: {args.model} ({MODELS[args.model].name}), tool choice by the model: {'on' if chooser else 'off'}",
                      flush=True)
                print(f"Map assistant ready at http://{args.host}:{server.server_port} (planner + knowledge)", flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()

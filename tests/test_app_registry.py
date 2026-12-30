"""The app declarations and the single platform address."""

import copy
import io
import json
from contextlib import redirect_stderr
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import parse_server_args
from app.tools.app_registry import APPS_DIR, load_apps, valid_platform_url
from app.tools.contracts import SERVER_TOOLS

DATA_TOOLS = [tool.name for tool in SERVER_TOOLS if tool.kind == "data"]
AUTH = {"MAP_ASSISTANT_AUTH_URL": "http://localhost:8000/dt-back-auth/api/get/user-context"}
PLATFORM = {**AUTH, "MAP_ASSISTANT_PLATFORM_URL": "http://127.0.0.1:5100"}
STATISTICS = "http://127.0.0.1:5100/dtcloud-partner/asset/api/asset/statistics"
LICENSES = "http://127.0.0.1:5100/dtcloud-partner/bvd/api/building/ncbm/get"
NO_FILE = Path("does-not-exist.env")


def settings(environ, *argv):
    return parse_server_args(list(argv), env_file=NO_FILE, environ=environ)


class DeclarationTests(unittest.TestCase):
    def setUp(self):
        self.bvd = json.loads((APPS_DIR / "bvd.json").read_text(encoding="utf-8"))

    def load(self, data, name="bvd.json"):
        with TemporaryDirectory() as folder:
            text = data if isinstance(data, str) else json.dumps(data)
            (Path(folder) / name).write_text(text, encoding="utf-8")
            return load_apps(["building_license_status"], Path(folder))

    def test_shipped_declarations_cover_every_data_tool(self):
        apps = load_apps(DATA_TOOLS)
        self.assertEqual({"asset", "bvd"}, set(apps))
        self.assertEqual(LICENSES, apps["bvd"].url("http://127.0.0.1:5100/", "building_license_status"))
        paths = {name: (tool.method, tool.path) for app in apps.values() for name, tool in app.tools.items()}
        statistics = ("GET", "/api/asset/statistics")
        self.assertEqual({"park_statistics": statistics, "aggregate_assets": statistics, "query_assets": statistics,
                          "search_parks": ("POST", "/api/asset/list"), "park_buffer": ("GET", "/api/asset/buffer"),
                          "building_license_status": ("GET", "/api/building/ncbm/get")}, paths)
        with self.assertRaises(ValueError):
            load_apps([*DATA_TOOLS, "undeclared_tool"])
        with self.assertRaises(ValueError):
            load_apps(DATA_TOOLS[1:])

    def test_wrong_declarations_are_refused(self):
        self.load(self.bvd)

        def tool(key, value):
            return lambda data: data["tools"][0].__setitem__(key, value)

        def request(**values):
            return lambda data: data["tools"][0]["request"].update(values)

        changes = {
            "other host": lambda data: data.update(basePath="//evil.example"),
            "full url": request(path="http://evil.example/api"),
            "parent folder": request(path="/api/../admin"),
            "query": request(path="/api/get?all=1"),
            "escape": request(path="/api/%2e%2e"),
            "delete": request(method="DELETE"),
            "unexplained post": request(method="POST"),
            "blank reason": request(method="POST", readOnlyReason=" "),
            "remote url as menu": lambda data: data.update(menuPath="/mfe/dt-front-bvd/remoteEntry.js"),
            "blank menu": lambda data: data.update(menuPath=" "),
            "unknown field": lambda data: data.update(url="http://evil.example"),
            "no tools": lambda data: data.update(tools=[]),
            "same tool twice": lambda data: data["tools"].append(data["tools"][0]),
            "wrong app": lambda data: data.update(app="asset"),
            "no city": tool("inputSchema", {"type": "object", "properties": {}, "required": [],
                                            "additionalProperties": False}),
            "open input": lambda data: data["tools"][0]["inputSchema"].update(additionalProperties=True),
            "no description": tool("description", ""),
            "list of types": lambda data: data["tools"][0]["inputSchema"]["properties"]["city"].update(type=["string"]),
            "required object": lambda data: data["tools"][0]["inputSchema"]["required"].append({}),
        }
        for name, change in changes.items():
            data = copy.deepcopy(self.bvd)
            change(data)
            with self.subTest(name), self.assertRaisesRegex(ValueError, "bvd.json"):
                self.load(data)
        for text in ("{", "[]", '{"app": "bvd", "app": "bvd"}'):
            with self.subTest(text), self.assertRaisesRegex(ValueError, "bvd.json"):
                self.load(text)

    def test_two_apps_cannot_share_a_menu(self):
        other = copy.deepcopy(self.bvd)
        other["app"], other["tools"][0]["name"] = "other", "other_tool"
        with TemporaryDirectory() as folder:
            for data in (self.bvd, other):
                (Path(folder) / f"{data['app']}.json").write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "menuPath"):
                load_apps(["building_license_status", "other_tool"], Path(folder))

    def test_platform_address_is_only_an_origin(self):
        for url in ("http://127.0.0.1:5100", "https://platform.example/"):
            self.assertTrue(valid_platform_url(url), url)
        for url in ("127.0.0.1:5100", "ftp://host", "http://", "http://user@host", "http://host/path",
                    "http://host?x=1", "http://host:port", "http://[bad"):
            self.assertFalse(valid_platform_url(url), url)


class SettingTests(unittest.TestCase):
    def test_one_address_configures_every_app(self):
        args = settings(PLATFORM)
        self.assertEqual((STATISTICS, LICENSES), (args.asset_stats_url, args.bvd_license_url))
        self.assertEqual(("asset", "ncbm"), (args.asset_menu_path, args.bvd_menu_path))

    def test_address_order_is_command_line_then_platform_then_old_variables(self):
        old = {"MAP_ASSISTANT_ASSET_STATS_URL": "http://localhost:9090/api/asset/statistics"}
        self.assertEqual(old["MAP_ASSISTANT_ASSET_STATS_URL"], settings({**AUTH, **old}).asset_stats_url)
        self.assertIsNone(settings({**AUTH, **old}).bvd_license_url)
        self.assertEqual(STATISTICS, settings({**PLATFORM, **old}).asset_stats_url)
        args = settings(PLATFORM, "--asset-stats-url", "http://localhost:9090/api/asset/statistics")
        self.assertEqual((old["MAP_ASSISTANT_ASSET_STATS_URL"], LICENSES), (args.asset_stats_url, args.bvd_license_url))

    def test_without_an_address_the_apps_stay_off(self):
        args = settings({**AUTH, "MAP_ASSISTANT_PLATFORM_URL": ""})
        self.assertEqual((None, None), (args.asset_stats_url, args.bvd_license_url))

    def test_menu_path_can_still_be_set_per_environment(self):
        args = settings({**PLATFORM, "MAP_ASSISTANT_BVD_MENU_PATH": "/other"})
        self.assertEqual(("asset", "/other"), (args.asset_menu_path, args.bvd_menu_path))

    def test_wrong_settings_stop_the_start(self):
        for environ in ({**AUTH, "MAP_ASSISTANT_PLATFORM_URL": "http://127.0.0.1:5100/dtcloud-partner"},
                        {**AUTH, "MAP_ASSISTANT_PLATFORM_URL": "http://other.example"},
                        {**PLATFORM, "MAP_ASSISTANT_SCHEMA_POSTGRES": "ast"}):
            with self.subTest(environ), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                settings(environ)


if __name__ == "__main__":
    unittest.main()

"""The app declarations and the single platform address."""

import copy
import io
import json
from contextlib import redirect_stderr
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.api.routes import Cities
from app.main import main, parse_server_args
from app.tools.app_registry import APPS_DIR, load_apps, subject_tools, valid_input, valid_platform_url
from app.tools.executor import ToolExecutor
from app.tools.platform_api import ToolError
from tests.test_agent_api import wells_app

AUTH = {"MAP_ASSISTANT_AUTH_URL": "http://localhost:8000/dt-back-auth/api/get/user-context"}
PLATFORM = {**AUTH, "MAP_ASSISTANT_PLATFORM_URL": "http://127.0.0.1:5100"}
ASSET = "http://127.0.0.1:5100/dtcloud-partner/asset"
BVD = "http://127.0.0.1:5100/dtcloud-partner/bvd"
# Every app of registry/apps. A new app is added here and to the list of known APIs below.
URLS = {"asset": ASSET, "bvd": BVD, "bvd-statistics": BVD}
MENUS = {"asset": "asset", "bvd": "ncbm", "bvd-statistics": "statistics"}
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
            return load_apps(Path(folder))

    def test_shipped_choice_examples_use_a_declared_division(self):
        # A misspelled one would silently become "other" in the prompt and teach the model to refuse.
        choices = [tool.choice for app in load_apps().values() for tool in app.tools.values() if tool.choice]
        declared = {"other", *(group for choice in choices for group in choice.group_by)}
        self.assertLessEqual({group for choice in choices for _, group, _ in choice.examples}, declared)

    def test_shipped_declarations_name_the_known_apis(self):
        apps = load_apps()
        self.assertEqual(set(URLS), set(apps))
        paths = {name: (tool.method, tool.path) for app in apps.values() for name, tool in app.tools.items()}
        statistics = ("GET", "/api/asset/statistics")
        self.assertEqual({"park_statistics": statistics, "aggregate_assets": statistics, "query_assets": statistics,
                          "search_parks": ("POST", "/api/asset/list"), "park_buffer": ("GET", "/api/asset/buffer"),
                          "building_license_status": ("GET", "/api/building/ncbm/get"),
                          "building_red_zone": ("GET", "/api/building/statistics/resource")}, paths)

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
            "unknown adapter": tool("adapter", "eval"),
            "no time limit": lambda data: data["tools"][0]["limits"].pop("timeoutSeconds"),
            "endless": lambda data: data["tools"][0]["limits"].update(timeoutSeconds=31),
            "huge reply": lambda data: data["tools"][0]["limits"].update(maxResponseBytes=1 << 30),
            "true is not a number": lambda data: data["tools"][0]["limits"].update(cacheSeconds=True),
            "unknown input": request(arguments={"amanaCode": "town"}),
            "same field twice": request(arguments={"amanaCode": "city"}, constants={"amanaCode": "002001"}),
            "field name": request(arguments={"a&b": "city"}),
            "unchecked rule": lambda data: data["tools"][0]["inputSchema"]["properties"]["city"].update(pattern=".*"),
            "city is a number": lambda data: data["tools"][0]["inputSchema"]["properties"].update(city={"type": "integer"}),
            "cached free text": lambda data: (
                data["tools"][0]["inputSchema"]["properties"].update(name={"type": "string"}),
                data["tools"][0]["inputSchema"]["required"].append("name"),
                data["tools"][0]["request"].update(arguments={"q": "name"}),
                data["tools"][0]["limits"].update(cacheSeconds=60)),
            "city neither sent nor filtered": tool("adapter", "assets_by_type"),
            "choice without examples": tool("choice", {"useWhen": "x", "lacks": "x", "groupBy": ["none"], "examples": []}),
            "choice that divides by anything": tool("choice", {
                "useWhen": "x", "lacks": "x", "groupBy": ["other"],
                "examples": [{"question": "x", "groupBy": "none", "period": False}]}),
            "choice example without a period": tool("choice", {
                "useWhen": "x", "lacks": "x", "groupBy": ["none"], "examples": [{"question": "x", "groupBy": "none"}]}),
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

    def test_wrong_declared_answers_are_refused(self):
        app = wells_app()
        self.load(app, "water.json")
        long = {language: "x" * 65 for language in ("ko", "en", "ar")}
        changes = {
            "adapter as well": lambda tool: tool.update(adapter="license_status"),
            "no answer": lambda tool: tool.pop("answer"),
            "no read": lambda tool: tool.pop("read"),
            "no choice": lambda tool: tool.pop("choice"),
            "more input": lambda tool: tool["inputSchema"]["properties"].update(kind={"type": "string"}),
            "no city field": lambda tool: tool["read"].pop("city"),
            "condition is not text": lambda tool: tool["read"].update(where={"kind": 1}),
            "blank json field": lambda tool: tool["read"].update(json=""),
            "a language is missing": lambda tool: tool["answer"]["text"].pop("ar"),
            "number in the note": lambda tool: tool["answer"]["note"].update(ko="{open}"),
            "no subject": lambda tool: tool["choice"].pop("words"),
            "blank note": lambda tool: tool["answer"]["note"].update(ko=" "),
            "unknown figure": lambda tool: tool["answer"]["text"].update(ko="{city} {closed}"),
            "city not shown": lambda tool: tool["answer"]["text"].update(ko="{open}"),
            "attribute": lambda tool: tool["answer"]["text"].update(ko="{city.__class__}"),
            "own number form": lambda tool: tool["answer"]["text"].update(ko="{city} {open:.1f}"),
            "conversion": lambda tool: tool["answer"]["text"].update(ko="{city!r}"),
            "open brace": lambda tool: tool["answer"]["text"].update(ko="{city} {"),
            "undeclared total": lambda tool: tool["answer"].pop("total"),
            "no figures": lambda tool: tool["answer"].update(figures=[]),
            "same figure twice": lambda tool: tool["answer"]["figures"].append(tool["answer"]["figures"][0]),
            "reserved figure": lambda tool: tool["answer"]["figures"][0].update(field="total"),
            "long label": lambda tool: tool["answer"]["figures"][0].update(label=long),
            "no words": lambda tool: tool["choice"].update(words=[]),
            "blank word": lambda tool: tool["choice"].update(refuse=[" "]),
        }
        for name, change in changes.items():
            with self.subTest(name), self.assertRaises(ValueError):
                wrong = copy.deepcopy(app)
                change(wrong["tools"][0])
                self.load(wrong, "water.json")

    def test_subject_words_ignore_spaces_but_not_word_starts(self):
        app = wells_app()
        app["tools"][0]["choice"]["words"] = ["red zone", "레드 존", "المنطقة الحمراء"]
        with TemporaryDirectory() as folder:
            (Path(folder) / "water.json").write_text(json.dumps(app), encoding="utf-8")
            apps = load_apps(Path(folder))
        for text in ("Red-Zone buildings", "red\u2011zone", "REDZONE?", "메디나 레드존", "레드  존은", "داخل المنطقه الحمراء"):
            self.assertEqual(subject_tools(apps, text), {"well_status"}, text)
        for text in ("covered zone", "red buildings in the zone", "빨간 구역", "", None, 3):
            self.assertEqual(subject_tools(apps, text), frozenset(), text)

    def test_two_apps_cannot_share_a_menu(self):
        other = copy.deepcopy(self.bvd)
        other["app"], other["tools"][0]["name"] = "other", "other_tool"
        with TemporaryDirectory() as folder:
            for data in (self.bvd, other):
                (Path(folder) / f"{data['app']}.json").write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "menuPath"):
                load_apps(Path(folder))

    def test_platform_address_is_only_an_origin(self):
        for url in ("http://127.0.0.1:5100", "https://platform.example/"):
            self.assertTrue(valid_platform_url(url), url)
        for url in ("127.0.0.1:5100", "ftp://host", "http://", "http://user@host", "http://host/path",
                    "http://host?x=1", "http://host:port", "http://[bad"):
            self.assertFalse(valid_platform_url(url), url)


class SettingTests(unittest.TestCase):
    def test_one_address_configures_every_app(self):
        args = settings(PLATFORM)
        self.assertEqual(URLS, args.app_urls)
        self.assertEqual(MENUS, args.menu_paths)

    def test_address_order_is_command_line_then_platform_then_old_variables(self):
        old = {"MAP_ASSISTANT_ASSET_STATS_URL": "http://localhost:9090/api/asset/statistics"}
        self.assertEqual({"asset": "http://localhost:9090"}, settings({**AUTH, **old}).app_urls)
        self.assertEqual(URLS, settings({**PLATFORM, **old}).app_urls)
        args = settings(PLATFORM, "--asset-stats-url", "http://localhost:9090/api/asset/statistics")
        self.assertEqual({**URLS, "asset": "http://localhost:9090"}, args.app_urls)

    def test_without_an_address_the_apps_stay_off(self):
        self.assertEqual({}, settings({**AUTH, "MAP_ASSISTANT_PLATFORM_URL": ""}).app_urls)

    def test_one_app_can_be_left_off(self):
        self.assertEqual(URLS.keys() - {"asset"}, settings({**PLATFORM, "MAP_ASSISTANT_DISABLED_APPS": "asset"}).app_urls.keys())
        old = {"MAP_ASSISTANT_ASSET_STATS_URL": "wrong", "MAP_ASSISTANT_DISABLED_APPS": "asset"}
        self.assertEqual({}, settings({**AUTH, **old}).app_urls)
        # Without the asset app the PostgreSQL source needs no binding.
        settings({**PLATFORM, "MAP_ASSISTANT_DISABLED_APPS": "asset", "MAP_ASSISTANT_SCHEMA_POSTGRES": "ast"})

    def test_menu_path_can_still_be_set_per_environment(self):
        args = settings({**PLATFORM, "MAP_ASSISTANT_BVD_MENU_PATH": "/other"})
        self.assertEqual({**MENUS, "bvd": "/other"}, args.menu_paths)

    def test_model_and_tool_choice_settings(self):
        args = settings(PLATFORM)
        self.assertEqual(("on", "A"), (args.tool_choice, args.model))
        args = settings({**PLATFORM, "MAP_ASSISTANT_TOOL_CHOICE": "off", "MAP_ASSISTANT_MODEL": "B"})
        self.assertEqual(("off", "B"), (args.tool_choice, args.model))

    def test_start_checks_each_app_with_its_own_menu(self):
        args = settings(PLATFORM)
        with patch("app.main.parse_server_args", return_value=args), \
                patch("app.main.session_verifier", side_effect=KeyboardInterrupt) as verifier:
            main()
        verifier.assert_called_once_with(args.auth_url, menu_paths=MENUS)

    def test_wrong_settings_stop_the_start(self):
        for environ in ({**AUTH, "MAP_ASSISTANT_PLATFORM_URL": "http://127.0.0.1:5100/dtcloud-partner"},
                        {**AUTH, "MAP_ASSISTANT_PLATFORM_URL": "http://other.example"},
                        {**AUTH, "MAP_ASSISTANT_BVD_LICENSE_URL": "http://localhost:9090/other"},
                        {**PLATFORM, "MAP_ASSISTANT_DISABLED_APPS": "assets"},
                        {**PLATFORM, "MAP_ASSISTANT_TOOL_CHOICE": "yes"},
                        {**PLATFORM, "MAP_ASSISTANT_MODEL": "C"},
                        {**PLATFORM, "MAP_ASSISTANT_SCHEMA_POSTGRES": "ast"}):
            with self.subTest(environ), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                settings(environ)


class Reply(io.BytesIO):
    def read1(self, size=-1):
        return super().read(size)


class ExecutorTests(unittest.TestCase):
    MADINAH, MAKKAH = "003001", "002001"

    def setUp(self):
        self.now, self.sent, self.data = 0, [], []
        opener = Mock()
        opener.open.side_effect = self.reply
        self.tools = ToolExecutor(load_apps(), {"asset": ASSET, "bvd": BVD}, AUTH["MAP_ASSISTANT_AUTH_URL"],
                                  opener=opener, clock=lambda: self.now)
        self.session = Cities({self.MADINAH}, 1, {"asset": {self.MADINAH}, "bvd": {self.MAKKAH}})

    def reply(self, request, timeout):
        self.sent.append((request.get_method(), request.full_url, request.data, request.get_header("Cookie"), timeout))
        return Reply(json.dumps({"code": 200, "data": self.data}).encode())

    def run_tool(self, name, session=None, **arguments):
        return self.tools.run(name, arguments, self.session if session is None else session, "token")

    def test_only_the_declared_request_is_sent(self):
        self.run_tool("park_statistics", city=self.MADINAH)
        self.run_tool("aggregate_assets", city=self.MADINAH)
        self.run_tool("query_assets", city=self.MADINAH, assetType="park", limit=5)
        self.data = {"assetBuffer": None}
        self.run_tool("park_buffer", city=self.MADINAH, unqId="p&1=2")
        self.data = {}
        self.run_tool("building_license_status", city=self.MAKKAH)
        self.data = {"park": []}
        self.run_tool("search_parks", city=self.MADINAH, tokens=["ab"])
        self.assertEqual([
            ("GET", f"{ASSET}/api/asset/statistics?assetType=park&amanaCode=003001", None, 3),
            ("GET", f"{ASSET}/api/asset/statistics?amanaCode=003001", None, 3),
            ("GET", f"{ASSET}/api/asset/statistics?amanaCode=003001", None, 3),
            ("GET", f"{ASSET}/api/asset/buffer?type=park&amanaCode=003001&unqId=p%261%3D2", None, 3),
            ("GET", f"{BVD}/api/building/ncbm/get", None, 5),
            ("POST", f"{ASSET}/api/asset/list", b'{"amanaCode": "003001"}', 15),
        ], [(method, url, body, timeout) for method, url, body, _, timeout in self.sent])
        self.assertEqual({"JWT-TOKEN=token"}, {cookie for *_, cookie, _ in self.sent})

    def test_the_right_of_one_app_does_not_open_another(self):
        for name, city in (("aggregate_assets", self.MAKKAH), ("building_license_status", self.MADINAH)):
            with self.subTest(name), self.assertRaisesRegex(ToolError, "forbidden"):
                self.run_tool(name, city=city)
        for session in ({self.MADINAH}, (), Cities({self.MADINAH}, 1)):
            with self.subTest(session=session), self.assertRaisesRegex(ToolError, "forbidden"):
                self.run_tool("aggregate_assets", session, city=self.MADINAH)
        self.assertEqual([], self.sent)

    def test_input_outside_the_declaration_is_not_sent(self):
        good = {"city": self.MADINAH, "assetType": "school", "limit": 20}
        for change in ({"assetType": "bank"}, {"limit": 0}, {"limit": 21}, {"limit": True}, {"limit": "1"}, {"radius": 5}):
            with self.subTest(change), self.assertRaisesRegex(ToolError, "invalid_input"):
                self.run_tool("query_assets", **{**good, **change})
        for tokens in ([], ["a"], ["ab"] * 9, ["a" * 65], [1], "ab"):
            with self.subTest(tokens), self.assertRaisesRegex(ToolError, "invalid_input"):
                self.run_tool("search_parks", city=self.MADINAH, tokens=tokens)
        self.assertFalse(valid_input(load_apps()["asset"].tools["query_assets"].input_schema, {"city": self.MADINAH}))
        self.assertEqual([], self.sent)
        self.run_tool("query_assets", **good)
        self.assertEqual(1, len(self.sent))

    def test_cached_parks_stay_with_their_city_and_expire(self):
        session = Cities({self.MADINAH, self.MAKKAH}, 1, {"asset": {self.MADINAH, self.MAKKAH}})

        def names(city, token):
            found = self.run_tool("search_parks", session, city=city, tokens=[token])
            return [name for _, name, _ in found["matches"]]

        self.data = {"park": [{"unqId": "1", "parksandrecreationNameEn": "First"}]}
        self.assertEqual((["First"], []), (names(self.MADINAH, "first"), names(self.MADINAH, "second")))
        self.assertEqual(1, len(self.sent))
        self.data = {"park": [{"unqId": "2", "parksandrecreationNameEn": "Second"}]}
        self.assertEqual((["Second"], ["First"]), (names(self.MAKKAH, "second"), names(self.MADINAH, "first")))
        self.now = 1800
        self.assertEqual([], names(self.MADINAH, "first"))
        self.assertEqual(3, len(self.sent))
        with self.assertRaisesRegex(ToolError, "forbidden"):
            self.run_tool("search_parks", city=self.MAKKAH, tokens=["second"])

    def test_an_app_that_is_off_has_no_tools(self):
        tools = ToolExecutor(load_apps(), {"bvd": BVD}, AUTH["MAP_ASSISTANT_AUTH_URL"], opener=Mock())
        self.assertEqual((False, True), (tools.enabled("asset"), tools.enabled("bvd")))
        with self.assertRaisesRegex(ToolError, "unavailable"):
            tools.run("aggregate_assets", {"city": self.MADINAH}, self.session, "token")


if __name__ == "__main__":
    unittest.main()

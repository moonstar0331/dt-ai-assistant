"""Contract of ``/agent/run`` and ``/agent/ack`` over HTTP, with a synthetic platform and no local model."""

import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import monotonic, sleep
from types import SimpleNamespace
import unittest
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit
from urllib.request import ProxyHandler, Request, build_opener

from app.agent.results import ActionLedger, MemoryResultStore
from app.agent.router import asset_request, chosen_request, license_request, park_area_request, query_request, run_legacy
from app.agent.runner import AgentRunner, ToolNotAllowed
from app.agent.skills import SKILLS_DIR, SkillRegistry
from app.agent.workflow import create_plan
from app.api.routes import Cities, NoRedirect, create_server, session_verifier
from app.agent.tool_choice import ToolChooser
from app.tools.app_registry import APPS_DIR, load_apps, subject_tools
from app.tools.contracts import ToolContract, builtin_tools
from app.tools.executor import ToolExecutor
from app.tools.park_statistics import ParkStatistics
from app.tools.platform_api import ToolError, fetch_data

AUTH = "/api/get/user-context"
ASSET = "/dtcloud-partner/asset/api/asset/"
MENU = "/asset-analysis/preview"
BVD = "/dtcloud-partner/bvd/api/building/ncbm/get"
BVD_MENU = "/ncbm/preview"
ROUTING = Path(__file__).resolve().parents[1] / "evaluation/agent-routing/bvd-license.jsonl"
MADINAH, MAKKAH = "003001", "002001"
SQUARE = {"type": "Polygon", "coordinates": [[[39.6, 24.4], [39.7, 24.4], [39.7, 24.5], [39.6, 24.4]]]}
STATISTICS = [
    {"assetType": "School", "cnt": 7, "municipality1": "North", "municipality2": "A"},
    {"assetType": "School", "cnt": 5, "municipality1": "South", "municipality2": "B"},
    {"assetType": "Park", "cnt": 3, "municipality1": "North", "municipality2": "A"},
    {"assetType": "Hospital", "cnt": 2, "municipality1": "South", "municipality2": "B"},
]
PARKS = [
    {"unqId": "p-1", "parksandrecreationNameAr": "حديقة إدمان", "classification": 4},
    {"unqId": "p-2", "parksandrecreationNameAr": "حديقة النور الشرقية", "classification": 1},
    {"unqId": "p-3", "parksandrecreationNameAr": "حديقة النور الغربية", "classification": 1},
]
# token -> (member id, effective city). "moved" is the "madinah" member after a change of city.
MEMBERS = {"madinah": (1, MADINAH), "other": (2, MADINAH), "moved": (1, MAKKAH)}


def building_row(city, total, linked, **extra):
    """One NCBM row. The plain columns include informal settlements and are ten higher per figure."""
    unlinked = total - linked
    return {"amanaCode": city, "totalBuildingCount": total + 20, "spatialJoinedCount": linked + 10,
            "notSpatialJoinedCount": unlinked + 10, "totalBuildingCountPisExcluded": total,
            "spatialJoinedCountPisExcluded": linked, "notSpatialJoinedCountPisExcluded": unlinked, **extra}


def ncbm():
    return {"historyId": 9, "ncbmBuildingLicenseStats": [building_row(MAKKAH, 987654, 876543), building_row(MADINAH, 1000, 640)],
            "ncbmBuildingLicenseTypeStats": [building_row(MAKKAH, 987654, 876543, type="Makkah only")] + [
                building_row(MADINAH, 20 + number, 10, type=f"Use {number:02}") for number in range(12)],
            "ncbmLicenseStats": [{"amanaCode": MAKKAH, "count": 1, "createdAt": "2026-12-31T09:09:09"},
                                 {"amanaCode": MADINAH, "count": 1, "createdAt": "2026-12-29T01:00:05.123"},
                                 {"amanaCode": MADINAH, "count": 1, "createdAt": "2026-12-30T01:00:05"}]}


def app_urls(base, *, assets=True, bvd=True):
    return {name: base + prefix for name, prefix, on in (
        ("asset", ASSET.removesuffix("/api/asset/"), assets), ("bvd", BVD.removesuffix("/api/building/ncbm/get"), bvd)) if on}


WELLS = "/partner/water/api/wells"
WELLS_MENU = "/water/preview"


def texts(ko, en, ar="نص"):
    return {"ko": ko, "en": en, "ar": ar}


def wells_app():
    """An app that exists only here: what a new declaration can do without any Python."""
    return {"app": "water", "basePath": "/partner/water", "menuPath": WELLS_MENU, "tools": [{
        "name": "well_status", "description": "Count the wells of one city.",
        "choice": {"useWhen": "Use it for wells.", "lacks": "depth", "groupBy": ["none"], "words": ["우물", "deep well", "الآبار"],
                   "refuse": ["깊이", "depth"], "examples": [{"question": "우물 수", "groupBy": "none", "period": False}]},
        "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"],
                        "additionalProperties": False},
        "request": {"method": "GET", "path": "/api/wells", "arguments": {"amanaCode": "city"}},
        "limits": {"timeoutSeconds": 3, "maxResponseBytes": 65536},
        "read": {"city": "amana", "where": {"kind": "well"}, "json": "meta"},
        "answer": {"source": {"id": "wells", "title": texts("우물 통계", "Well statistics")},
                   "columns": {"label": texts("상태", "Status"), "count": texts("수", "Count")},
                   "total": texts("전체", "All"),
                   "figures": [{"field": "open", "label": texts("사용", "In use")}, {"field": "shut", "label": texts("폐쇄", "Shut")}],
                   "text": {"ko": "{city} 우물 {total}개 중 {open}개를 씁니다.", "en": "{open} of {total} wells in {city} are in use.",
                            "ar": "{city} {open}"},
                   "note": texts("실시간 값이 아닙니다.", "Not live.")}}]}


def wells(city, used, **extra):
    return {"amana": city, "kind": "well", "meta": json.dumps({"open": used, "shut": 5}), **extra}


class AgentApiTest(unittest.TestCase):
    def setUp(self):
        self.upstream_requests = []
        self.upstream = {"statistics": {"code": 200, "data": STATISTICS}, "list": {"code": 200, "data": {"park": PARKS}},
                         "buffer": {"code": 200, "data": {"assetBuffer": json.dumps(SQUARE)}},
                         BVD: {"code": 200, "data": ncbm()}}
        self.menus = [MENU, BVD_MENU]
        case = self

        class Platform(BaseHTTPRequestHandler):
            def reply(self):
                url = urlsplit(self.path)
                token = self.headers.get("Cookie", "").removeprefix("JWT-TOKEN=")
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                if url.path == AUTH:
                    member_id, city = MEMBERS.get(token, (None, None))
                    value = {"code": 401} if member_id is None else {"code": 200, "data": {
                        "member": {"memberId": member_id, "primaryType": "USER", "approvalState": 1, "effectiveCity": city},
                        "account": {"email": "test@example.invalid"},
                        "role": {"menus": [{"remotePath": path, "canRead": True} for path in case.menus]}}}
                else:
                    name = url.path.removeprefix(ASSET)
                    query = parse_qs(url.query)
                    case.upstream_requests.append((name, token, query or json.loads(body or b"{}")))
                    value = case.upstream.get(name, {"code": 404})
                raw = json.dumps(value).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            do_GET = do_POST = reply

            def log_message(self, *_args):
                pass

        self.base = f"http://127.0.0.1:{self.start(ThreadingHTTPServer(('127.0.0.1', 0), Platform))}"
        self.model, self.index = Mock(), Mock()
        self.ledger = ActionLedger()
        self.port = self.assistant()

    def start(self, server):
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        worker.start()
        self.addCleanup(worker.join, 3)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_port

    def assistant(self, *, plan=None, assets=True, bvd=True, prepare=None, chooser=None, apps=None, skills=None, live=None):
        urls = app_urls(self.base, assets=assets, bvd=bvd)
        if apps:
            urls |= {name: self.base + app.base_path for name, app in apps.items()}
        tools = ToolExecutor(apps or load_apps(), urls, self.base + AUTH,
                             opener=build_opener(ProxyHandler({}), NoRedirect()))
        server = create_server(
            ("127.0.0.1", 0), session_verifier(self.base + AUTH, menu_paths={
                "asset": MENU, "bvd": BVD_MENU,
                **{name: app.menu_path for name, app in (apps or {}).items() if name not in ("asset", "bvd")}}),
            plan=plan or create_plan(self.model, self.index), park_statistics=ParkStatistics(tools) if assets else None,
            agent_runner=AgentRunner(), skills=skills or SkillRegistry.load(builtin_tools()),
            app_tools=tools, result_store=MemoryResultStore(), action_ledger=self.ledger, tool_chooser=chooser,
            live_schema=live)
        if prepare is not None:
            prepare(server)
        return self.start(server)

    def post(self, path, body, token="madinah", *, port=None):
        connection = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=5)
        try:
            headers = {"Content-Type": "application/json"}
            if token is not None:
                headers["Cookie"] = f"JWT-TOKEN={token}"
            connection.request("POST", path, json.dumps(body, ensure_ascii=False).encode("utf-8"), headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    def test_park_count_does_not_need_a_verified_park_definition(self):
        from app.infrastructure.live_schema import LiveSchema
        from app.infrastructure.schema_catalog import PLATFORM_DDL, read_erd

        scope = json.loads((ROUTING.parents[2] / "knowledge/schema/scope.json").read_bytes())
        source = {"kind": "postgres", "id": "test", "version": "0" * 64, "status": "ready"}
        erd = {**read_erd(PLATFORM_DDL), "source": source}
        parks = {table["name"]: table for table in erd["tables"]}["ncdt.asset_park"]
        others = [table for table in erd["tables"] if table is not parks]
        # AST has the same columns in lower case.
        renamed = {**parks, "columns": [{**column, "name": column["name"].lower()} for column in parks["columns"]]}
        body = {key: value for key, value in self.body("메디나에 공원이 몇 개야?").items()
                if key in ("text", "surface", "state", "catalog")}
        for name, tables in (("complete", erd["tables"]), ("no park table", others), ("other column names", [*others, renamed])):
            with self.subTest(name):
                live = LiveSchema(Mock(source_id="test", read=Mock(return_value={**erd, "tables": tables})), scope,
                                  lambda schema: create_plan(self.model, self.index, schema_knowledge=schema),
                                  statistics_enabled=True, refresh_seconds=60)
                live.refresh()
                port = self.assistant(live=live)
                self.upstream_requests.clear()
                for path in ("/plan", "/agent/run"):
                    status, reply = self.post(path, body, port=port)
                    answer = reply.get("result", reply).get("answer") or ""
                    self.assertEqual((status, "자산 분석 통계에서 공원은" in answer), (200, True), (path, reply))
                self.assertEqual(len(self.upstream_requests), 2)

    @staticmethod
    def body(text, *, previous=None, revision=0, opened=False, city=None, ncbm_names=("NCBM Dashboard",), **extra):
        return {"text": text, "surface": "map",
                "state": {"assetServiceOpen": opened, "selectedCity": city, "today": "2026-12-30"},
                "catalog": {"layers": [{"key": "45", "names": ["Madinah Buildings", "메디나 빌딩"]}], "basemaps": [],
                            "services": [{"key": "asset-key", "names": ["Asset Analysis", "자산 분석"]},
                                         *({"key": f"ncbm-{index}", "names": ["Building Violation Detection", name]}
                                           for index, name in enumerate(ncbm_names))]},
                "conversationId": "c-1", "mapContext": {"revision": revision, "previousResultId": previous}, **extra}

    def run_agent(self, text, token="madinah", *, port=None, **options):
        return self.post("/agent/run", self.body(text, **options), token, port=port)

    def aggregate(self, token="madinah"):
        status, envelope = self.run_agent("메디나 시설 유형별로 집계해 줘", token)
        self.assertEqual(status, 200)
        return envelope

    def ack(self, run_id, status="ok", token="madinah", action="act-1"):
        return self.post("/agent/ack", {"runId": run_id, "actionId": action, "status": status}, token)

    # Tool choice by the local model

    def choosing(self):
        """Start an assistant with a fake model for the tool choice. Set its reply with ``reply``."""
        model = Mock()
        self.reply(model)
        chooser = ToolChooser(load_apps(), ("asset", "bvd"), model)
        return self.assistant(
            chooser=chooser, plan=lambda body, *, on_route=None, **_: on_route("plan") or {"steps": []}), model

    @staticmethod
    def reply(model, tool="none", group="none", period=False):
        model.complete.return_value = Mock(reply=json.dumps({"group_by": group, "period": period, "tool": tool}))

    def test_the_model_only_picks_the_tool_of_a_missed_question(self):
        port, model = self.choosing()
        for text, tool, group, expected in (
                ("메디나에 어떤 시설이 얼마나 있는지 숫자로 알려줘", "aggregate_assets", "facility_type", "합계 17건"),
                ("메디나에서 학교가 제일 많은 지자체 알려줘", "query_assets", "municipality", "가장 많은 지자체는 A(7건)"),
                ("메디나 건물 허가 보유율이 어떻게 돼?", "building_license_status", "none", "메디나")):
            with self.subTest(text):
                model.complete.reset_mock()
                self.reply(model, tool, group)
                status, envelope = self.run_agent(text, port=port)
                self.assertEqual((status, envelope["warnings"], envelope["trace"][0]["step"]), (200, [], "choose"))
                self.assertIn(expected, envelope["answer"])
                self.assertEqual(model.complete.call_count, 1)

    # A tool that exists only as a declaration

    def declared(self, wells_rows, *, app=None):
        """Start an assistant that also has the water app: one declaration and one Skill, no Python."""
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        copytree(APPS_DIR, Path(folder.name) / "apps")
        copytree(SKILLS_DIR, Path(folder.name) / "skills")
        (Path(folder.name) / "apps/water.json").write_text(json.dumps(app or wells_app()), encoding="utf-8")
        skill = Path(folder.name) / "skills/water"
        skill.mkdir()
        (skill / "SKILL.md").write_text("---\nname: water\ndescription: wells\n---\n", encoding="utf-8")
        (skill / "manifest.json").write_text(json.dumps({
            "name": "water", "version": "0.1.0", "routes": [], "allowedTools": ["well_status"], "allowedKinds": [],
            "limits": {"maxSteps": 3, "maxToolCalls": 1, "timeoutSeconds": 8}}), encoding="utf-8")
        self.upstream[WELLS] = {"code": 200, "data": wells_rows}
        self.menus = [MENU, BVD_MENU, WELLS_MENU]
        apps, model = load_apps(Path(folder.name) / "apps"), Mock()
        self.reply(model, "well_status")
        return self.assistant(
            apps=apps, skills=SkillRegistry.load(builtin_tools(apps=apps), Path(folder.name) / "skills"),
            chooser=ToolChooser(apps, apps, model),
            plan=lambda body, *, on_route=None, **_: on_route("plan") or {"steps": []}), model

    def test_a_declaration_alone_answers_a_question(self):
        port, _ = self.declared([wells(MAKKAH, 987654), wells(MADINAH, 1234), wells(MADINAH, 7, kind="pump"),
                                 wells(MADINAH, 7, meta=None)])
        for text, expected, labels in (("메디나 우물 몇 개야?", "메디나 우물 1,239개 중 1,234개를 씁니다. 실시간 값이 아닙니다.", ["전체", "사용", "폐쇄"]),
                                       ("How many deep-wells does Madinah have?",
                                        "1,234 of 1,239 wells in Madinah are in use. Not live.", ["All", "In use", "Shut"])):
            with self.subTest(text):
                self.upstream_requests.clear()
                status, envelope = self.run_agent(text, port=port, city=MAKKAH)
                self.assertEqual((status, envelope["answer"], envelope["skill"]), (200, expected, "water"))
                self.assertEqual([(row["label"], row["count"]) for row in envelope["table"]["rows"]],
                                 list(zip(labels, (1239, 1234, 5))))
                self.assertEqual(self.upstream_requests, [(WELLS, "madinah", {"amanaCode": [MADINAH]})])
                self.assertNotIn("987", json.dumps(envelope))

    def test_a_declared_tool_keeps_the_rights_of_its_own_menu(self):
        port, _ = self.declared([wells(MADINAH, 1)])
        self.assertEqual(self.run_agent("메카 우물 몇 개야?", port=port)[0], 403)
        self.menus = [MENU, BVD_MENU]
        self.assertEqual(self.run_agent("메디나 우물 몇 개야?", port=port)[0], 403)
        self.assertEqual(self.upstream_requests, [])
        for text in ("우물 몇 개야?", "메카와 메디나 우물 몇 개야?", "제다 우물 몇 개야?"):
            self.assertEqual(self.run_agent(text, port=port, city=MADINAH)[1]["warnings"], ["city_required"])

    def test_a_declared_tool_refuses_what_it_does_not_have(self):
        port, model = self.declared([wells(MADINAH, 1)])
        for text in ("메디나 우물 깊이", "메디나 우물이 작년에 몇 개였어?", "메디나 구역별 우물 수", "메디나 지자체마다 우물이 몇 개야?",
                     "메디나 우물을 용도별로", "우물 레이어 보여줘", "메디나 샘은 몇 개야?", "deepwells depth in Madinah"):
            with self.subTest(text):
                self.assertEqual(self.run_agent(text, port=port)[1]["skill"], "map-control")
        # Another tool must not answer it either, whether the model or a word rule would take it.
        for text, tool in (("메디나 우물 있는 건물 허가 현황 알려줘", "building_license_status"), ("메디나 우물 있는 시설 유형별로 집계해 줘", "aggregate_assets"),
                           ("메디나 우물 있는 학교를 지자체별로 집계해 줘", "query_assets")):
            with self.subTest(text):
                self.reply(model, tool, "municipality" if tool == "query_assets" else "none")
                self.assertEqual(self.run_agent(text, port=port)[1]["skill"], "map-control")
        self.assertEqual(self.upstream_requests, [])

    def test_bad_declared_replies_never_become_a_number(self):
        port, _ = self.declared([])
        self.assertEqual(self.run_agent("메디나 우물 몇 개야?", port=port)[1]["warnings"], ["empty"])
        good = wells(MADINAH, 1)
        for rows in ([good, good], {"rows": []}, [1], [{**good, "meta": "{"}], [{**good, "meta": "[]"}], [{**good, "meta": {"open": 1}}],
                     [{**good, "meta": '{"open": 1}'}], [{**good, "meta": '{"open": -1, "shut": 5}'}],
                     [{**good, "meta": '{"open": 1.5, "shut": 5}'}], [{**good, "meta": '{"open": true, "shut": 5}'}],
                     [{**good, "meta": '{"open": 1, "open": 2, "shut": 5}'}]):
            with self.subTest(rows):
                self.upstream[WELLS] = {"code": 200, "data": rows}
                status, envelope = self.run_agent("메디나 우물 몇 개야?", port=port)
                self.assertEqual((status, envelope["error"]), (503, "unavailable"))

    def test_figures_can_be_plain_fields_of_the_row(self):
        app = wells_app()
        app["tools"][0]["read"] = {"city": "amana"}
        del app["tools"][0]["answer"]["total"]
        app["tools"][0]["answer"]["text"] = texts("{city} {open}", "{city} {open}", "{city} {open}")
        port, _ = self.declared([{"amana": MADINAH, "open": 3, "shut": 4}], app=app)
        self.assertEqual(self.run_agent("메디나 우물 몇 개야?", port=port)[1]["answer"], "메디나 3 실시간 값이 아닙니다.")

    def test_red_zone_buildings_come_from_the_declaration(self):
        def row(name, city, kind="3Dtiles", **figures):
            return {"name": name, "amanaCode": city, "resourceType": kind, "metadata": json.dumps(figures) if figures else None}

        figures = {"red_out": 1000, "red_in_licensed": 25, "red_in_unlicensed": 300, "licensed_count": 77777, "unlicensed_count": 88888}
        api = "/dtcloud-partner/bvd/api/building/statistics/resource"
        self.upstream[api] = {"code": 200, "data": [row("A_1", MADINAH, **figures), row("A_2", MADINAH),
                                                    row("T_1", MADINAH, "WMSImagery")]}
        apps, model = load_apps(), Mock()
        self.reply(model, "building_red_zone")
        port = self.assistant(apps=apps, chooser=ToolChooser(apps, apps, model))
        self.menus = ["statistics"]
        for text, part in (("메디나 레드존 안에 인허가 없는 건물 수", "건물 1,325채 중 Red Zone 밖은 1,000채"),
                           ("How many licensed buildings are inside the red zone in Madinah?", "Of 1,325 buildings in Madinah"),
                           ("كم عدد المباني بدون رخصة داخل المنطقة الحمراء في المدينة المنورة؟", "1,325")):
            with self.subTest(text):
                self.upstream_requests.clear()
                status, envelope = self.run_agent(text, port=port)
                self.assertEqual((status, envelope["skill"], envelope["warnings"]), (200, "building-violation", []))
                self.assertIn(part, envelope["answer"])
                self.assertEqual([row["count"] for row in envelope["table"]["rows"]], [1325, 1000, 25, 300])
                self.assertNotIn("77777", json.dumps(envelope))  # the licence figures differ from those of NCBM
                self.assertEqual(self.upstream_requests, [(api, "madinah", {"amanaCode": [MADINAH]})])
        self.menus = [BVD_MENU]  # the NCBM menu alone does not open the statistics
        self.assertEqual(self.run_agent("메디나 레드존 건물 수", port=port)[0], 403)

    def test_red_zone_conditions_the_model_may_overlook(self):
        apps = load_apps()

        def chosen(text, group="none"):
            model = Mock()
            self.reply(model, "building_red_zone", group)
            return chosen_request(ToolChooser(apps, apps, model), {"text": text}, subject_tools(apps, text))

        for text in ("메디나 적색 구역별 건물 수", "عدد المباني حسب المنطقة الحمراء في مكة", "عدد المباني بدون رخصة في المناطق الحمراء في مكة",
                     "메디나 빨간 구역 안 허가 없는 건물 수", "Unlicensed buildings in the red area of Makkah"):
            with self.subTest(text):
                self.assertEqual(chosen(text)[0], "declared")
        for text in ("메디나 레드존 위반 건수", "메디나 레드존 주거용 건물 수", "메디나 레드존 안 학교 수", "메디나 레드존 건물 면적", "레드존이 뭐야?",
                     "Buildings in the red zone of Madinah last week", "메디나 레드존 건물 수 지난주", "المباني في المنطقة الحمراء في مكة الأسبوع الماضي", "메디나 레드존 동별 건물 수",
                     "메디나 레드존 건물 용도별", "What is the red zone?", "메디나 레드존 레이어 켜줘", "메디나 인허가 없는 건물 수"):
            with self.subTest(text):
                self.assertIsNone(chosen(text))

    def test_every_declared_answer_has_one_skill(self):
        skills = SkillRegistry.load(builtin_tools())
        for app in load_apps().values():
            for name, tool in app.tools.items():
                self.assertTrue(tool.answer is None or skills.for_tool(name), name)

    def test_the_red_zone_is_never_ignored(self):
        # Without the model the question takes the existing path; it must not get the licence figures of the whole city.
        self.model.complete.side_effect = RuntimeError
        previous = self.aggregate()["resultId"]
        self.upstream_requests.clear()
        for text in ("메디나 레드존 안에 인허가 없는 건물 수", "그중 레드존 안에 있는 학교만 보여줘", "메디나 빨간 구역 안 허가 없는 건물 수"):
            self.assertFalse(self.run_agent(text, previous=previous)[1].get("actions"), text)
        self.assertEqual(self.upstream_requests, [])

    def test_a_malformed_body_reaches_the_check_of_the_plan(self):
        port, model = self.declared([])
        for body in ([], "x", {"text": 1}):
            self.assertEqual(self.post("/agent/run", body, port=port)[1]["skill"], "map-control")
        model.complete.assert_not_called()

    def test_a_recognized_question_does_not_wait_for_the_model(self):
        port, model = self.choosing()
        for text in ("메디나 시설 유형별로 집계해 줘", "메디나 건물 인허가 현황 알려줘"):
            self.assertEqual(self.run_agent(text, port=port)[1]["warnings"], [])
        model.complete.assert_not_called()

    def test_the_choice_of_the_model_gives_no_right(self):
        port, model = self.choosing()
        self.reply(model, "aggregate_assets")
        self.assertEqual(self.run_agent("메카 시설이 전부 얼마나 있어?", port=port)[0], 403)
        self.menus = [MENU]  # the asset menu alone does not open the building licences
        self.reply(model, "building_license_status")
        self.assertEqual(self.run_agent("메디나 건물 허가 보유율이 어떻게 돼?", port=port)[0], 403)
        self.assertEqual(self.upstream_requests, [])

    def test_a_choice_the_tool_cannot_answer_takes_the_existing_path(self):
        port, model = self.choosing()
        for text, reply in (
                ("메디나 시설이 작년에 몇 개였어?", ("aggregate_assets", "none", True)),
                # The model overlooked the condition, so the word rules have to stop it.
                ("메디나 시설이 2020년에 몇 개였어?", ("aggregate_assets", "none")),
                ("메디나 시설이 작년에 몇 개였어?", ("aggregate_assets", "none")),
                ("메디나 지자체마다 시설이 몇 개야?", ("aggregate_assets", "none")),
                ("메디나 동별 학교 수", ("query_assets", "municipality")),
                ("메디나 지자체별 건물 허가는?", ("building_license_status", "none")),
                ("메디나 불법 건물은 몇 채야?", ("building_license_status", "none")),
                ("메디나 시설을 동네마다 세어 줘", ("aggregate_assets", "other")),
                ("메디나 건물 허가를 지자체마다 세어 줘", ("building_license_status", "municipality")),
                ("메디나 건물 허가 발급 건수", ("building_license_status", "none")),
                ("메디나 병원마다 의사 수는?", ("query_assets", "municipality")),
                ("메디나 학교와 병원이 많은 지자체는?", ("query_assets", "municipality")),
                ("그중 시설 수가 많은 것은?", ("aggregate_assets", "none")),
                ("시설 통계 API 주소는?", ("aggregate_assets", "none")),
                ("메디나 공원은 몇 군데쯤 있어?", ("park_statistics", "none")),
                ("메디나 빌딩 보여줘", ("none", "none")), ("메디나 빌딩 보여줘", ("made_up", "none"))):
            with self.subTest(text, reply=reply):
                self.reply(model, *reply)
                status, envelope = self.run_agent(text, port=port)
                self.assertEqual((status, envelope["skill"]), (200, "map-control"))
        self.assertEqual(self.upstream_requests, [])

    def test_a_failing_model_leaves_the_question_to_the_existing_path(self):
        port, model = self.choosing()
        for reply in ("", "{", "[]", "null", '{"tool": ["x"], "group_by": "none", "period": false}'):
            with self.subTest(reply):
                model.complete.return_value = Mock(reply=reply)
                self.assertEqual(self.run_agent("메디나 시설 총괄표", port=port)[1]["skill"], "map-control")
        for error in (RuntimeError, TimeoutError, http.client.IncompleteRead(b"")):
            model.complete.side_effect = error
            self.assertEqual(self.run_agent("메디나 시설 총괄표", port=port)[1]["skill"], "map-control")

    def test_the_tools_of_an_app_that_is_off_are_not_offered(self):
        model = Mock()
        self.reply(model)
        chooser = ToolChooser(load_apps(), ("asset",), model)
        chooser.choose("x")
        messages, schema = model.complete.call_args.args
        self.assertNotIn("building_license_status", str(messages) + str(schema))
        self.assertFalse(ToolChooser(load_apps(), (), model).ready)

    def test_a_tool_with_a_subject_does_not_change_the_other_prompts(self):
        def asked(enabled, text):
            model = Mock()
            self.reply(model)
            apps = load_apps()
            ToolChooser(apps, enabled, model).choose(text, subject_tools(apps, text))
            return model.complete.call_args and str(model.complete.call_args.args)

        text = "메디나 학교 수"
        self.assertEqual(asked(("asset", "bvd"), text), asked(("asset", "bvd", "bvd-statistics"), text))
        red_zone = asked(("asset", "bvd", "bvd-statistics"), "메디나 레드존 건물 수")
        self.assertIn("building_red_zone", red_zone)
        self.assertNotIn("building_license_status", red_zone)
        self.assertIsNone(asked(("asset", "bvd"), "메디나 레드존 건물 수"))  # the app is off: no tool, no waiting

    def test_a_chosen_park_area_finds_the_named_park(self):
        port, model = self.choosing()
        self.reply(model, "search_parks")
        text = "Show me the surroundings of حديقة النور park in Madinah"
        self.assertIsNone(park_area_request({"text": text}))
        _, asked = self.run_agent("메디나 حديقة النور 주변 영역 표시해 줘", port=port)
        _, chosen = self.run_agent(text, port=port)
        self.assertEqual((chosen["warnings"], [a["tool"] for a in chosen["actions"]]),
                         (asked["warnings"], [a["tool"] for a in asked["actions"]]))

    # Building licences (BVD)

    def test_license_status_matches_the_screen_figures_of_the_callers_city(self):
        status, envelope = self.run_agent("메디나 건물 인허가 현황 알려줘")
        self.assertEqual((status, envelope["skill"], envelope["warnings"]), (200, "building-violation", []))
        self.assertEqual([(row["assetType"], row["count"]) for row in envelope["table"]["rows"]],
                         [("total", 1000), ("linked", 640), ("unlinked", 360)])
        for part in ("1,000채", "640채", "360채", "2026-12-30 01:00", "뺀", "불법 건물이라는 뜻이 아닙니다"):
            self.assertIn(part, envelope["answer"])
        self.assertEqual(self.upstream_requests, [(BVD, "madinah", {})])
        self.model.complete.assert_not_called()

    def test_license_reply_never_shows_another_city(self):
        for text in ("메디나 건물 인허가 현황 알려줘", "메디나 건물 인허가를 용도별로 보여줘"):
            reply = json.dumps(self.run_agent(text)[1], ensure_ascii=False)
            for secret in ("987,654", "987654", "876543", "876,543", "Makkah only", "09:09"):
                self.assertNotIn(secret, reply)

    def test_license_by_purpose_shows_ten_and_the_rest(self):
        for text, view, first, rest in (("메디나 건물 인허가를 용도별로 보여줘", "linked", ("Use 00", 10), 20),
                                        ("메디나에서 인허가 없는 건물을 용도별로 보여줘", "unlinked", ("Use 11", 21), 21)):
            with self.subTest(view=view):
                rows = self.run_agent(text)[1]["table"]["rows"]
                self.assertEqual((len(rows), rows[0]["label"], rows[0]["count"], rows[-1]["count"]), (11, *first, rest))
                self.assertEqual({row["assetType"] for row in rows}, {view})

    def test_license_needs_the_bvd_menu_and_the_city(self):
        for text, menus in (("메카 건물 인허가 현황 알려줘", [MENU, BVD_MENU]), ("메디나 건물 인허가 현황 알려줘", [MENU])):
            with self.subTest(text=text, menus=menus):
                self.menus = menus
                status, envelope = self.run_agent(text)
                self.assertEqual((status, envelope["error"]), (403, "forbidden"))
        self.assertEqual(self.upstream_requests, [])
        self.menus = [BVD_MENU]
        self.assertEqual(self.run_agent("메디나 건물 인허가 현황 알려줘")[0], 200)
        self.assertEqual(self.run_agent("메디나 시설 유형별로 집계해 줘")[0], 403)

    def test_license_asks_for_a_supported_city(self):
        for text, city in (("건물 인허가 현황 알려줘", None), ("타이프 건물 인허가 현황", MADINAH), ("제다 건물 인허가 현황 알려줘", MADINAH),
                           ("메카와 메디나 건물 인허가 현황 알려줘", None)):
            with self.subTest(text=text):
                status, envelope = self.run_agent(text, city=city)
                self.assertEqual((status, envelope["warnings"]), (200, ["city_required"]))
        self.assertEqual(self.upstream_requests, [])

    SCREEN_STEPS = [{"tool": "service.open", "args": {"service": "ncbm-0"}}, {"tool": "ncbm.selectCity", "args": {"amana": MADINAH}}]

    def license_result(self, text="메디나 건물 인허가 현황 알려줘", **options):
        return self.run_agent(text, **options)[1]["resultId"]

    def planner_port(self):
        """A server whose planner only reports that it was asked."""
        return self.assistant(plan=lambda _body, on_route, **_options: (on_route("plan"), {"decision": "no_action"})[1])

    def test_license_followup_prepares_the_screen_of_the_same_city(self):
        for first in ("메디나 건물 인허가 현황 알려줘", "메디나 건물 인허가를 용도별로 보여줘"):
            previous = self.license_result(first)
            self.upstream_requests.clear()
            for text, words in (("NCBM 화면에서 보여줘", "준비했습니다"), ("NCBM 열어줘", "메디나"), ("메디나를 NCBM에서 보여줘", "메디나"),
                                ("인허가 화면에서 보여줘", "메디나"), ("그 결과를 NCBM 대시보드로 열어줘", "메디나"),
                                ("Show it in NCBM", "Prepared"), ("Open the NCBM dashboard", "Prepared"),
                                ("اعرضها في شاشة NCBM", "تم تجهيز"), ("افتح NCBM", "تم تجهيز"),
                                ("건물 인허가 현황을 NCBM에서 보여줘", "메디나"), ("NCBM 대시보드에서 인허가 현황 보여줘", "메디나"),
                                ("메디나 건물 인허가 현황을 NCBM에서 보여줘", "메디나"), ("NCBM에서 보고 싶어", "메디나"),
                                ("NCBM 화면 열어 줄래?", "메디나"), ("Show the building license status in NCBM", "Prepared"),
                                ("Can you open NCBM for Madinah, please?", "Prepared"),
                                ("اعرض حالة رخص المباني في NCBM", "تم تجهيز"), ("هل يمكنك فتح NCBM؟", "تم تجهيز"),
                                ("افتح NCBM في المدينة المنورة", "في المدينة المنورة")):
                with self.subTest(first=first, text=text):
                    # The city selected in Asset Analysis is another one on purpose.
                    status, envelope = self.run_agent(text, previous=previous, city=MAKKAH, revision=3)
                    self.assertEqual((status, envelope["skill"]), (200, "building-violation"))
                    self.assertEqual(envelope["actions"], [{"id": "act-1", "kind": "plan", "steps": self.SCREEN_STEPS}])
                    self.assertIn(words, envelope["answer"])
                    self.assertEqual(self.ack(envelope["runId"], token="other")[0], 404)
                    self.assertEqual(self.ack(envelope["runId"]), (200, {"ok": True}))
            self.assertEqual(self.upstream_requests, [])

    def test_license_screen_leaves_other_requests_to_the_planner(self):
        port = self.planner_port()
        previous, facilities = self.license_result(port=port), self.run_agent("메디나 시설 유형별로 집계해 줘", port=port)[1]["resultId"]
        for text, options in (("NCBM 열어줘", {}), ("NCBM 열어줘", {"previous": "res-unknown"}), ("NCBM 열어줘", {"previous": facilities}),
                              ("NCBM 열어줘", {"previous": previous, "token": "other"}), ("NCBM 열어줘", {"previous": previous, "token": "moved"}),
                              *((text, {"previous": previous}) for text in (
                                  "메카를 NCBM 화면에서 보여줘", "제다 NCBM 화면 열어줘", "NCBM 닫아줘", "NCBM 레이어 보여줘", "NCBM 열지 말고 닫아줘",
                                  "Close NCBM", "Don't open NCBM", "Show NCBM layers", "أغلق NCBM", "메디나 빌딩 보여줘", "화면에서 보여줘",
                                  "Open NCBM for Taif", "Open NCBM in Dammam", "افتح شاشة NCBM لمدينة الطائف", "다른 도시 NCBM 화면 보여줘",
                                  "Open NCBM for the other city", "Open NCBM and zoom in", "메디나를 NCBM에서 보여주고 줌인해줘",
                                  "NCBM 화면 보여줘 그리고 위성 지도로 바꿔줘", "NCBM 화면이 안 보여", "Never open NCBM",
                                  "NCBM 화면은 어떻게 열어?", "How do I open NCBM?", "كيف أفتح NCBM؟"))):
            with self.subTest(text=text, options=options):
                status, envelope = self.run_agent(text, port=port, **options)
                self.assertEqual((status, envelope["skill"], envelope["actions"]), (200, "map-control", []))
        self.menus = [MENU]
        self.assertEqual(self.run_agent("NCBM 열어줘", port=port, previous=previous)[1]["skill"], "map-control")

    def test_license_screen_needs_exactly_one_ncbm_service(self):
        previous = self.license_result()
        for names, warning in (((), "ncbm_service_missing"), (("NCBM Dashboard", "NCBM old"), "ncbm_service_ambiguous")):
            with self.subTest(names=names):
                envelope = self.run_agent("NCBM 화면에서 보여줘", previous=previous, ncbm_names=names)[1]
                self.assertEqual((envelope["actions"], envelope["warnings"]), ([], [warning]))
                self.assertEqual(self.ack(envelope["runId"])[0], 404)

    def test_figures_can_be_asked_again_after_a_license_answer(self):
        previous = self.license_result()
        for text in ("메디나 건물 인허가 현황 알려줘", "메디나 건물 인허가 통계 보여줘", "메디나 NCBM 건물 인허가 통계 보여줘"):
            with self.subTest(text=text):
                self.assertIn("table", self.run_agent(text, previous=previous)[1])

    def test_facility_followup_does_not_read_a_license_result(self):
        envelope = self.run_agent("그중 학교만 표시해 줘", previous=self.license_result())[1]
        self.assertEqual((envelope["actions"], envelope["warnings"]), ([], ["no_previous_result"]))

    def test_license_without_configuration_leaves_the_question_alone(self):
        plan = Mock(side_effect=lambda _body, on_route, **_options: (on_route("knowledge"), {"decision": "no_answer"})[1])
        port = self.assistant(plan=plan, bvd=False)
        envelope = self.run_agent("메디나 건물 인허가 현황 알려줘", port=port)[1]
        self.assertEqual((envelope["skill"], envelope["result"]), ("platform-guide", {"decision": "no_answer"}))
        self.assertEqual(self.run_agent("메디나 시설 유형별로 집계해 줘", port=port)[0], 200)

    def test_bad_license_replies_never_become_a_number(self):
        def changed(change):
            data = ncbm()
            change(data)
            return {"code": 200, "data": data}

        mixed = changed(lambda data: data["ncbmBuildingLicenseStats"][1].update(spatialJoinedCountPisExcluded=None))
        negative = changed(lambda data: data["ncbmBuildingLicenseStats"][1].update(spatialJoinedCountPisExcluded=-1))
        for reply, status, error in (({"code": 500, "msg": "SQL detail"}, 503, "unavailable"), ({"code": 403}, 403, "forbidden"),
                                     ({"code": 200, "data": []}, 503, "unavailable"), (mixed, 503, "unavailable"),
                                     (negative, 503, "unavailable"),
                                     ({"code": 200, "data": {"pad": "x" * (2 * 1024 * 1024)}}, 503, "unavailable")):
            with self.subTest(status=status):
                self.upstream[BVD] = reply
                got, envelope = self.run_agent("메디나 건물 인허가 현황 알려줘")
                self.assertEqual((got, envelope["error"]), (status, error))
                self.assertNotIn("SQL", json.dumps(envelope))

    def test_license_reply_without_optional_parts(self):
        data = ncbm()
        data["ncbmBuildingLicenseStats"] = data["ncbmBuildingLicenseStats"][:1]
        self.upstream[BVD] = {"code": 200, "data": data}
        self.assertEqual(self.run_agent("메디나 건물 인허가 현황 알려줘")[1]["warnings"], ["empty"])
        old = {key: value for key, value in building_row(MADINAH, 1000, 640).items() if "Pis" not in key}
        self.upstream[BVD] = {"code": 200, "data": {"ncbmBuildingLicenseStats": [old]}}
        envelope = self.run_agent("메디나 건물 인허가 현황 알려줘")[1]
        self.assertEqual((envelope["table"]["rows"][0]["count"], envelope["warnings"]), (1020, ["as_of_unknown"]))
        self.assertIn("포함한", envelope["answer"])

    def test_license_questions_in_three_languages(self):
        for line in ROUTING.read_text(encoding="utf-8").splitlines():
            case = json.loads(line)
            with self.subTest(id=case["id"]):
                intent = license_request({"text": case["text"]})
                self.assertEqual(intent and (intent["lang"], intent["view"]),
                                 case["expected"] and (case["lang"], case["expected"]))
        self.assertIsNotNone(asset_request({"text": "메디나 시설 유형별로 집계해 줘"}))

    # Facility counts

    def test_a_question_is_never_taken_by_the_wrong_tool(self):
        # A missed question is not wrong: it takes the existing path. The count keeps the rules from getting narrower.
        for name, recognized in (("asset", 16), ("unseen", 10)):
            count = 0
            for line in ROUTING.with_name(f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
                case = json.loads(line)
                payload = {"text": case["text"]}
                query, license_intent = query_request(payload), license_request(payload)
                found = {f"query_assets:{query['type']}"} if query else set()
                found |= {"aggregate_assets"} if asset_request(payload) else set()
                found |= {"park_area"} if park_area_request(payload) else set()
                found |= {f"building_license_status:{license_intent['view']}"} if license_intent else set()
                count += bool(found)
                with self.subTest(case["id"]):
                    self.assertLessEqual(found, {case["expected"]})
            self.assertGreaterEqual(count, recognized)
        for text in ("메카 허가 안 난 건물들 용도별로 몇 채씩이야?", "메카 허가가 안 나 있는 건물 용도별 현황",
                     "메디나 허가 안 났던 건물 용도별 현황", "메디나 허가가 안났는데 건물 용도별 현황은?"):
            self.assertEqual(license_request({"text": text})["view"], "unlinked")

    def test_aggregation_sums_the_live_response_with_the_callers_session(self):
        envelope = self.aggregate()
        self.assertEqual((envelope["status"], envelope["skill"], envelope["actions"]), ("SUCCEEDED", "asset-analysis", []))
        self.assertEqual({row["assetType"]: row["count"] for row in envelope["table"]["rows"]},
                         {"school": 12, "hospital": 2, "park": 3, "mosque": 0})
        self.assertIn("17건", envelope["answer"])
        self.assertTrue(envelope["resultId"].startswith("res-"))
        self.assertEqual(self.upstream_requests, [("statistics", "madinah", {"amanaCode": [MADINAH]})])
        self.model.complete.assert_not_called()

    def test_trace_holds_step_names_and_times_only(self):
        envelope = self.aggregate()
        self.assertEqual([entry["step"] for entry in envelope["trace"]], ["validate", "aggregate_assets", "store_result"])
        self.assertTrue(all(entry.keys() == {"step", "ms", "ok"} for entry in envelope["trace"]))

    def test_municipality_counts_use_the_approved_template(self):
        status, envelope = self.run_agent("메디나 학교를 지자체별로 집계해 줘")
        self.assertEqual(status, 200)
        self.assertEqual([(row["label"], row["count"]) for row in envelope["table"]["rows"]], [("A", 7), ("B", 5)])
        self.assertEqual([entry["step"] for entry in envelope["trace"]], ["validate", "query_assets", "store_result"])

    def test_municipality_answer_names_the_one_with_the_most(self):
        for text, expected in (("메디나 학교를 지자체별로 집계해 줘", "가장 많은 지자체는 A(7건)입니다."),
                               ("School counts by municipality in Madinah", "The most are in A (7)."),
                               ("عدد المدارس حسب البلدية في المدينة المنورة", "العدد الأكبر في A (7).")):
            with self.subTest(text):
                answer = self.run_agent(text)[1]["answer"]
                self.assertIn(expected, answer)
                for planned in ("계획 공원", "planned parks", "المخططة"):
                    self.assertNotIn(planned, answer)
        self.assertIn("계획 공원", self.run_agent("메디나 공원을 지자체별로 집계해 줘")[1]["answer"])

    def test_the_most_is_named_only_when_it_is_clear(self):
        from app.agent.workflows.asset_query import _most

        tied = [("A", 7), ("B", 7), ("C", 1)]
        self.assertEqual(_most(tied, "ko"), " 가장 많은 지자체는 A, B(각 7건)입니다.")
        self.assertEqual(_most(tied, "en"), " The most are in A, B (7 each).")
        self.assertEqual(_most(tied, "ar"), " العدد الأكبر في A، B (7 لكل منها).")
        self.assertEqual(_most([(None, 9), ("A", 7)], "ko"), " 이름이 확인된 지자체 중 가장 많은 지자체는 A(7건)입니다.")
        self.assertEqual(_most([(None, 9), ("A", 7)], "en"), " Among named municipalities, the most are in A (7).")
        for groups in ([], [(None, 9)], [("A", 0)], [(name, 3) for name in "ABCD"], [("B", 7), ("A", 5), ("A", 5)]):
            self.assertEqual(_most(groups, "ko"), "")

    def test_city_outside_the_session_is_refused_before_any_data_request(self):
        for text in ("메카 시설 유형별로 집계해 줘", "메카 학교를 지자체별로 집계해 줘", "메카 حديقة إدمان 주변 영역 보여줘"):
            with self.subTest(text=text):
                status, envelope = self.run_agent(text)
                self.assertEqual((status, envelope["error"], envelope["status"]), (403, "forbidden", "FAILED"))
                self.assertNotIn("answer", envelope)
        self.assertEqual(self.upstream_requests, [])

    def test_another_city_is_never_answered_with_the_selected_one(self):
        for text in ("리야드 시설 유형별로 집계해 줘", "리야드 학교를 지자체별로 집계해 줘", "담맘 시설 유형별로 집계해 줘", "젯다 시설 유형별로 집계해 줘",
                     "Facility counts by type in Jeddah", "School counts by municipality in Yanbu",
                     "عدد المرافق حسب النوع في الرياض", "عدد المدارس حسب البلدية في الطائف",
                     "메디나와 리야드 시설 유형별로 집계해 줘", "리야드 공원 حديقة النور 주변 영역 표시해 줘"):
            with self.subTest(text):
                status, envelope = self.run_agent(text, city=MADINAH)
                self.assertEqual((status, envelope["warnings"]), (200, ["city_required"]))
        self.assertEqual(self.upstream_requests, [])
        # Without a place in the sentence the selected city still answers, and a park may carry the name of another city.
        self.assertEqual(self.run_agent("시설 유형별로 집계해 줘", city=MADINAH)[1]["warnings"], [])
        self.assertEqual(park_area_request({"text": "메디나 حديقة الرياض 주변 영역 표시해 줘"})["cities"], [MADINAH])

    def test_figures_about_a_facility_are_not_facility_counts(self):
        for text in ("메카 병원 병상 수를 지자체별로 집계해 줘", "메디나 학교 학생 수를 지자체별로 집계해 줘",
                     "메디나 시설 면적을 시설 유형별로 집계해 줘", "Hospital bed counts by municipality in Madinah",
                     "Student counts per municipality for schools in Madinah", "Total area of parks by municipality, counts",
                     "Summary of the area of parks by municipality in Madinah",
                     "عدد أسرة المستشفيات حسب البلدية في مكة", "عدد الطلاب في المدارس حسب البلدية في مكة"):
            with self.subTest(text):
                self.assertIsNone(query_request({"text": text}))
                self.assertIsNone(asset_request({"text": text}))
        for text in ("Facility counts by type in the Madinah area", "Facility counts by type in the selected area",
                     "직원용 시설 유형별 집계해 줘"):
            with self.subTest(text):
                self.assertIsNotNone(asset_request({"text": text}))

    def test_missing_city_asks_instead_of_guessing(self):
        status, envelope = self.run_agent("시설 유형별로 집계해 줘")
        self.assertEqual((status, envelope["warnings"]), (200, ["city_required"]))
        self.assertEqual(self.upstream_requests, [])

    def test_failed_statistics_never_become_a_count(self):
        for reply, status, error in (({"code": 500, "data": STATISTICS}, 503, "unavailable"),
                                     ({"code": 403}, 403, "forbidden"),
                                     ({"code": 200, "data": [{"assetType": "School", "cnt": -1}]}, 503, "unavailable")):
            with self.subTest(reply=reply["code"], error=error):
                self.upstream["statistics"] = reply
                actual, envelope = self.run_agent("메디나 시설 유형별로 집계해 줘")
                self.assertEqual((actual, envelope["error"], envelope["failedStep"]), (status, error, "aggregate_assets"))
                self.assertFalse(envelope.keys() & {"answer", "table", "resultId"})

    def test_unconfigured_statistics_say_so(self):
        status, envelope = self.run_agent("메디나 시설 유형별로 집계해 줘", port=self.assistant(assets=False))
        self.assertEqual((status, envelope["warnings"]), (200, ["asset_not_configured"]))

    # Follow-up and ACK

    def test_followup_prepares_map_steps_and_records_one_ack(self):
        previous = self.aggregate()["resultId"]
        status, envelope = self.run_agent("그중 학교만 표시해 줘", previous=previous)
        self.assertEqual((status, envelope["resultId"], envelope["warnings"]), (200, previous, []))
        self.assertEqual(envelope["actions"], [{"id": "act-1", "kind": "plan", "steps": [
            {"tool": "service.open", "args": {"service": "asset-key"}},
            {"tool": "asset.selectCity", "args": {"amana": MADINAH}},
            {"tool": "asset.setFacilityType", "args": {"assetType": "school"}}]}])
        self.assertIn("준비했습니다", envelope["answer"])

        run_id = envelope["runId"]
        self.assertEqual(self.ack(run_id, token="other"), (404, {"error": "not_found"}))
        self.assertEqual(self.ack(run_id, action="act-2"), (404, {"error": "not_found"}))
        self.assertEqual(self.ack(run_id, status="done"), (400, {"error": "invalid_input"}))
        self.assertEqual(self.ack(run_id, token=None), (401, {"error": "unauthorized"}))
        self.assertEqual(self.ack(run_id), (200, {"ok": True}))
        self.assertEqual(self.ack(run_id, status="failed"), (409, {"error": "already_acked"}))

    def test_followup_skips_steps_the_open_service_already_has(self):
        previous = self.aggregate()["resultId"]
        _, envelope = self.run_agent("그중 학교만 표시해 줘", previous=previous, opened=True, city=MADINAH)
        self.assertEqual([step["tool"] for step in envelope["actions"][0]["steps"]], ["asset.setFacilityType"])

    def test_followup_reads_again_after_the_map_changed(self):
        previous = self.aggregate()["resultId"]
        self.upstream["statistics"] = {"code": 200, "data": [{"assetType": "School", "cnt": 40}]}
        _, envelope = self.run_agent("그중 학교만 표시해 줘", previous=previous, revision=1)
        self.assertEqual(envelope["warnings"], ["refreshed"])
        self.assertNotEqual(envelope["resultId"], previous)
        self.assertIn("40건", envelope["answer"])

    def test_followup_cannot_use_a_missing_or_foreign_result(self):
        previous = self.aggregate()["resultId"]
        for token, result_id, warning in (("madinah", None, "no_previous_result"), ("madinah", "res-unknown", "result_expired"),
                                          ("other", previous, "result_expired"), ("moved", previous, "result_expired")):
            with self.subTest(token=token, warning=warning):
                status, envelope = self.run_agent("그중 학교만 표시해 줘", token, previous=result_id)
                self.assertEqual((status, envelope["actions"], envelope["warnings"]), (200, [], [warning]))
        self.assertEqual(len(self.upstream_requests), 1)

    def test_followup_with_no_records_prepares_nothing(self):
        previous = self.aggregate()["resultId"]
        _, envelope = self.run_agent("그중 모스크만 표시해 줘", previous=previous)
        self.assertEqual((envelope["actions"], envelope["warnings"]), ([], ["empty_type"]))

    # Park surroundings

    def test_park_area_returns_the_service_polygon_for_one_park(self):
        status, envelope = self.run_agent("메디나 حديقة إدمان 주변 영역 보여줘")
        self.assertEqual(status, 200)
        step = envelope["actions"][0]["steps"][0]
        self.assertEqual((step["tool"], step["args"]["name"]), ("map.showGeoJson", "حديقة إدمان"))
        self.assertEqual(json.loads(step["args"]["geojson"]), SQUARE)
        self.assertIn("300m", envelope["answer"])
        self.assertEqual([name for name, _, _ in self.upstream_requests], ["list", "buffer"])
        self.assertEqual(self.ack(envelope["runId"], status="cancelled"), (200, {"ok": True}))

    def test_park_area_does_not_choose_between_similar_or_unknown_names(self):
        for text, warning in (("메디나 حديقة النور 주변 영역 보여줘", "park_ambiguous"),
                              ("메디나 حديقة السلام 주변 영역 보여줘", "park_not_found"),
                              ("메디나 공원 주변 영역 보여줘", "park_name_required")):
            with self.subTest(warning=warning):
                _, envelope = self.run_agent(text)
                self.assertEqual((envelope["actions"], envelope["warnings"]), ([], [warning]))
        self.assertNotIn("buffer", [name for name, _, _ in self.upstream_requests])

    # Compatibility with /plan

    def test_agent_run_wraps_the_same_reply_as_plan(self):
        reply = {"decision": "plan", "steps": [{"tool": "layer.show", "args": {"layer": "45"}}], "candidates": []}
        self.model.complete.return_value = SimpleNamespace(
            reply=json.dumps(reply), prompt_tokens=1, output_tokens=1, finish="stop", thinking=False)
        envelope_body = self.body("메디나 빌딩 보여줘")
        plan_body = {key: value for key, value in envelope_body.items() if key not in ("conversationId", "mapContext")}
        status, plain = self.post("/plan", plan_body)
        self.assertEqual((status, plain["decision"], plain["steps"]), (200, "plan", reply["steps"]))
        self.assertFalse(plain.keys() & {"runId", "trace", "actions", "skill"})
        for body in (envelope_body, plan_body):
            status, envelope = self.post("/agent/run", body)
            self.assertEqual((status, envelope["result"], envelope["skill"]), (200, plain, "map-control"))
            self.assertEqual([entry["step"] for entry in envelope["trace"]], ["plan"])

    def test_other_answer_routes_keep_their_skill_and_reply(self):
        self.index.search.return_value = []
        self.model.complete.return_value = SimpleNamespace(
            reply="not json", prompt_tokens=1, output_tokens=1, finish="stop", thinking=False)
        for text, skill in (("지도 API 문서 어디서 볼 수 있어?", "platform-guide"), ("일조 분석은 뭘 알려줘?", "platform-guide"),
                            ("공원 데이터에는 어떤 항목이 있어?", "data-info")):
            with self.subTest(text=text):
                body = self.body(text)
                _, plain = self.post("/plan", {key: body[key] for key in ("text", "surface", "state", "catalog")})
                status, envelope = self.post("/agent/run", body)
                self.assertEqual((status, envelope["skill"], envelope["result"]), (200, skill, plain))

    def test_timeout_is_reported_as_recoverable(self):
        port = self.assistant(plan=Mock(side_effect=TimeoutError))
        status, envelope = self.run_agent("메디나 빌딩 보여줘", port=port)
        self.assertEqual((status, envelope["error"], envelope["failedStep"], envelope["recoverable"]),
                         (504, "timeout", "plan", True))

    def test_park_count_is_a_counted_tool_and_keeps_the_plan_reply(self):
        self.upstream["statistics"] = {"code": 200, "data": [{"cnt": 11}, {"cnt": 3}]}
        for text, steps in (("메디나에 공원이 몇 개야?", ["plan", "park_statistics"]), ("메카에 공원이 몇 개야?", ["plan"])):
            with self.subTest(text=text):
                body = self.body(text)
                _, plain = self.post("/plan", {key: body[key] for key in ("text", "surface", "state", "catalog")})
                status, envelope = self.post("/agent/run", body)
                self.assertEqual((status, envelope["skill"], envelope["result"]), (200, "data-info", plain))
                self.assertEqual([entry["step"] for entry in envelope["trace"]], steps)
        self.assertEqual({query["amanaCode"][0] for _, _, query in self.upstream_requests}, {MADINAH})

    def test_the_slot_is_free_before_the_reply_is_sent(self):
        def linger(server):
            send = server.RequestHandlerClass.send_json

            def slow_send(handler, status, value):
                send(handler, status, value)
                sleep(0.3)

            server.RequestHandlerClass.send_json = slow_send

        port = self.assistant(prepare=linger)
        self.assertEqual([self.run_agent("시설 유형별로 집계해 줘", port=port)[0] for _ in range(2)], [200, 200])

    def test_plan_does_not_accept_agent_fields(self):
        self.assertEqual(self.post("/plan", self.body("메디나 빌딩 보여줘")), (400, {"error": "invalid_input"}))
        self.model.complete.assert_not_called()

    def test_invalid_model_reply_has_the_same_status_on_both_paths(self):
        self.model.complete.return_value = SimpleNamespace(
            reply="not json", prompt_tokens=1, output_tokens=1, finish="stop", thinking=False)
        body = self.body("메디나 빌딩 보여줘")
        status, envelope = self.post("/agent/run", body)
        self.assertEqual((status, envelope["error"], envelope["failedStep"], envelope["status"]),
                         (502, "invalid_reply", "plan", "FAILED"))
        plan_body = {key: value for key, value in body.items() if key not in ("conversationId", "mapContext")}
        self.assertEqual(self.post("/plan", plan_body), (502, {"error": "invalid_reply"}))

    def test_bad_context_or_session_is_rejected_before_any_work(self):
        text = "메디나 시설 유형별로 집계해 줘"
        for extra in ({"mapContext": {"revision": -1, "previousResultId": None}}, {"mapContext": {"revision": 0}},
                      {"mapContext": {"revision": True, "previousResultId": None}}, {"conversationId": ""}, {"unknown": 1}):
            with self.subTest(extra=extra):
                status, reply = self.post("/agent/run", {**self.body(text), **extra})
                self.assertEqual((status, reply["error"]), (400, "invalid_input"))
        for token in (None, "expired"):
            self.assertEqual(self.run_agent(text, token), (401, {"error": "unauthorized"}))
        self.assertEqual(self.upstream_requests, [])

    def test_only_one_request_runs_at_a_time(self):
        entered, release = Event(), Event()
        self.addCleanup(release.set)

        def slow_plan(_body, **_options):
            entered.set()
            release.wait(3)
            return {"decision": "no_action", "steps": [], "candidates": []}

        port = self.assistant(plan=slow_plan)
        first = Thread(target=self.run_agent, args=("메디나 빌딩 보여줘",), kwargs={"port": port}, daemon=True)
        first.start()
        self.assertTrue(entered.wait(3))
        self.assertEqual(self.run_agent("메디나 시설 유형별로 집계해 줘", port=port), (503, {"error": "busy"}))
        release.set()
        first.join(3)
        self.assertEqual(self.run_agent("메디나 시설 유형별로 집계해 줘", port=port)[0], 200)


class AgentRunnerTest(unittest.TestCase):
    @staticmethod
    def skill(steps=6, tools=4, seconds=30):
        return SimpleNamespace(
            name="demo", limits={"maxSteps": steps, "maxToolCalls": tools, "timeoutSeconds": seconds},
            allowed_tools={"read": ToolContract("read", "internal", "read"), "data": ToolContract("data", "data", "read")})

    def test_step_and_tool_limits_stop_the_run(self):
        def steps(skill, count):
            return lambda ctx: (ctx.set_skill(skill), [ctx.step("s", lambda: None) for _ in range(count)])

        def tools(skill, count):
            return lambda ctx: (ctx.set_skill(skill), [ctx.call_tool("read", lambda _timeout: None) for _ in range(count)])

        # The server limits, then the tighter limits of one Skill.
        for handler, steps in ((steps(self.skill(), 7), 6), (tools(self.skill(), 5), 4),
                               (steps(self.skill(steps=2), 3), 2), (tools(self.skill(tools=1), 2), 1)):
            envelope = AgentRunner().run("demo", handler)
            self.assertEqual((envelope["error"], envelope["status"], len(envelope["trace"])), ("limit_exceeded", "FAILED", steps))

    def test_undeclared_tool_is_never_called(self):
        called = Mock()

        def handler(ctx):
            ctx.set_skill(self.skill())
            ctx.call_tool("write", called)

        envelope = AgentRunner().run("demo", handler)
        self.assertEqual((envelope["error"], envelope["failedStep"], envelope["executed"]), ("forbidden", "skill-check", False))
        called.assert_not_called()

    def test_data_tool_needs_a_city_of_the_session(self):
        called = Mock()
        for city, cities, allowed in ((MADINAH, {MADINAH}, True), (MAKKAH, {MADINAH}, False), (None, {MADINAH}, False),
                                      (MADINAH, None, False)):
            with self.subTest(city=city, cities=cities):
                called.reset_mock()
                envelope = AgentRunner().run(
                    "demo", lambda ctx: (ctx.set_skill(self.skill()), ctx.call_tool("data", called, city=city)), cities=cities)
                self.assertEqual((envelope["status"] == "SUCCEEDED", called.called), (allowed, allowed))

    def test_a_tool_is_told_the_time_left_since_the_run_started(self):
        seen = []

        def handler(ctx):
            ctx.step("wait", lambda: sleep(0.2))
            ctx.set_skill(self.skill(seconds=5))
            ctx.call_tool("read", seen.append)

        AgentRunner().run("demo", handler)
        self.assertTrue(0 < seen[0] <= 4.8, seen)

    def test_legacy_route_is_bound_before_the_answer_is_made(self):
        work, skills = Mock(return_value={"steps": []}), SkillRegistry.load(builtin_tools())
        for route, error in (("plan", None), ("unknown", "forbidden")):
            with self.subTest(route=route):
                work.reset_mock()
                envelope = AgentRunner().run("demo", lambda ctx: run_legacy(
                    ctx, skills, lambda on_route: (on_route(route), work())[1]))
                self.assertEqual((envelope.get("error"), work.called), (error, error is None))
        envelope = AgentRunner().run("demo", lambda ctx: run_legacy(ctx, skills, lambda on_route: work()))
        self.assertEqual(envelope["error"], "forbidden")

    def test_only_the_owner_skill_may_draw_server_built_geometry(self):
        skills, result = SkillRegistry.load(builtin_tools()), {"steps": [{"tool": "map.showGeoJson", "args": {}}]}
        skills.check_steps(skills.get("asset-analysis"), result)
        with self.assertRaises(ToolNotAllowed):
            skills.check_steps(skills.get("map-control"), result)

    def test_deadline_and_cancel_stop_before_the_next_step(self):
        called = Mock()
        self.assertEqual(AgentRunner(timeout=0).run("demo", lambda ctx: ctx.step("s", called))["error"], "timeout")
        runner = AgentRunner()
        envelope = runner.run("demo", lambda ctx: (runner.cancel(ctx.run_id), ctx.step("s", called)))
        self.assertEqual(envelope["status"], "CANCELED")
        called.assert_not_called()


class PlatformApiTest(unittest.TestCase):
    """``fetch_data`` against a server that answers in chunks, optionally slowly."""

    def fetch(self, chunks, *, delay=0, header_delay=0, max_bytes=1000, timeout=2, read=fetch_data):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                try:
                    self.wfile.write(b"HTTP/1.0 200 OK\r\n")
                    for number in range(10 if header_delay else 0):
                        self.wfile.write(f"X-Slow-{number}: 1\r\n".encode())
                        sleep(header_delay)
                    self.wfile.write(b"\r\n")
                    for chunk in chunks:
                        self.wfile.write(chunk)
                        sleep(delay)
                except OSError:
                    pass

            def log_message(self, *_args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        worker.start()
        try:
            return read(build_opener(ProxyHandler({})), Request(f"http://127.0.0.1:{server.server_port}/"),
                        max_bytes=max_bytes, timeout=timeout)
        finally:
            server.shutdown()
            server.server_close()
            worker.join(3)

    def test_reply_in_several_chunks_is_joined(self):
        self.assertEqual(self.fetch([b'{"code": 200, ', b'"data": [1]}'], delay=0.05), [1])

    def test_trickling_reply_stops_at_the_total_time(self):
        for slow in ({"chunks": [b" "] * 10, "delay": 0.2}, {"chunks": [b"{}"], "header_delay": 0.2}):
            with self.subTest(slow=slow.keys()):
                waited = []

                def timed(*args, **options):
                    started = monotonic()
                    try:
                        return fetch_data(*args, **options)
                    finally:
                        waited.append(monotonic() - started)

                with self.assertRaises(TimeoutError):
                    self.fetch(**slow, timeout=0.5, read=timed)
                self.assertLess(waited[0], 0.9)

    def test_real_tools_stop_when_no_time_is_left(self):
        opener = Mock()
        base = "http://127.0.0.1:1"
        tools = ToolExecutor(load_apps(), app_urls(base), base + AUTH, opener=opener)
        session = Cities({MADINAH}, 1, {"asset": {MADINAH}, "bvd": {MADINAH}})
        for name, extra in (("aggregate_assets", {}), ("query_assets", {"assetType": "school", "limit": 1}),
                            ("search_parks", {"tokens": ["name"]}), ("park_buffer", {"unqId": "p-1"}),
                            ("building_license_status", {})):
            with self.subTest(name), self.assertRaises(TimeoutError):
                tools.run(name, {"city": MADINAH, **extra}, session, "t", timeout=0)
        self.assertEqual(ParkStatistics(tools).read(MADINAH, session, "t", timeout=0).status, "unavailable")
        opener.open.assert_not_called()

    def test_silent_server_and_spent_time_are_timeouts(self):
        for timeout in (0.2, 0, -1):
            with self.subTest(timeout=timeout), self.assertRaises(TimeoutError):
                self.fetch([b"", b"{}"], delay=0.6, timeout=timeout)

    def test_bad_replies_have_a_fixed_error(self):
        for body, code in ((b'{"code": 200, "data": "' + b"x" * 1000 + b'"}', "unavailable"), (b"[]", "unavailable"),
                           (b'{"code": 200,', "unavailable"), (b'{"code": 500, "data": []}', "unavailable"),
                           (b'{"code": 401}', "forbidden")):
            with self.subTest(body=body[:20]), self.assertRaises(ToolError) as caught:
                self.fetch([body])
            self.assertEqual(caught.exception.code, code)


if __name__ == "__main__":
    unittest.main()

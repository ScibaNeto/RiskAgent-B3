import hashlib
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from src.live_server import create_server
from src.run_reports import run_catalog


class ReportsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def archive(self, name, close):
        folder = self.root / name
        folder.mkdir()
        (folder / "phase2_report.md").write_text("relatório", encoding="utf8")
        prices = f"Date,Close\n2026-11-25,{close}\n".encode()
        (folder / "precos.csv").write_bytes(prices)
        entry = dict(asset="PETR4", provider="Yahoo Finance", start_date="2026-11-25",
                     end_date="2026-11-25", price_count=1, sha256=hashlib.sha256(prices).hexdigest(),
                     validation={"status": "passed"},
                     quality={"snapshot": "precos.csv", "excluded_dates": [], "completeness": "incompleto"})
        manifest = dict(created_at_utc="2026-11-26T01:00:00Z", coverage_status="partial", assets=[entry])
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
        (folder / "phase2_forecasts.csv").write_text(
            "date,asset,model,var_pct,return_pct\n2026-11-24,PETR4,GJR-GARCH t,-9,7\n"
            "2026-11-25,PETR4,GJR-GARCH t,-3,1\n", encoding="utf8")
        return folder

    def test_revisions_and_missing_data(self):
        old = self.archive("run_a", 40)
        self.archive("run_b", 44)
        catalog = run_catalog(self.root)
        self.assertEqual([catalog[k]["assets"]["PETR4"]["metrics"][0]["value"] for k in ("run_a", "run_b")], [40, 44])
        sheet = catalog["run_a"]["assets"]["PETR4"]
        self.assertEqual([m["value"] for m in sheet["metrics"]], [40, 1, -3])
        self.assertTrue(sheet["notes"])
        self.assertTrue(all(m["value"] is None for m in catalog["run_b"]["assets"]["VALE3"]["metrics"]))
        (old / "precos.csv").write_bytes(b"changed")
        bad = run_catalog(self.root)["run_a"]["assets"]["PETR4"]
        self.assertTrue(all(m["value"] is None for m in bad["metrics"]))

    def test_http_returns_exact_embedded_sheet(self):
        self.archive("run_a", 40)
        catalog = run_catalog(self.root)
        panel = dict(run="run_a", snapshot="v1", reports=catalog)
        page = self.root / "index.html"
        page.write_text("const run=" + json.dumps(panel) + ";", encoding="utf8")
        server = create_server(page, self.root, 0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()

        def get(path):
            connection = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                connection.request("GET", path)
                response = connection.getresponse()
                return response.status, json.loads(response.read())
            finally:
                connection.close()

        prefix = "/api/v1/runs"
        status, index = get(prefix)
        self.assertEqual((status, index["active_run"]), (200, "run_a"))
        url = prefix + "/run_a/assets/PETR4"
        status, body = get(url + "?snapshot=v1")
        self.assertEqual(status, 200)
        for key, value in catalog["run_a"]["assets"]["PETR4"].items():
            self.assertEqual(body[key], value)
        self.assertEqual(get(url + "?snapshot=v0")[0], 409)
        self.assertEqual(get(prefix + "/run_b/assets/PETR4")[0], 404)
        self.assertEqual(get(prefix + "/run_a/assets/ITUB4")[0], 404)

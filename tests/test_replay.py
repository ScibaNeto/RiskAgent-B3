import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src import replay
from src.b3_sessions import daily_log_returns
from src.known_prices import snapshot_prices


class ReplayTests(unittest.TestCase):
    def test_versioned_inputs_match_reference_settings_and_returns(self):
        folder = replay.ROOT / "outputs/phase2_1/runs" / replay.RUN
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
        self.assertEqual(manifest["settings"], replay.risk.risk_settings())
        for entry in manifest["assets"]:
            series = snapshot_prices(folder, entry)
            self.assertEqual(len(daily_log_returns(series)), entry["return_count"])
        ledger = replay.ROOT / "outputs/prediction"
        original = (ledger / "2026-11-26/forecast.json").read_bytes()
        outcome = json.loads((ledger / "2026-11-26/realized-1.json").read_text())
        self.assertEqual(hashlib.sha256(original).hexdigest(), outcome["forecast_sha256"])

    def test_single_changed_cell_and_missing_table_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            source = path / "original"
            dest = path / "new"
            source.mkdir()
            dest.mkdir()
            (source / "result.csv").write_text("asset,value\nPETR4,0.125\n")
            with self.assertRaises(ValueError):
                replay.verify_tables(source, dest)
            (dest / "result.csv").write_text("asset,value\nPETR4,0.126\n")
            with self.assertRaises(AssertionError):
                replay.verify_tables(source, dest)
            (dest / "result.csv").write_text("asset,value\nPETR4,0.125\n")
            self.assertEqual(replay.verify_tables(source, dest), {"result.csv": 1})

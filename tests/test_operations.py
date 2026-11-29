import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from src import daily_update, market_context, model_registry
from src.b3_sessions import _schedule
from src.market_data import write_json


class OperationsTests(unittest.TestCase):
    def test_source_cadence_and_retry(self):
        now = datetime(2026, 11, 27, 20, tzinfo=timezone.utc)
        record = {"known": now.isoformat()}
        latest = {"record": record, "failure": None}
        self.assertEqual(market_context.next_check("ibge", latest), now + timedelta(hours=3))
        self.assertEqual(market_context.next_check("cvm", latest), now + timedelta(hours=24))
        latest["failure"] = {"known": (now + timedelta(hours=4)).isoformat()}
        self.assertEqual(market_context.next_check("ibge", latest), now + timedelta(hours=4, minutes=30))

    def test_failed_prices_still_publish_and_retry_preserves_attempt(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            run = root / "outputs/phase2_1/runs/run_demo"
            run.mkdir(parents=True)
            for file in ("phase2_report.md", "data_quality.json"):
                (run / file).touch()
            write_json(run / "data_quality.json", {"assets": {"PETR4": {"fallback_reason": "sem conexão"}}})
            checks = {k: "dentro do intervalo" for k in market_context.PARSERS}
            def cached(store, key, when):
                date = "2020-01-01"
                value = ([{"published": date}] if key == "ibge" else {"period": date, "date": date})
                return {"record": {"known": when.isoformat(), "data": value}, "failure": None}
            with (patch.object(daily_update, "ROOT", root),
                  patch.object(market_context, "refresh", return_value=checks),
                  patch.object(market_context, "history", side_effect=cached),
                  patch.object(daily_update, "already_current", side_effect=[False, True]),
                  patch.object(daily_update.subprocess, "run", side_effect=[OSError("sem rede"), None, None, None]) as cli):
                with self.assertRaises(RuntimeError):
                    daily_update.update()
                first, = (root / "outputs/operations").glob("*/*.json")
                original = first.read_bytes()
                failed = json.loads(original)
                self.assertEqual(failed["stages"]["previsões"], "aguardando preços")
                self.assertEqual(failed["stages"]["painel"], "ok")
                self.assertTrue(any("tolerância" in a for a in failed["alerts"]))
                success = daily_update.update()
                self.assertTrue(any("cache validado" in alert for alert in success["alerts"]))
                self.assertEqual(success["risk_run"], "run_demo")
                self.assertEqual(success["prices"], "reutilizada")
                self.assertEqual(first.read_bytes(), original)
                self.assertEqual(len(list(first.parent.glob("*.json"))), 2)
                self.assertEqual(cli.call_count, 4)

    def test_promotion_uses_verified_outcomes_all_horizons_and_explicit_decision(self):
        schedule = _schedule(2025, 2026)
        version = model_registry.model_version()
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with self.assertRaises(ValueError):
                model_registry.approve(root, version)
            paths = []
            for i in range(model_registry.MIN_OUTCOMES):
                origin = schedule.index[i]
                path = root / str(origin.date()) / "forecast.json"
                rows = [dict(horizon=h, target=str(schedule.index[i+h].date()), model=.8, baseline=.5)
                        for h in model_registry.HORIZONS]
                write_json(path, dict(model_sha256=version, origin=str(origin.date()),
                                      issued=schedule.iloc[i].close.isoformat(), after_next_open=False, forecasts=rows))
                for row in rows:
                    h = row["horizon"]
                    outcome = path.parent / f"realized-{h}.json"
                    write_json(outcome, dict(up=1, known_at=schedule.iloc[i+h].close.isoformat(),
                                             forecast_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
                paths.append(path)
            self.assertTrue(model_registry.review(root, version)["eligible"])
            self.assertFalse(model_registry.approved(root, version))
            last = paths[-1].parent / "realized-60.json"
            original = last.read_bytes()
            edited = json.loads(original)
            edited["known_at"] = schedule.iloc[0].close.isoformat()
            write_json(last, edited)
            self.assertFalse(model_registry.review(root, version)["eligible"])
            edited = json.loads(original)
            edited["forecast_sha256"] = "outra"
            write_json(last, edited)
            with self.assertRaises(ValueError):
                model_registry.approve(root, version)
            last.write_bytes(original)
            model_registry.approve(root, version)
            self.assertTrue(model_registry.approved(root, version))
            self.assertFalse(model_registry.approved(root, "diferente"))

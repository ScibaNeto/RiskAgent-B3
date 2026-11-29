"""Atualização incremental após o fechamento. Use --watch para manter a rotina local ativa."""
import argparse
import json
import logging
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
from filelock import FileLock

if __package__:
    from .data_manifest import file_sha256
    from .b3_sessions import completed_sessions
else:
    from data_manifest import file_sha256
    from b3_sessions import completed_sessions

ROOT = Path(__file__).resolve().parents[1]


def already_current(runs: Path, session: str) -> bool:
    for quality in sorted(runs.glob("*/data_quality.json"), reverse=True):
        if not (quality.parent / "phase2_report.md").is_file():
            continue
        root = quality.parent.resolve()
        try:
            records = json.loads(quality.read_text("utf-8"))["assets"]
            if set(records) != {"PETR4", "VALE3", "IBOV"}:
                return False
            for record in records.values():
                if record["last_completed_session"] != session or record["stale_sessions"] != 0:
                    return False
                snapshot = (root / record["snapshot"]).resolve()
                if not snapshot.is_relative_to(root) or not snapshot.is_file():
                    return False
                if file_sha256(snapshot) != record["sha256"]:
                    return False
        except (OSError, KeyError, TypeError, ValueError) as exc:
            logging.warning("Relatório de qualidade inutilizável em %s: %s", root, exc)
            return False
        return True
    return False


def update():
    if __package__:
        from .market_context import BR, MAX_AGE_DAYS, PARSERS, STORE, history, next_check, observation_date, refresh
        from .market_data import write_json
    else:
        from market_context import BR, MAX_AGE_DAYS, PARSERS, STORE, history, next_check, observation_date, refresh
        from market_data import write_json

    runs = ROOT / "outputs/phase2_1/runs"
    runs.mkdir(parents=True, exist_ok=True)
    with FileLock(str(runs / ".daily.lock"), timeout=60):
        now = pd.Timestamp.now(tz="UTC")
        start = (now - pd.Timedelta(days=30)).strftime("%Y-%m-%d")
        session = str(completed_sessions(start, now)[-1].date())
        path = ROOT / "outputs/operations" / session / (now.strftime("%Y%m%dT%H%M%S%fZ") + ".json")
        attempt = dict(started=now.isoformat(), session=session, stages={}, sources={}, alerts=[])
        errors = []
        def stage(name, action):
            try:
                result = action()
                attempt["stages"][name] = "ok"
                return result
            except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
                attempt["stages"][name] = "falhou"
                attempt["alerts"].append(f"{name}: {exc}")
                errors.append(exc)
                return None

        def execute(*args):
            subprocess.run([sys.executable, *args], cwd=ROOT, check=True)

        def context():
            checks = refresh()
            cutoff = pd.Timestamp.now(tz="UTC")
            for source in PARSERS:
                latest = history(STORE, source, cutoff)
                record, failure = latest["record"], latest["failure"]
                due = next_check(source, latest)
                date = observation_date(source, record)
                age = (cutoff.tz_convert(BR).date() - pd.Timestamp(date).date()).days if date else None
                if age is not None and age > MAX_AGE_DAYS[source]:
                    attempt["alerts"].append(f"{source.upper()}: observação de {date} excede a tolerância de {MAX_AGE_DAYS[source]} dias.")
                attempt["sources"][source] = dict(observation=date, check=checks[source], known=record["known"] if record else None,
                    error=failure["error"] if failure else None, next_check=due.isoformat() if due else None)
                if failure or not record:
                    policy = "última versão válida preservada" if record else "sem versão válida"
                    attempt["alerts"].append(f"{source.upper()}: {policy}.")

        def prices():
            reused = already_current(runs, session)
            if not reused:
                execute(str(ROOT / "src/phase2_risk_engine_v2.py"), "--strict-cache", "--max-stale-sessions", "0")
            if not reused and not already_current(runs, session):
                raise ValueError(f"Falta uma execução validada para o pregão {session}.")
            current = next(path for path in sorted(runs.glob("*/data_quality.json"), reverse=True)
                           if (path.parent / "phase2_report.md").is_file())
            attempt["risk_run"] = current.parent.name
            quality = json.loads(current.read_text(encoding="utf8"))["assets"]
            for asset, record in quality.items():
                if record.get("fallback_reason"):
                    attempt["alerts"].append(f"{asset}: cache validado em uso. {record['fallback_reason']}")
            return "reutilizada" if reused else "atualizada"

        write_json(path, attempt)
        stage("contexto", context)
        write_json(path, attempt)
        attempt["prices"] = stage("preços e risco", prices)
        if attempt["prices"]:
            stage("previsões", lambda: execute("-m", "src.prospective"))
        else:
            attempt["stages"]["previsões"] = "aguardando preços"
            attempt["alerts"].append(f"Preços pendentes para {session}. Consulte a data do relatório anterior.")
        attempt["stages"]["painel"] = "em publicação"
        write_json(path, attempt)
        stage("painel", lambda: execute(str(ROOT / "painel.py"), "--sem-abrir"))
        attempt["finished"] = pd.Timestamp.now(tz="UTC").isoformat()
        write_json(path, attempt)
        print(f"Pregão {session} · {path}", flush=True)
        for alert in attempt["alerts"]:
            logging.warning("%s", alert)
        if errors:
            raise RuntimeError("Rotina parcial. Consulte o registro da tentativa.") from errors[0]
        return attempt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--watch", action="store_true")
    args = parser.parse_args()
    if args.watch:
        while True:
            try:
                update()
            except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
                logging.error("Atualização falhou. Nova tentativa em 30 minutos. %s", exc)
            time.sleep(1800)
    else:
        update()

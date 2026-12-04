"""Gera e abre o painel de risco da execução local mais recente."""
import argparse
import csv
import hashlib
import json
import webbrowser
from datetime import datetime, timezone
from src import market_context, prediction, prospective, opportunity
from pathlib import Path

import pandas as pd
from src.b3_sessions import session_prices
from src.run_reports import run_catalog
from src.model_registry import model_version, review
from src.known_prices import snapshot_prices
from src.market_data import atomic_bytes

ROOT = Path(__file__).resolve().parent


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def asset_history(run, manifest):
    entries = {entry["asset"]: entry for entry in manifest["assets"]}
    if not {"PETR4", "IBOV"} <= entries.keys() or not (run / "phase2_forecasts.csv").exists():
        return []
    prices = pd.concat({key: snapshot_prices(run, entries[key]) for key in ("PETR4", "IBOV", "VALE3") if key in entries}, axis=1)
    frame = session_prices(prices)
    frame["drawdown"] = 100 * (frame.PETR4 / frame.PETR4.cummax() - 1)
    forecasts = pd.read_csv(run / "phase2_forecasts.csv", parse_dates=["date"])
    model = forecasts.loc[(forecasts.asset == "PETR4") & (forecasts.model == "GJR-GARCH t")].set_index("date")
    frame = frame.join(model[["return_pct", "var_pct"]], validate="one_to_one")
    frame.insert(0, "date", frame.index.strftime("%Y-%m-%d"))
    return json.loads(frame.to_json(orient="records", date_format="iso", double_precision=10))


def build(runs, output, *, cutoff=None, outputs=None):
    outputs = ROOT / "outputs" if outputs is None else outputs
    required = ["manifest.json", "phase2_2_tail.csv", "phase2_3_stress.csv", "phase2_report.md"]
    for run in sorted(runs.glob("run_*"), reverse=True):
        if all((run / name).is_file() for name in required):
            break
    else:
        raise ValueError("Gere uma execução com python src/phase2_risk_engine_v2.py e abra o painel novamente.")
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf8"))
    data = {"run": run.name, "created": manifest["created_at_utc"],
            "tail": read_rows(run / required[1]), "stress": read_rows(run / required[2]),
            "history": asset_history(run, manifest), "coverage": manifest["coverage_status"]}
    cutoff = cutoff or datetime.now(timezone.utc)
    data["context"] = {source: market_context.history(market_context.STORE, source, cutoff)
                       for source in market_context.PARSERS}
    data["technical"] = market_context.technical(data["history"])
    try:
        data["horizons"] = {h: prediction.evaluate(data["history"], horizon=h) for h in prediction.HORIZONS}
        data["prediction"] = data["horizons"][1]
    except ValueError as exc:
        data["prediction"] = {"error": str(exc)}
    data["prospective"] = prospective.report(outputs / "prediction")
    day = data["history"][-1]["date"] if data["history"] else None
    quality = {entry["asset"]: entry.get("quality", {}) for entry in manifest["assets"]}
    data["scanner"] = opportunity.scan(data, quality, opportunity.latest_risks(run, day), cutoff)
    data["regime"] = market_context.market_regime(data["history"])
    for key, filename in (("levels", "phase2_2_coverage.csv"), ("factors", "phase2_3_factors.csv")):
        source = run / filename
        data[key] = read_rows(source) if source.is_file() else []
    if not data["tail"] or not data["stress"]:
        raise ValueError(f"A execução {run.name} tem tabelas vazias.")
    template = (ROOT / "src" / "painel.html").read_text(encoding="utf8")
    template = template.replace("/*PRICE_AVERAGE*/", (ROOT / "src" / "price_average.js").read_text(encoding="utf8"))
    template = template.replace("/*ASSET_VIEW*/", (ROOT / "src" / "asset_view.js").read_text(encoding="utf8"))
    template = template.replace("/*PORTFOLIO_LAB*/", (ROOT / "src" / "portfolio_lab.js").read_text(encoding="utf8"))
    for marker, filename in (("/*DASHBOARD_CSS*/", "dashboard.css"), ("/*DASHBOARD_JS*/", "dashboard.js"), ("/*COPILOT_JS*/", "copilot.js"),
                             ("/*REPORT_VIEW*/", "report_view.js")):
        template = template.replace(marker, (ROOT / "src" / filename).read_text(encoding="utf8"))
    data["reports"] = run_catalog(runs)
    attempts = sorted((outputs / "operations").glob("*/*.json"))
    data["operation"] = json.loads(attempts[-1].read_text(encoding="utf8")) if attempts else None
    data["model_review"] = review(outputs / "prediction", model_version())
    # Context may refresh while the underlying risk run keeps the same identifier.
    identity = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    data["snapshot"] = hashlib.sha256(identity).hexdigest()
    payload = json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")
    output.parent.mkdir(parents=True, exist_ok=True)
    atomic_bytes(output, template.replace("/*RUN_DATA*/", payload).encode("utf8"))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sem-abrir", action="store_true")
    parser.add_argument("--ao-vivo", action="store_true", help="Abre a página com consultas de PETR4 a cada minuto.")
    parser.add_argument("--porta", type=int, default=8765)
    args = parser.parse_args()
    try:
        path = build(ROOT / "outputs/phase2_1/runs", ROOT / "outputs/painel/index.html")
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"{exc}\n")
    print(path)
    if args.ao_vivo:
        from src.live_server import serve
        serve(path, ROOT / "data/raw/intraday", args.porta, not args.sem_abrir)
    elif not args.sem_abrir:
        webbrowser.open(path.as_uri())

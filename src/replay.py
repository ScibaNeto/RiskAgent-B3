"""Reconstrói o caso de referência de 27/11/2026 a partir das entradas versionadas."""
import hashlib
import json
import sys
from importlib import metadata
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from painel import build
from . import phase2_risk_engine_v2 as risk
from .b3_sessions import daily_log_returns
from .known_prices import snapshot_prices
from .market_data import write_json

ROOT = Path(__file__).resolve().parents[1]
RUN = "run_20261129T032625_989969Z"
CUTOFF = datetime.fromisoformat("2026-11-29T19:04:11+00:00")
PHASE1 = "outputs/phase1/runs/run_20261125T172544_509860Z/resultados_var.csv"
LEDGER = ("2026-11-26/forecast.json", "2026-11-26/realized-1.json", "2026-11-27/forecast.json")
OPERATION = "operations/2026-11-27/20261129T190356860237Z.json"


def verify_tables(reference, rebuilt):
    expected = sorted(p.name for p in reference.glob("*.csv"))
    actual = sorted(p.name for p in rebuilt.glob("*.csv"))
    if not expected or expected != actual:
        raise ValueError("Conjunto de tabelas diferente da execução arquivada.")
    counts = {}
    for filename in expected:
        old = pd.read_csv(reference / filename)
        new = pd.read_csv(rebuilt / filename)
        pd.testing.assert_frame_equal(old, new, check_exact=True, obj=filename)
        counts[filename] = len(new)
    return counts


def verify_panel(page):
    html = page.read_text(encoding="utf8")
    data, _ = json.JSONDecoder().raw_decode(html.split("const run=", 1)[1])
    groups = {key: data[key] for key in (
        "history", "horizons", "technical", "regime", "context", "prospective", "model_review")}
    groups["scanner"] = {k: value for k, value in data["scanner"].items() if k != "as_of"}
    groups["report"] = data["reports"][RUN]
    expected = json.loads((ROOT / "data/reference/painel_20261127_sha256.json").read_text(encoding="utf8"))
    for key, value in groups.items():
        digest = hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if digest != expected[key]:
            raise ValueError(f"O painel reconstruído diverge da referência em {key}.")
    return list(groups)


def replay():
    start = time.monotonic()
    reference = ROOT / "outputs/phase2_1/runs" / RUN
    manifest = json.loads((reference / "manifest.json").read_text(encoding="utf8"))
    entries = {entry["asset"]: entry for entry in manifest["assets"]}
    if set(entries) != set(risk.ASSETS) or manifest["run_id"] != RUN:
        raise ValueError("Manifesto incompatível com a demonstração.")
    if manifest["settings"] != risk.risk_settings():
        raise ValueError("Configuração de risco diferente do manifesto.")
    if sys.version.split()[0] != manifest["python_version"]:
        raise ValueError("Use Python " + manifest["python_version"] + " para este replay.")
    for library, version in manifest["libraries"].items():
        if metadata.version(library) != version:
            raise ValueError(f"O replay requer {library}=={version}.")
    prices = {asset: snapshot_prices(reference, entries[asset]) for asset in risk.ASSETS}
    returns = {asset: daily_log_returns(series) for asset, series in prices.items()}
    portfolio = risk.build_portfolio_log_returns(prices, risk.PORTFOLIO_WEIGHTS)
    returns[portfolio.name] = portfolio
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "outputs/replay" / stamp
    runs = output / "runs"
    rebuilt = runs / RUN
    rebuilt.mkdir(parents=True, exist_ok=False)
    shutil.copytree(reference / "inputs", rebuilt / "inputs")
    shutil.copy2(reference / "manifest.json", rebuilt / "manifest.json")
    original = risk.OUTPUT_DIR
    try:
        risk.OUTPUT_DIR = rebuilt
        risk.analyze(returns, prices, ROOT / PHASE1)
    finally:
        risk.OUTPUT_DIR = original
    counts = verify_tables(reference, rebuilt)
    for name in [OPERATION, *("prediction/" + f for f in LEDGER)]:
        (output / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / "outputs" / name, output / name)
    page = build(runs, output / "painel.html", cutoff=CUTOFF, outputs=output)
    sections = verify_panel(page)
    write_json(output / "verificacao.json", dict(run=RUN, cutoff=CUTOFF.isoformat(),
               tables=counts, panel_sections=sections, inputs={a: e["sha256"] for a, e in entries.items()},
               elapsed_seconds=round(time.monotonic() - start, 1)))
    print(f"Reprodução verificada: {len(counts)} tabelas. Painel: {page}", flush=True)
    return page


if __name__ == "__main__":
    replay()

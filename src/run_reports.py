"""Fichas compactas para comparar resultados que já foram arquivados."""
import json
import logging

from .known_prices import snapshot_prices
from .opportunity import finite, latest_risks

ASSETS = ("PETR4", "VALE3")


def asset_report(folder, entry, risk):
    date = entry.get("end_date")
    quality = entry.get("quality") or {}
    close = None
    notes = []
    if entry.get("validation", {}).get("status") != "passed" or not quality.get("snapshot"):
        notes.append("Esta execução não tem um snapshot de preço validado para a ação.")
    else:
        try:
            prices = snapshot_prices(folder, entry)
            if prices.empty or prices.index[-1].date().isoformat() != date:
                raise ValueError("Data final divergente")
            close = float(prices.iloc[-1])
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            notes.append("O snapshot do preço está ausente ou diverge do manifesto.")
    if quality.get("completeness") == "incompleto":
        notes.append("O histórico usado na execução tem pregões faltantes.")
    if quality.get("freshness") == "desatualizado":
        notes.append("O preço já estava desatualizado quando a execução foi gerada.")
    metrics = [
        dict(label="Fechamento ajustado", value=close, unit="R$", kind="Observado",
             source=entry.get("provider") or "Provedor não registrado"),
    ]
    valid_risk = (close is not None and risk.get("date") == date and finite(risk.get("var_pct"))
                  and risk["var_pct"] < 0 and finite(risk.get("return_pct")))
    if not valid_risk:
        notes.append("Comparação de risco indisponível para o fechamento indicado.")
    for label, field, kind in (("Retorno logarítmico do pregão", "return_pct", "Realizado"),
                               ("Limite diário de perda (VaR de 99%)", "var_pct", "Estimado")):
        metrics.append(dict(label=label, value=risk[field] if valid_risk else None,
                            unit="%", kind=kind, source="GJR-GARCH t · phase2_forecasts.csv"))
    return dict(date=date, metrics=metrics, notes=notes)


def run_catalog(runs):
    reports = {}
    for folder in sorted(runs.glob("run_*"), reverse=True):
        if not (folder / "phase2_report.md").is_file():
            continue
        try:
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
            entries = {entry["asset"]: entry for entry in manifest["assets"]}
            created = manifest["created_at_utc"]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            logging.warning("Manifesto indisponível em %s: %s", folder.name, exc)
            continue
        assets = {}
        risks_by_day = {}
        for symbol in ASSETS:
            entry = entries.get(symbol, {})
            day = entry.get("end_date")
            if day not in risks_by_day:
                try:
                    risks_by_day[day] = latest_risks(folder, day)
                except (OSError, ValueError, KeyError):
                    risks_by_day[day] = {}
            assets[symbol] = asset_report(folder, entry, risks_by_day[day].get(symbol, {}))
        reports[folder.name] = dict(run=folder.name, created=created, coverage=manifest.get("coverage_status"),
                                    assets=assets)
    return reports

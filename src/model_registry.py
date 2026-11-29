"""Avaliação prospectiva e aprovação explícita de uma versão do modelo PETR4."""
import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from filelock import FileLock

from .market_data import write_json
from .prediction import HORIZONS

MIN_OUTCOMES = 60
LEDGER = Path(__file__).resolve().parents[1] / "outputs/prediction"


def model_version():
    root = Path(__file__).parent
    digest = hashlib.sha256()
    for name in ("b3_sessions.py", "prediction.py", "prospective.py"):
        digest.update(name.encode() + b"\0" + (root / name).read_bytes())
    return digest.hexdigest()


def review(root, version):
    from .b3_sessions import _schedule
    import pandas as pd

    now = pd.Timestamp.now(tz="UTC")
    scores = {h: [] for h in HORIZONS}
    for path in sorted(root.glob("*/forecast.json")):
        raw = path.read_bytes()
        forecast = json.loads(raw)
        if forecast.get("model_sha256") != version or forecast.get("after_next_open") is not False:
            continue
        origin = pd.Timestamp(forecast["origin"])
        if path.parent.name != str(origin.date()):
            continue
        calendar = _schedule(origin.year, origin.year + 1)
        future = calendar.loc[calendar.index > origin]
        issued = pd.Timestamp(forecast["issued"])
        if origin not in calendar.index or not calendar.loc[origin, "close"] <= issued < future.iloc[0].open:
            continue
        entries = forecast["forecasts"]
        if sorted(row["horizon"] for row in entries) != sorted(HORIZONS):
            continue
        for row in entries:
            h = row["horizon"]
            outcome = path.parent / f"realized-{h}.json"
            target = future.iloc[h-1]
            if row["target"] != str(target.name.date()) or not outcome.is_file():
                continue
            actual = json.loads(outcome.read_text(encoding="utf8"))
            if (actual["forecast_sha256"] != hashlib.sha256(raw).hexdigest()
                    or not target.close <= pd.Timestamp(actual["known_at"]) <= now):
                continue
            y = actual["up"]
            if y not in (0, 1) or not all(math.isfinite(row[k]) and 0 <= row[k] <= 1 for k in ("model", "baseline")):
                continue
            scores[h].append(((row["model"] - y) ** 2, (row["baseline"] - y) ** 2))
    summary = {}
    for h, pairs in scores.items():
        n = len(pairs)
        model = sum(m for m, _ in pairs) / n if n else None
        baseline = sum(b for _, b in pairs) / n if n else None
        summary[str(h)] = dict(n=n, brier=model, baseline_brier=baseline,
                               passed=n >= MIN_OUTCOMES and model < baseline)
    return dict(version=version, horizons=summary, eligible=all(s["passed"] for s in summary.values()))


def approved(root, version):
    path = root / "approvals" / (version + ".json")
    if not path.is_file():
        return False
    try:
        record = json.loads(path.read_text(encoding="utf8"))
        return (record["version"] == version and record["eligible"] is True and bool(record["approved_at"])
                and all(record["horizons"][str(h)]["passed"] is True for h in HORIZONS))
    except (ValueError, KeyError, TypeError):
        return False


def approve(root, version):
    if version != model_version():
        raise ValueError("A versão informada difere do código instalado.")
    root.mkdir(parents=True, exist_ok=True)
    with FileLock(str(root / ".lock"), timeout=60):
        decision = review(root, version)
        if not decision["eligible"]:
            raise ValueError("Critérios prospectivos ainda não atendidos em todos os horizontes.")
        approval = root / "approvals" / (version + ".json")
        if not approval.exists():
            write_json(approval, dict(**decision, approved_at=datetime.now(timezone.utc).isoformat()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approve", metavar="SHA256")
    args = parser.parse_args()
    if args.approve:
        try:
            approve(LEDGER, args.approve)
        except ValueError as exc:
            parser.exit(1, str(exc) + "\n")
    else:
        print(json.dumps(review(LEDGER, model_version()), indent=2))

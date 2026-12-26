"""Paired differences in percentage points at t=8, from the released batch ledger."""
import json
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUT = RESULTS / "kbs_contrasts"
NBOOT = 5000
SEED = {"FER": 812655, "Digits": 704331}
STRATA = {"FER": [47,5], "Digits": [16]}
FIELDS = ["all", "report", "move", "distance", "fitted_minus_distance"]


def effects(rows):
    f, m, p, h = (sum(col) for col in zip(*rows))
    return [100*diff/f for diff in (f-p, f-m, m-p, f-h, h-p)]


def paired(rows, name):
    assert len(rows) == sum(STRATA[name])
    rng = Random(SEED[name])
    groups = []
    start = 0
    for num in STRATA[name]:
        groups.append(rows[start:start+num])
        start += num
    boot = []
    for _ in range(NBOOT):
        batch = []
        for group in groups:
            batch.extend(rng.choices(group, k=len(group)))
        boot.append(effects(batch))
    endpoints = []
    for col in zip(*boot):
        col = sorted(col)
        endpoints.append((col[NBOOT//40], col[-1-NBOOT//40]))
    return {k: [x,*ci] for k,x,ci in zip(FIELDS, effects(rows), endpoints)}


def main():
    data = json.loads((OUT / "batches.json").read_bytes())
    reference = json.loads((OUT / "summary.json").read_bytes())
    comparison = json.loads((RESULTS / "threshold_audit/summary.json").read_bytes())["data"]
    for name, rows in data.items():
        assert list(map(sum, zip(*rows))) == comparison[name]["8"]["shifts"][0]["totals"]
        result = paired(rows, name)
        assert result == reference[name], name
        print(name, {k: [round(x, 5) for x in v] for k, v in result.items()})


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["audit"]):
        raise SystemExit("Run python -B -m experiments.kbs_contrasts audit")
    main()

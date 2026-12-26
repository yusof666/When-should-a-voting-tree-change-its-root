"""Validate the file manifest and recover the paper's aggregate comparisons."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
N = 106
ARMS = ("full", "matched", "class")
MODES = ("prefix", "width")
FIELDS = ("n", "k", "pct", "b", "slack")


def table(name):
    with (ROOT / (name + ".csv")).open(encoding="utf8", newline="") as src:
        return list(csv.DictReader(src))


def result(name):
    return json.loads((ROOT / "results" / (name + ".json")).read_bytes())


def manifest():
    lines = (ROOT / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    seen = set()
    for line in lines:
        digest, name = line.split("  ", 1)
        p = (ROOT / name).resolve()
        assert p.is_relative_to(ROOT) and p not in seen, name
        assert sha256(p.read_bytes()).hexdigest() == digest, name
        seen.add(p)
    print(f"SHA-256 verified for {len(seen)} files.")


def ledger():
    digit_rows = result("digit_replies/costs")["results"]
    keys = [r["key"] for r in digit_rows["prefix"]["cases"]]
    assert keys == [r["key"] for r in digit_rows["width"]["cases"]]
    shapes = table("tree_shapes")
    assert len(shapes) == N == len(set(keys))
    for i, row in enumerate(shapes):
        assert int(row["shape_id"]) == i and row["canonical_key"] == keys[i]
        stack, edges, deg = [], [], Counter()
        v = 0
        for tok in keys[i]:
            if tok == "(":
                if stack:
                    edges.append(f"{stack[-1]}-{v}")
                    deg.update([stack[-1], v])
                stack.append(v)
                v += 1
            else:
                assert tok == ")"
                stack.pop()
        assert not stack and v == 10 and row["edges"].split() == edges
        assert max(deg.values()) == int(row["maximum_degree"])
        assert sum(d == 1 for d in deg.values()) == int(row["leaves"])

    trials = result("kbs_contrasts/batches")
    thresholds = result("threshold_audit/summary")["data"]
    digits = result("digit_replies/costs")["results"]
    profiles = result("reply_trial/confirmation_profiles")
    fer = {mode: next(v["detail"] for v in profiles[family] if v["budget"] == "plus")
           for mode, family in zip(MODES, ("conditional", "previous"))}
    detail = table("batch_tree_costs")
    costs = {(r["dataset"], int(r["batch_index"]), int(r["shape_id"])):
             [int(r[f"{m}_{a}_bytes"]) for m in MODES for a in ARMS] for r in detail}
    assert len(costs) == len(detail) == 7208
    batches = table("batch_costs")
    trees = table("tree_costs")
    assert len(batches) == 68 and len(trees) == 212
    batch = {(r["dataset"], int(r["batch_index"])): r for r in batches}
    tree = {(r["dataset"], int(r["shape_id"])): r for r in trees}
    for ds, n in (("FER", 52), ("Digits", 16)):
        arms = (*ARMS, "distance")
        assert len(trials[ds]) == n
        for b in range(1, n + 1):
            r = batch[ds, b]
            assert int(r["tree_shapes"]) == N and int(r["panels"]) == 32
            observed = [int(r[f"{a}_bytes"]) for a in arms]
            assert observed == trials[ds][b - 1]
            assert observed[:3] == [sum(costs[ds, b, t][i] for t in range(N)) for i in range(3)]
        shift = thresholds[ds]["8"]["shifts"][0]
        assert list(map(sum, zip(*trials[ds]))) == shift["totals"]
        for t in range(N):
            r = tree[ds, t]
            rec = shift["details"][t]
            assert rec["tree"] == t
            assert [int(r[f"{a}_root"]) for a in ("full", "class", "distance")] == rec["roots"]
            assert [int(r[f"{a}_bytes"]) for a in arms] == rec["cost"]
            s = list(map(sum, zip(*(costs[ds, b, t] for b in range(1, n + 1)))))
            assert s[:3] == rec["cost"][:3]
            if ds == "FER":
                assert s == [x for m in MODES for x in fer[m][t]["totals"][:3]]
            else:
                for b in range(1, n + 1):
                    assert costs[ds, b, t] == [digits[m]["cases"][t][a][b - 1]
                                               for m in MODES for a in ("full", "matched", "opt")]
        f, m, p, _ = shift["totals"]
        print(f"{ds}: {n} batches x {N} trees. Prefix bytes {f:,}, {m:,}, {p:,}. "
              f"Total saving {100*(f-p)/f:.4f}%.")

    effects = result("kbs_contrasts/summary")
    erows = table("paired_effects")
    trows = table("thresholds")
    assert len(erows) == len(trows) == 10
    for r in erows:
        assert [float(r[k]) for k in ("points", "lower_95", "upper_95")] == effects[r["dataset"]][r["contrast"]]
    for r in trows:
        item = thresholds[r["dataset"]][r["votes_required"]]
        total = item["shifts"][0]
        p, a = int(r["panels"]), int(r["accepted"])
        assert p == 32 * len(trials[r["dataset"]]) and a == item["confirmed"]
        for k, v in zip(("coverage_percent", "gain_percent", "distance_gain_percent"),
                        (a / p, total["gain"], total["heuristic"])):
            assert abs(float(r[k]) - 100 * v) < 1e-10


def grid():
    cases = result("scale_grid/costs")
    groups = defaultdict(list)
    for r in cases:
        groups[tuple(r[k] for k in FIELDS)].append(r)
    rows = table("fixed_width_grid")
    assert len(cases) == 9120 and len(groups) == len(rows) == 480
    for r in rows:
        key = tuple(int(r[k]) for k in FIELDS)
        group = groups.pop(key)
        assert Counter(v["shape"] for v in group) == dict(path=1, star=1, binary=1, recursive=16)
        weights = [1 if v["shape"] == "recursive" else 16 for v in group]
        f, m, o = (sum(v[a] * w for v, w in zip(group, weights)) / sum(weights)
                   for a in ("full", "matched", "opt"))
        for k, x in dict(full=f, matched=m, opt=o, gain=1-o/f, reroot=(m-o)/f,
                         ip=(f-o)/(f+56*(key[0]-1))).items():
            assert abs(float(r[k]) - x) < 1e-10, (key, k)
    print("Checked 7,208 batch-by-tree rows, 10 effects, 10 threshold rows and 480 fixed-width cells.")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O or PYTHONOPTIMIZE.")
    manifest()
    ledger()
    grid()

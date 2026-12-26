"""Audit and print the numeric entries of Tables 2 through 4 from aggregates."""
import json
from pathlib import Path
from statistics import median

from experiments.kbs_contrasts import paired

ROOT = Path(__file__).resolve().parents[1] / "results"


def read(name):
    return json.loads((ROOT / (name+".json")).read_bytes())


def main():
    fer = read("reply_trial/confirmation_summary")
    ensemble = read("ensemble_trial/summary")
    digits = read("digit_replies/costs")["results"]
    joint = read("block_replies/summary")
    ledger = read("kbs_contrasts/batches")
    forecast = read("threshold_audit/summary")["data"]
    assert fer["passed"] and fer["automatic"] == 870 and fer["batches"] == 52
    assert ensemble["test"]["confirmed"] == 476
    print("Table 2   full, matched, class, percent saved, lower and upper limits")
    for family, limit in [("previous","plus"),("conditional","center"),
                          ("conditional","plus"),("conditional","free")]:
        a = fer[family][limit]
        values = [x/(106*fer["n"]) for x in a["total"][:3]]
        assert values == a["per_item"][:3]
        assert a["gain"][0] == 1 - a["total"][2]/a["total"][0]
        print("FER+",family,limit,*[f"{x:.3f}" for x in values],
              *[f"{100*x:.2f}" for x in a["gain"]])
    for kind in ["width", "prefix"]:
        a = digits[kind]
        totals = [sum(a["totals"][k]) for k in ["full","matched","opt"]]
        if kind == "width":
            assert totals == ensemble["exchangeable"]["bytes"]
        assert [x/(512*106) for x in totals] == a["app"]
        assert a["gain"][0] == 1-totals[2]/totals[0]
        print("Digits",kind,"plus",*[f"{x:.3f}" for x in a["app"]],
              *[f"{100*x:.2f}" for x in a["gain"]])
    print("Table 3   percentage points, lower and upper limits")
    for name in ["FER","Digits"]:
        rows = ledger[name]
        outputs = paired(rows,name)
        assert outputs == read("kbs_contrasts/summary")[name]
        assert list(map(sum,zip(*rows))) == forecast[name]["8"]["shifts"][0]["totals"]
        gain = fer["conditional"]["plus"]["gain"] if name=="FER" else digits["prefix"]["gain"]
        assert all(abs(x-100*y)<1e-10 for x,y in zip(outputs["all"],gain))
        for effect in ["report","move","fitted_minus_distance"]:
            print(name, effect, *[f"{x:.2f}" for x in outputs[effect]])
    print("Table 4   uplink, downlink, total with headers")
    for name in ["FER","Digits"]:
        arms = joint[name.lower()]["arms"]
        for j, k in enumerate(["full","matched","opt"]):
            r = arms[k]
            assert r["up"]+r["down"]+r["headers"] == r["app"]
            assert r["prefix_app"] == sum(row[j] for row in ledger[name])
            print(name,k,r["up"],r["down"],r["app"])
    scale = read("scale_grid/summary")
    assert scale["cases"] == 9120 and len(scale["grid"]) == 480
    for b in (1,32):
        cells = [d for d in scale["grid"] if d["b"]==b and d["slack"]==1]
        assert len(cells)==120
        print("Scale",b,"median percent",round(100*median(d["gain"] for d in cells),2))
    print("Aggregate checks passed.")


if __name__ == "__main__":
    main()

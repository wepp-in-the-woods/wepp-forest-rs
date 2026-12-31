"""Assemble R15 from published campaign tables. No model runs or calibration."""

import csv
import json
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from statistics import mean

here = Path(__file__).resolve().parent
root = here.parent
cedar = root / "r12/results"
blackwood = root / "r13/assessment"


def rows(folder, name):
    with (folder / (name + ".csv")).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def rounding_bound(value):
    # R13 protect.py publishes each quantity with %.12g. Half a unit in
    # the last significant place bounds the error of a nonzero operand.
    return Decimal(5).scaleb(value.adjusted() - 12) if value else Decimal(0)


def verify_screens():
    screens = rows(blackwood, "screens")
    flagged = []
    for case in ("C", "F"):
        checks = [r for r in screens if r["case"] == case]
        assert (
            len(checks)
            == len({(r["group"], r["target"], r["metric"]) for r in checks})
            == 342
        )
        flags = Counter()
        floods = set()
        for r in checks:
            a, b, y, change = [
                Decimal(r[k] or "0")
                for k in ("reference", "candidate", "observed", "change")
            ]
            if r["observed"]:
                delta = abs(b - y) - abs(a - y)
            else:
                assert r["group"] == "process"
                delta = abs(b - a)
            # The same target appears twice in the difference of errors.
            bound = sum(map(rounding_bound, (a, b, y, y, change)))
            assert abs(delta - change) <= bound, r
            flag = delta > Decimal(r["limit"])
            assert flag == (r["flag"] == "True"), r
            if flag:
                flagged.append(r)
                flags[r["group"]] += 1
                if r["group"] == "flood":
                    floods.add(r["target"])
        assert flags == {"water": 1, "flood": 31, "half-hour": 4} and len(floods) == 21
    assert flagged[:36] == [dict(r, case="C") for r in flagged[36:]]
    with (here / "exceptions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(screens[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flagged)
    return screens


def cedar_table():
    autumn = {r["model"]: r for r in rows(cedar, "scores") if r["group"] == "autumn"}
    loads = {r["model"]: r for r in rows(cedar, "sediment")}
    years = rows(cedar, "annual")
    result = {}
    for key in ("A", "B", "M", "D0", "F", "E", "C", "Z"):
        a = autumn[key]
        annual = [r for r in years if r["model"] == key]
        assert [int(r["year"]) for r in annual] == list(range(1982, 2004))
        assert int(a["count"]) == 23
        result[key] = {
            "volume": float(a["delivery_mm"]),
            "peak": float(a["same_pct"]),
            "misses": int(a["misses"]),
            "sediment": float(loads[key]["total_t"]),
            "episodes": int(loads[key]["episodes"]),
            "recharge": mean(float(r["recharge"]) for r in annual),
        }
    for metric in ("volume", "peak", "misses", "recharge"):
        assert result["F"][metric] == result["E"][metric]
    return result, float(autumn["A"]["observed_mm"])


def verify_receipt():
    folder = root / "r13_refresh"
    inventory = json.loads((folder / "inventory.json").read_text())
    runtime = json.loads((folder / "runtime.json").read_text())
    assert (
        sha256((folder / "inventory.json").read_bytes()).hexdigest()
        == runtime["inventory"]
    )
    pins = inventory["inventory"]
    for name, sha in [
        ("forest", pins["forest"]["sha256"]),
        ("forest_hill", pins["forest"]["sha256"]),
        ("cligen", pins["generator_sha"]),
        ("forest.json", pins["watershed_metadata"]),
        ("forest_hill.json", pins["hill_metadata"]),
        ("cligen.json", pins["generator_metadata"]),
    ]:
        assert runtime["effective"]["/opt/r9/" + name] == sha
    return pins["forest"]["commit"], pins["generator_commit"]


def build():
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    print("Installed pair", *verify_receipt())
    checks = verify_screens()
    runs, observed = cedar_table()
    data = {"cedar": runs, "observed": observed, "checks": checks}
    page = (here / "viewer.html").read_text()
    theme = (root.parents[2] / "tools/pages/theme.css").read_text()
    payload = json.dumps(
        data, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    page = page.replace("@@THEME@@", theme).replace("@@DATA@@", payload)
    (here / "review.html").write_text(page)
    print(len(checks), "checks, 36 exceptions per case")


if __name__ == "__main__":
    build()

"""Select by input attributes only, then replay full histories."""

import csv
import hashlib
import json
import math
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def cohort(u):
    for basin in ["BL", "CE"]:
        hills = json.loads((u / f"{basin}.json").read_bytes())["hills"]
        for row in csv.DictReader((u / f"{basin}.terrain").open()):
            h = row["wepp_id"]
            plan = hills[h]
            planes = json.loads((u / basin / f"p{h}.soil.yaml").read_bytes())["ofes"]
            a = sum(d["area_m2"] for d in plan)

            def mean(fn, plan=plan, planes=planes, a=a):
                return (
                    sum(d["area_m2"] * fn(p) for d, p in zip(plan, planes, strict=True))
                    / a
                )

            depth = mean(
                lambda p: (
                    min(1800, p["mineral"]["layers"][-1]["bottom_mm"])
                    if p["mineral"]
                    else 0
                )
            )
            rock = mean(lambda p: p["rock_area_fraction"])
            uses = sorted({str(d["effective"]) for d in plan})
            yield {
                "site": basin,
                "hill": int(h),
                "use": "/".join(uses),
                "n": len(plan),
                "depth": depth,
                "rock": rock,
                "slope": float(row["slope_scalar"]),
                "z": float(row["elevation"]),
                "length": float(row["length"]),
                "aspect": float(row["aspect"]),
                "area": a,
            }


def paired(rows):
    # Joint matching within each land cover. Four closest disjoint pairs.
    def distance(x, y):
        return math.sqrt(
            ((x["slope"] - y["slope"]) / 0.1) ** 2
            + ((x["z"] - y["z"]) / 100) ** 2
            + math.log2(x["length"] / y["length"]) ** 2
            + 2
            - 2 * math.cos(math.radians(x["aspect"] - y["aspect"]))
        )

    for use in ["42", "52"]:
        pool = [
            r for r in rows if r["site"] == "BL" and r["use"] == use and r["rock"] > 0
        ]
        links = sorted(
            (distance(x, y), x["hill"], y["hill"], x, y)
            for x in pool
            if x["depth"] <= 400
            for y in pool
            if y["depth"] >= 800 and (x["n"] == 1) == (y["n"] == 1)
        )
        seen = set()
        for score, i, j, x, y in links:
            if i in seen or j in seen:
                continue
            seen.update([i, j])
            for name, r in [("shallow", x), ("deep", y)]:
                yield dict(
                    **r, group=name, pair=f"{use}-{len(seen) // 2}", distance=score
                )
            if len(seen) == 8:
                break
    for r in rows:
        # Second, deliberately enriched screen after observing sparse exports.
        if r["site"] == "BL" and r["hill"] in {456, 560, 476, 495, 522, 481}:
            yield dict(**r, group="enriched", pair="", distance="")
        if r["hill"] in ({330, 547} if r["site"] == "BL" else {149, 793}):
            yield dict(**r, group="transition", pair="", distance="")


def run(u, archive, exe, r, arm):
    b, h = r["site"], r["hill"]
    src = archive / ("Rule" if b == "BL" else "Map") / "hills"
    root = u / "trials" / f"{b}{h}" / arm
    root.mkdir(parents=True, exist_ok=False)
    control = f"p{h}.run.toml"
    text = (src / control).read_text()
    hashes = {}
    for k, name in tomllib.loads(text)["inputs"].items():
        if k == "snow":
            continue
        hashes[name] = hashlib.sha256((src / name).read_bytes()).hexdigest()
        if k != "soil":
            (root / name).symlink_to(src / name)
    (root / "inputs.json").write_text(json.dumps(hashes, sort_keys=True))
    file = f"p{h}.soil.yaml"
    soil = json.loads((u / b / file).read_bytes())
    for f in soil["ofes"]:
        s = 1 - f["rock_area_fraction"]
        assert s > 0
        if arm == "mineral":
            f["rock_area_fraction"] = 0
        if arm == "water":
            for key in ["interrill_erodibility_kg_s_m4", "rill_erodibility_s_m"]:
                f["specialization"][key] /= s
    (root / file).write_text(json.dumps(soil, separators=(",", ":")))
    (root / control).write_text(text.replace(f"p{h}.sol", file))
    with (root / "log").open("w") as log:
        p = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                root / "time",
                exe,
                "hillslopes",
                root / "output",
                root / control,
                "--threads",
                "1",
            ],
            stdout=log,
            stderr=log,
            check=False,
        )
    print(b, h, arm, p.returncode, (root / "time").read_text().strip(), flush=True)
    return p.returncode


if __name__ == "__main__":
    u, archive, exe = (Path(p).resolve() for p in sys.argv[1:4])
    rows = list(cohort(u))
    trials = list(paired(rows))
    for name, table in [("all", rows), ("sites", trials)]:
        with (u / f"{name}.csv").open("w") as f:
            w = csv.DictWriter(f, table[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(table)
    tasks = [
        (r, arm)
        for r in sorted(trials, key=lambda r: -r["length"])
        for arm in ["candidate", "water", "mineral"]
    ]
    if sys.argv[5:] == ["enriched"]:
        tasks = [t for t in tasks if t[0]["group"] == "enriched"]
    with ThreadPoolExecutor(int(sys.argv[4])) as pool:
        assert not sum(pool.map(lambda t: run(u, archive, exe, *t), tasks))

"""Package three completed hillslope replays as one offline viewer."""

import csv
import hashlib
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
WP = HERE.parents[1]
sys.path.insert(0, str(WP.parents[1] / "tools"))
from stage_hillslope import digest as manifest_digest

NAMES = {
    2637: "Uncapped Spectacular · p2637",
    1143: "Foursquare · p395",
    485: "Clogging Starch · p64",
    45: "Kamloops · p45",
    925: "Foursquare · p177",
    1641: "Retention · p1",
    459: "Clogging Starch · p38",
    1617: "Tile · p11",
    1660: "Water quality · p11",
    1: "Alfalfa · p2",
}
ROLES = ["fortran", "production", "candidate"]


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def one(folder, pattern):
    (f,) = folder.glob(pattern)
    return f


def native(folder, first):
    out = folder / "output"
    wat = one(out, "*.wat.dat").read_text().splitlines()
    assert "HOURLY SEEPAGE" in wat[0]
    water = {}
    for line in wat[28:]:
        r = line.split()
        assert len(r) == 25
        o, j, y = map(int, r[:3])
        key = (date(y, 1, 1) + timedelta(j - 1), o)
        assert key not in water
        water[key] = float(r[5])
    element = {}
    for line in one(out, "*.element.dat").read_text().splitlines()[2:]:
        r = line.split()
        assert len(r) == 26
        o, d, m, y = map(int, r[:4])
        key = (date(first + y - 1, m, d), o)
        assert key not in element
        element[key] = tuple(float(r[k]) for k in (5, 7, 23))
    # WSHpas 260430 writes EVENT on two lines. The five concentrations
    # and all other fields used below precede the continuation.
    pass_file = one(folder / "runs", "*.run").read_text().splitlines()[5].strip()
    hp = (out / Path(pass_file).name).read_text().splitlines()
    assert hp[3].split()[0] == "5"
    outlet = {}
    for line in hp[5:]:
        r = line.replace("NO EVENT", "NOEVENT").split()
        if r[0] not in ("EVENT", "SUBEVENT", "NOEVENT"):
            float(r[0])
            continue
        day = date(int(r[1]), 1, 1) + timedelta(int(r[2]) - 1)
        assert day not in outlet
        row = [0.0] * 5
        if r[0] == "EVENT":
            assert len(r) == 23
            v = float(r[7])
            row = [
                v,
                float(r[12]),
                v * sum(map(float, r[15:20])),
                float(r[13]),
                abs(float(r[14])),
            ]
        outlet[day] = row
    return water, element, outlet


def rust(folder):
    def read(name, cols):
        path = folder / f"out/interchange/H.{name}.parquet"
        return pq.read_table(
            path, columns=["year", "julian", *cols.split()]
        ).to_pylist()

    def key(r):
        return date(r["year"], 1, 1) + timedelta(r["julian"] - 1)

    water = {}
    element = {}
    outlet = {}
    for r in read("wat", "ofe_id Q"):
        k = key(r), r["ofe_id"]
        assert k not in water
        water[k] = r["Q"]
    for r in read("element", "ofe_id Runoff PeakRO SedLeave"):
        k = key(r), r["ofe_id"]
        assert k not in element
        element[k] = r["Runoff"], r["PeakRO"], r["SedLeave"]
    for r in read(
        "pass", "runvol peakro tdet tdep sedcon_1 sedcon_2 sedcon_3 sedcon_4 sedcon_5"
    ):
        v = r["runvol"]
        assert key(r) not in outlet
        outlet[key(r)] = [
            v,
            r["peakro"],
            v * sum(r[f"sedcon_{i}"] for i in range(1, 6)),
            r["tdet"],
            abs(r["tdep"]),
        ]
    return water, element, outlet


def pack(idx, manifest, root, records):
    row = manifest[idx]
    first, years, n = map(int, (row["first_year"], row["years"], row["ofes"]))
    start = date(first, 1, 1)
    days = (date(first + years, 1, 1) - start).days
    dates = [start + timedelta(k) for k in range(days)]
    keys = {(d, o) for d in dates for o in range(1, n + 1)}
    runs = root / "fortran" / str(idx) / "runs"
    slp = [
        x.split()
        for x in one(runs, "*.slp").read_text().splitlines()
        if x.strip() and not x.startswith("#")
    ]
    assert int(slp[1][0]) == n
    lengths = [float(slp[3 + 2 * i][1]) for i in range(n)]
    models = []
    for role in ROLES:
        f = root / role / str(idx)
        if role != "fortran":
            for source in runs.iterdir():
                if source.is_file() and source.suffix in (
                    ".sol",
                    ".cli",
                    ".man",
                    ".slp",
                    ".txt",
                    ".inp",
                ):
                    assert (
                        source.read_bytes() == (f / "runs" / source.name).read_bytes()
                    )
        wat, el, hill = native(f, first) if role == "fortran" else rust(f)
        assert wat.keys() == keys and hill.keys() == set(dates) and el.keys() <= keys, (
            role,
            idx,
            len(wat),
            len(hill),
        )
        assert all((d, o) in el for d, _ in el for o in range(1, n + 1))
        planes = []
        for o in range(1, n + 1):
            series = []
            for i, d in enumerate(dates):
                k = (d, o)
                q = wat[k]
                assert k in el or q == 0, (role, idx, k, q)
                eq, p, s = el.get(k, (0.0, 0.0, 0.0))
                if role == "fortran":
                    # Three decimals in ELEMENT and seven significant digits in WAT.
                    assert abs(eq - q) <= 0.0005 + abs(q) * 1e-6, (idx, k, q, eq)
                else:
                    assert eq == q, (idx, k, q, eq)
                assert min(q, p, s) >= 0
                if q or p or s:
                    series.append([i, q, p, s])
            planes.append(series)
        passes = [[i, *hill[d]] for i, d in enumerate(dates) if any(hill[d])]
        assert all(min(r) >= 0 for r in hill.values())
        models.append({"ofe": planes, "hill": passes})
        rec = {
            "id": idx,
            "model": role,
            "days": days,
            "ofes": n,
            "water_rows": len(wat),
            "element_rows": len(el),
            "pass_rows": len(hill),
            "runoff_m3": math.fsum(r[0] for r in hill.values()),
            "peak_m3_s": max(r[1] for r in hill.values()),
            "export_kg": math.fsum(r[2] for r in hill.values()),
            "det_kg": math.fsum(r[3] for r in hill.values()),
            "dep_kg": math.fsum(r[4] for r in hill.values()),
        }
        print(idx, role, rec["export_kg"], flush=True)
        records.append(rec)
    return {
        "id": idx,
        "title": NAMES[idx],
        "start": first,
        "years": years,
        "days": days,
        "lengths": lengths,
        "width": float(slp[2][1]),
        "path": row["run"],
        "hash": row["sha256"],
        "models": models,
    }


def main(root):
    with (WP / "20261221_hydrology_architecture/cases.csv").open() as f:
        manifest = {int(r["id"]): r for r in csv.DictReader(f)}
    manifest[2637] = {
        "first_year": 1987,
        "years": 34,
        "ofes": 19,
        "run": "uncapped-spectacular/with_wepp_ui/runs/p2637.run",
        "sha256": manifest_digest(
            f for f in (root / "fortran/2637/runs").iterdir() if f.suffix != ".toml"
        ),
    }
    manifest[45] = {
        "first_year": 2060,
        "years": 1,
        "ofes": 1,
        "run": "edde-ca-20261014/wepp/runs/p45.run",
        "sha256": digest(WP / "20261222_kamloops/inputs.sha256"),
    }
    with (WP / "20261222_s5_coupled/products.csv").open() as f:
        products = list(csv.DictReader(f))
    assert len(products) == 92
    for r in products:
        expected = r["sha256"]
        if (r["id"], r["path"]) == ("1143", "out/H1.hbp"):
            # Two class masses changed in 2021/013 bin 17. See README.
            expected = (
                "3c51f8542f26466e2411249d0202ed20eb5ba384cc6163c324eaedca75b2f56c"
            )
        assert digest(root / "candidate" / r["id"] / r["path"]) == expected, r
    hashes = [
        digest(root / f) for f in ("native", "production/model", "candidate/model")
    ]
    assert (
        hashes[0] == "3b2fdd2b7a9e264b84f1e7b161dfb0730d49d3cb652218139efeb3ba17d7a160"
    )
    release = json.loads(
        (WP.parents[1] / "release/records/wepp_forest_rs_261222.json").read_text()
    )
    assert hashes[1] == release["targets"]["x86_64-unknown-linux-gnu"]["binary_sha256"]
    records = []
    data = {
        "hashes": hashes,
        "cases": [pack(i, manifest, root, records) for i in NAMES],
    }
    with (HERE / "histories.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    html = (HERE / "viewer.html").read_text()
    assert html.count("__HISTORIES__") == 1
    (HERE.parent / "hillslopes.html").write_text(
        html.replace(
            "__HISTORIES__",
            json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
                "<", "\\u003c"
            ),
        )
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(Path(sys.argv[1]))

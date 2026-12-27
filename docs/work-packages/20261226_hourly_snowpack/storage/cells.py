"""Reproduce the V7778 boundary cases and audit retained 33/1500 kPa water."""

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEPTHS = (
    150,
    199,
    200,
    201,
    209,
    210,
    399,
    400,
    401,
    910,
    970,
    1520,
    1599,
    1600,
    1601,
    1799,
    1800,
    1801,
    2000,
)
PAIR = ("wthirdbar_r", "wfifteenbar_r")


def records(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def listed(z):
    # WEPPpy 1039bf5e5 and 084acd290, final valid V7778 SSURGO horizon.
    return 200 * math.ceil(max(z, 210) / 200)


def deck(layers):
    header = (
        f"7778\nAny comments:\n1 1\n'Probe' 'L' {len(layers)} .16 .75 400000 .002 3\n"
    )
    return (
        header
        + "".join(f"{z} 1.2 {k} 1 .25 .1 40 20 3 10 20\n" for z, k in layers)
        + "1 10000 .01\n"
    )


def synthetic(folder):
    for z in set(DEPTHS) | set(map(listed, DEPTHS)):
        (folder / f"depth-{z}.sol").write_text(deck([(z, 30)]))
    # The mail supplies the first three conductivities only. Keep a common
    # 30 mm/h below them to make carryover through a crossing horizon visible.
    layers = [(30, 15), (50, 15), (120, 15), (300, 30), (450, 30)]
    (folder / "crossing.sol").write_text(deck(layers))
    (folder / "split.sol").write_text(deck(layers[:3] + [(200, 15)] + layers[3:]))
    # A JSON document is also YAML. Hold all non-treatment properties fixed.
    ofe = {
        "name": "Probe",
        "texture": "L",
        "soil_albedo": 0.16,
        "initial_saturation_fraction": 0.75,
        "interrill_erodibility_kg_s_m4": 400000,
        "rill_erodibility_s_m": 0.002,
        "critical_shear_pa": 3.0,
        "layers": [
            {
                "bottom_mm": z,
                "fine_earth_bulk_density_g_cm3": 1.2,
                "vertical_ksat_mm_h": 30.0,
                "lateral_to_vertical_ratio": 1.0,
                "prepared_fc_m3_m3": 0.25,
                "prepared_wp_m3_m3": 0.1,
                "sand_pct": 40.0,
                "clay_pct": 20.0,
                "organic_matter_pct": 3.0,
                "cec_meq_per_100g": 10.0,
                "rock_dry_mass_pct": 20.0,
            }
            for z, k in layers
        ],
        "bottom_boundary": {
            "enabled": 1,
            "thickness_mm": 10000.0,
            "conductivity_mm_h": 0.01,
        },
        "specialization": {"lookup": "probe", "surface_ksat_mm_h": 15.0},
    }
    data = {
        "schema": "wepp-forest-soil-v1",
        "frost_and_conductivity_adjustment": True,
        "ofes": [ofe],
    }
    (folder / "resolved.yaml").write_text(json.dumps(data, indent=2))


def stage(src, archive):
    survey = defaultdict(list)
    for row in records(HERE / "source.csv"):
        survey[row["mukey"]].append(row)
    for mode in ("D", "S"):
        folder = src / f"inputs-{mode}"
        folder.mkdir()
        synthetic(folder)
        for b, n in [("cedar", 864), ("blackwood", 601)]:
            home = archive / b / f"{mode}-both"
            for hill in range(1, n + 1, 20):
                path = f"runs/p{hill}.sol"
                text = (home / path).read_text()
                if b == "blackwood":
                    before, data = text.split("Any comments:\n")
                    header, rest = data.split("\n", 1)
                    count, flag = header.split()
                    assert flag == "0"
                    text = before + f"Any comments:\n{count} 1\n" + rest
                    check = archive / "conductivity/blackwood" / f"{mode}-active"
                    assert text == (check / path).read_text()
                name = f"{b}-{hill}"
                (folder / f"{name}.sol").write_text(text)
                # Diagnostic only. Undo the volume factor independently in each
                # horizon. Keep full precision to isolate mixing from rounding.
                keys = [
                    Path(s).name.split("-")[0]
                    for s in text.splitlines()
                    if "/soils/" in s and s.endswith(".sol")
                ]
                lines = text.splitlines()
                start = lines.index("Any comments:") + 1
                assert len(keys) == int(lines[start].split()[0])
                j = start + 1
                for key in keys:
                    count = int(lines[j].split("'")[4].split()[0])
                    for i in range(j + 1, j + count + 1):
                        a = lines[i].split()
                        h = next(
                            h for h in survey[key] if float(h["bottom"]) >= float(a[0])
                        )
                        assert list(map(float, [a[1], a[4], a[5], a[10]])) == [
                            float(h[k]) for k in ("bd", "fc", "wp", "rock_pct")
                        ]
                        if h[PAIR[0]]:
                            rock = min(float(a[10]), 85) / 100
                            bd = min(2, max(0.8, float(a[1])))
                            cpm = (1 - rock) / (1 - rock + rock * bd / 2.65)
                            a[4:6] = [str(float(h[k]) / 100 / cpm) for k in PAIR]
                            lines[i] = " ".join(a)
                    j += count + 2
                (folder / f"undo-{name}.sol").write_text("\n".join(lines) + "\n")


def compare(src):
    out = src.parent
    assert (src / "cells-D.csv").read_bytes() == (src / "cells-S.csv").read_bytes()
    cells = defaultdict(list)
    for r in records(src / "cells-D.csv"):
        cells[r["case"], r["ofe"]].append(r)

    def depth(z):
        return round(sum(float(r["dz"]) for r in cells[f"depth-{z}", "1"]))

    depths = []
    for z in DEPTHS:
        bounded = listed(z)
        assert depth(bounded) == min(1800, bounded + 200)
        assert depth(z) == min(1800, (max(z, 200) // 200 + 1) * 200)
        depths.append(
            {
                "retained_mm": z,
                "listed_mm": bounded,
                "raw_to_forest_mm": depth(z),
                "listed_to_forest_mm": depth(bounded),
                "extra_mm": depth(bounded) - z,
            }
        )
    save(out / "depth-cases.csv", depths)
    for case, target in [("crossing", 20), ("split", 30), ("resolved", 30)]:
        layers = cells[case, "1"]
        assert [round(float(r["dz"])) for r in layers] == [100, 100, 200, 200]
        assert [round(float(r["ks"]), 4) for r in layers] == [15, 15, target, 30]
        print(case, [float(r["ks"]) for r in layers])
    for a, b in zip(cells["resolved", "1"], cells["split", "1"], strict=True):
        assert all(a[k] == b[k] for k in a if k != "case")

    source = defaultdict(list)
    for r in records(HERE / "source.csv"):
        source[r["mukey"]].append(r)
    comparisons = []
    errors = defaultdict(list)
    by_basin = defaultdict(list)
    for p in records(HERE / "profiles.csv"):
        if p["arm"] != "active":
            continue
        basin, hill, i, key = (p[k] for k in ("basin", "hill", "ofe", "mukey"))
        name = f"{basin}-{hill}"
        deck, undo = cells[name, i], cells["undo-" + name, i]
        n = int(p["depth"]) // 200
        assert len(deck) == len(undo) == n + 1
        intervals = source[key]
        assert float(intervals[-1]["bottom"]) == float(p["listed"])
        whole = all(h[PAIR[0]] and h[PAIR[1]] for h in intervals)
        totals = defaultdict(float)
        for j in range(n):
            # The two upper 100 mm copies share the 0–200 mm mixture.
            a, b = deck[j + 1], undo[j + 1]
            assert all(a[f] == b[f] for f in ("dz", "ks", "por", "cpm"))
            if j == 0:
                for layers in (deck, undo):
                    assert all(layers[0][k] == layers[1][k] for k in ("fc", "wp", "dz"))
            for prop in ("fc", "wp"):
                totals[prop] += 200 * float(a[prop])
            if not whole:
                continue
            start = 200 * j
            weights = []
            top = 0
            for h in intervals:
                bottom = int(h["bottom"]) if h is not intervals[-1] else n * 200
                overlap = min(bottom, start + 200) - max(top, start)
                if overlap > 0:
                    weights.append((overlap, h))
                top = bottom
            assert sum(mm for mm, h in weights) == 200
            for prop, raw in zip(("fc", "wp"), PAIR):
                reference = sum(mm * float(h[raw]) / 100 for mm, h in weights)
                totals["ref_" + prop] += reference
                totals["undo_" + prop] += 200 * float(b[prop])
                error = abs(200 * float(b[prop]) - reference)
                totals["abs_" + prop] += error
                errors[basin, prop, len(weights) > 1].append(
                    (error, hill, i, j + 1, key)
                )
            totals["mixed"] += len(weights) > 1
            totals["inverted"] += float(b["fc"]) <= float(b["wp"]) or float(
                b["fc"]
            ) >= float(b["por"])
        for prop in ("fc", "wp"):
            assert abs(totals[prop] - float(p[prop])) < 0.001
            if whole:
                assert abs(totals["ref_" + prop] - float(p["source_" + prop])) < 0.001
        by_basin[basin].append((float(p["area_m2"]), whole, totals))
        if whole:
            comparisons.append(
                dict(
                    basin=basin,
                    hill=hill,
                    ofe=i,
                    mukey=key,
                    cells=n,
                    **{k: round(v, 6) for k, v in totals.items()},
                )
            )
    assert sum(map(len, by_basin.values())) == 178
    assert len(comparisons) == 173
    for key, values in sorted(errors.items()):
        print(key, len(values), max(values))
    save(out / "retention-cases.csv", comparisons)
    for basin, rows in by_basin.items():
        area = sum(a for a, ok, t in rows if ok)
        print(basin, sum(ok for a, ok, t in rows), area / sum(a for a, ok, t in rows))
        for k in rows[0][2]:
            values = [(a, t[k]) for a, ok, t in rows if ok]
            print(k, sum(a * x for a, x in values) / area, max(x for a, x in values))


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        stage(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1] == "compare":
        compare(Path(sys.argv[2]))
    else:
        raise SystemExit("expected stage or compare")

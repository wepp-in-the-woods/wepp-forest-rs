"""Audit the controls and compare whole sections with the continuum reference."""

import csv
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

from front import sample, section

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "20261221_boundary_experiment"
sys.path.insert(0, str(BASE))
from check import ANCHOR, anchors, budget, write

KEY = "fixture n hz"
LAW = "plane_width_m spacing_m kr width_m cover height_m height_max_m live upper lower"
ROOT = "slope below_m3_s above_m3_s below_Pa above_Pa"
RETURN = "area_m2 initial_m top_initial_m top_limit_m entry_m lateral_in_m3 deep_m middle_m top_middle_m lateral_m overflow_m tile_m closing_m top_closing_m"
TOTAL = (
    KEY
    + " accepted_m3 outlet_m3 storage_m3 above_m2_s accepted_kg deposit_kg exported_kg storage_kg"
)
ZONE = (
    KEY
    + " section slope peak_Pa above_m2_s potential_kg blocked_kg outlet_m3 storage_m3"
)
DIVISORS = {"clear": 8, "loaded": 8, "quarter": 4, "long": 1}
GRIDS = (20, 40, 80, 160, 320, 640)
CLASSES = range(1, 6)
ZONE += " " + " ".join(f"new{i}" for i in CLASSES)
ZONE += " " + " ".join(
    f"{field}{j}_{i}"
    for field in ["input", "out", "deposit", "mobile"]
    for j in (1, 2)
    for i in CLASSES
)


def capture(folder):
    data = defaultdict(list)
    for idx in (1641, 1617):
        with (folder / str(idx) / "observer/log").open() as f:
            for line in f:
                tag, _, rest = line.partition(" ")
                if tag not in ("LAW", "ROOT", "RETURN", "TOTAL", "ZONE", "ANCHOR"):
                    continue
                if tag == "RETURN" and idx != 1617:
                    continue
                row = {}
                fields = ANCHOR if tag == "ANCHOR" else globals()[tag]
                for k, value in zip(fields.split(), rest.split(), strict=True):
                    if k == "fixture":
                        row[k] = value
                    elif k in ("n", "day", "hz", "section"):
                        row[k] = int(value)
                    else:
                        row[k] = float(value)
                        assert math.isfinite(row[k]) and row[k] >= 0
                data[tag].append(row)
    anchors(data["ANCHOR"])
    with (BASE / "anchor.csv").open() as f:
        assert [
            {k: float(v) for k, v in r.items()} for r in csv.DictReader(f)
        ] == sorted(data["ANCHOR"], key=lambda r: r["day"])
    return data


def check_return(row, contact):
    # Recover the exact promoted model area from Rust's f32 display.
    (area,) = struct.unpack("f", struct.pack("f", row["area_m2"]))
    row["area_m2"] = area
    row["volume_m3"] = row["overflow_m"] * area
    assert row["volume_m3"] == contact["volume_m3"]
    assert row["top_closing_m"] == row["top_limit_m"]
    row["input_error"] = budget(
        row["initial_m"] + row["entry_m"] + row["lateral_in_m3"] / area,
        row["middle_m"] + row["deep_m"],
    )
    row["output_error"] = budget(
        row["middle_m"],
        row["closing_m"] + row["lateral_m"] + row["tile_m"] + row["overflow_m"],
    )
    # Same hour-close volume, causal transfers with different predicted decisions.
    with (BASE / "trial.csv").open() as f:
        rows = [
            r
            for r in csv.DictReader(f)
            if r["fixture"] == "return"
            and r["n"] == "256"
            and r["hz"] == "64"
            and r["mode"] in ("eighth", "sixteenth")
        ]
    assert len(rows) == 2
    for r in rows:
        assert float(r["volume_m3"]) == row["volume_m3"]
        assert float(r["background_m3"]) == contact["background_m3"]
        budget(float(r["accepted_m3"]), row["volume_m3"] + contact["background_m3"])
        row[r["mode"] + "_Pa"] = float(r["peak_Pa"])
    assert row["eighth_Pa"] < contact["critical_Pa"] < row["sixteenth_Pa"]


def reference(a, law, roots):
    ref = {}
    for root in roots.values():
        assert math.nextafter(root["below_m3_s"], math.inf) == root["above_m3_s"]
        assert root["below_Pa"] <= a["critical_Pa"] < root["above_Pa"]
    for label, div in DIVISORS.items():
        duration = a["slot_s"] / div
        for i in range(1, 21):
            left = a["length_m"] * (i - 1) / 20
            right = a["length_m"] * i / 20
            slope = law["upper" if i == 1 else "lower"]
            values = [
                section(a, law, roots[slope], left, right, duration, m)
                for m in (32, 64, 128)
            ]
            row = {
                "fixture": label,
                "section": i,
                "left_m": left,
                "right_m": right,
                "duration_s": duration,
                "slope": slope,
                **values[-1],
            }
            for m, prev, next_value in zip((64, 128), values, values[1:], strict=False):
                row[f"potential_change_{m}_kg"] = (
                    next_value["reference_potential_kg"]
                    - prev["reference_potential_kg"]
                )
            budget(row["quadrature_m2_s"], row["reference_m2_s"])
            ref[label, i] = row
    return ref


def summarize(t, zones, ref, source):
    label = t["fixture"]
    zones.sort(key=lambda z: z["section"])
    assert [z["section"] for z in zones] == list(range(1, 21))
    prior = t["accepted_m3"]
    assert t["accepted_m3"] == source["volume_m3"]
    budget(t["accepted_kg"], 0 if label == "clear" else source["incoming_kg"])
    previous = None
    for i, z in enumerate(zones, 1):
        r = ref[label, i]
        assert z["slope"] == r["slope"]
        z["water_error"] = budget(prior, z["outlet_m3"] + z["storage_m3"])
        prior = z["outlet_m3"]
        z["class_error"] = 0.0
        for j in (1, 2):
            for k in CLASSES:
                suffix = f"{j}_{k}"
                opening = previous["out" + suffix] if previous else z["input" + suffix]
                generation = z[f"new{k}"] if j == 2 else 0.0
                rhs = sum(z[field + suffix] for field in ("deposit", "mobile", "out"))
                z["class_error"] = max(
                    z["class_error"], budget(opening + generation, rhs)
                )
        previous = z
        z["detached_kg"] = math.fsum(z[f"new{k}"] for k in CLASSES)
        z["limited_kg"] = z["potential_kg"] - z["detached_kg"]
        z["deposit_kg"] = math.fsum(
            z[f"deposit{j}_{k}"] for j in (1, 2) for k in CLASSES
        )
        z["mobile_kg"] = math.fsum(z[f"mobile{j}_{k}"] for j in (1, 2) for k in CLASSES)
        z["exported_kg"] = math.fsum(z[f"out{j}_{k}"] for j in (1, 2) for k in CLASSES)
        z["reference_m2_s"] = r["reference_m2_s"]
        z["reference_potential_kg"] = r["reference_potential_kg"]
        z["hydraulic_gap_kg"] = r["reference_potential_kg"] - z["potential_kg"]
        assert (z["peak_Pa"] > source["critical_Pa"]) == (z["above_m2_s"] > 0)
    budget(prior, t["outlet_m3"])
    budget(zones[-1]["exported_kg"], t["exported_kg"])
    budget(
        sum(zones[0][f"input{j}_{k}"] for j in (1, 2) for k in CLASSES),
        t["accepted_kg"],
    )
    for field in ("above_m2_s", "deposit_kg", "mobile_kg", "storage_m3"):
        budget(
            math.fsum(z[field] for z in zones),
            t["storage_kg" if field == "mobile_kg" else field],
        )
    for field in (
        "detached_kg",
        "blocked_kg",
        "potential_kg",
        "limited_kg",
        "reference_m2_s",
        "reference_potential_kg",
        "hydraulic_gap_kg",
    ):
        t[field] = math.fsum(z[field] for z in zones)
    for field in ("class_error", "water_error", "peak_Pa"):
        t[field] = max(z[field] for z in zones)
    t["iterative_m2_s"] = sum(ref[label, i]["iterative_m2_s"] for i in range(1, 21))
    t["above_sections"] = sum(z["above_m2_s"] > 0 for z in zones)
    t["exact_sections"] = sum(z["reference_m2_s"] > 0 for z in zones)
    t["wrong_sections"] = sum(
        (z["reference_m2_s"] > 0) != (z["above_m2_s"] > 0) for z in zones
    )
    t["local_export_kg"] = sum(zones[-1][f"out2_{k}"] for k in CLASSES)
    budget(
        t["accepted_kg"] + t["detached_kg"],
        t["deposit_kg"] + t["exported_kg"] + t["storage_kg"],
    )


def changes(totals, groups):
    for k, t in sorted(totals.items()):
        label, n, hz = k
        for axis, prev in [
            ("space", (label, n // 2, hz)),
            ("time", (label, n, hz // 2)),
        ]:
            if prev not in totals:
                continue
            row = {"axis": axis, "fixture": label, "n": n, "hz": hz}
            for field in (
                "above_m2_s",
                "potential_kg",
                "limited_kg",
                "detached_kg",
                "deposit_kg",
                "exported_kg",
                "storage_kg",
            ):
                row["delta_" + field] = t[field] - totals[prev][field]
            for field in ("above_m2_s", "detached_kg"):
                row["switches_" + field] = sum(
                    (new[field] > 0) != (old[field] > 0)
                    for old, new in zip(groups[prev], groups[k], strict=True)
                )
            yield row


def reduce(folder, dest):
    data = capture(folder)
    a, b = data["ANCHOR"]
    (law,) = data["LAW"]
    (ret,) = data["RETURN"]
    check_return(ret, b)
    ref = reference(a, law, {r["slope"]: r for r in data["ROOT"]})
    groups = defaultdict(list)

    def key(t):
        return tuple(t[k] for k in KEY.split())

    for z in data["ZONE"]:
        groups[key(z)].append(z)
    totals = {key(t): t for t in data["TOTAL"]}
    assert len(totals) == len(data["TOTAL"])
    assert (
        set(groups)
        == set(totals)
        == {(label, n, hz) for label in DIVISORS for n in GRIDS for hz in (32, 64)}
    )
    samples = {}
    for k, t in totals.items():
        summarize(t, groups[k], ref, a)
        label, n, hz = k
        for z in groups[k]:
            i = z["section"]
            duration = ref[label, i]["duration_s"]
            point = (duration, n, hz, i)
            if point not in samples:
                samples[point] = sample(a, law, z["slope"], duration, n, hz, i)
            z["sample_m2_s"], z["sample_potential_kg"] = samples[point]
        for field in ("sample_m2_s", "sample_potential_kg"):
            t[field] = math.fsum(z[field] for z in groups[k])
        t["sample_wrong_sections"] = sum(
            (z["sample_m2_s"] > 0) != (z["reference_m2_s"] > 0) for z in groups[k]
        )
    with (BASE / "trial.csv").open() as f:
        for old in csv.DictReader(f):
            if old["fixture"] != "tail" or old["mode"] == "pulse":
                continue
            label = "loaded" if old["mode"] == "eighth" else "long"
            k = label, int(old["n"]), int(old["hz"])
            t = totals[k]
            last = groups[k][-1]
            assert last["exported_kg"] == float(old["exported_kg"])
            budget(t["accepted_kg"], float(old["accepted_kg"]))
            for field in (
                "above_m2_s",
                "accepted_m3",
                "peak_Pa",
            ):
                assert t[field] == float(old[field]), (field, t[field], old[field])
            budget(t["detached_kg"], float(old["rill_kg"]))
    for n in GRIDS:
        for hz in (32, 64):
            for k in ("above_m2_s", "potential_kg", "peak_Pa", "outlet_m3"):
                assert totals["loaded", n, hz][k] == totals["clear", n, hz][k]
    # Preserve each historical class by origin, even when mass totals agree.
    with (BASE / "class.csv").open() as f:
        for old in csv.DictReader(f):
            if old["fixture"] != "tail" or old["mode"] == "pulse":
                continue
            label = "loaded" if old["mode"] == "eighth" else "long"
            zones = groups[label, int(old["n"]), int(old["hz"])]
            for c in CLASSES:
                suffix = f"{old['ofe']}_{c}"
                assert float(old[f"exported{c}_kg"]) == zones[-1]["out" + suffix]
                for field, name in (("deposit", "deposited"), ("mobile", "closing")):
                    budget(
                        float(old[f"{name}{c}_kg"]),
                        math.fsum(z[field + suffix] for z in zones),
                    )
    dest.mkdir()
    write(dest, "changes", list(changes(totals, groups)))
    for tag in ("LAW", "ROOT", "RETURN", "TOTAL", "ZONE"):
        write(dest, tag.lower(), sorted(data[tag], key=lambda r: tuple(r.values())))
    write(dest, "reference", list(ref.values()))
    # A local file can load a sibling script without a web server.
    fields = [
        "reference_m2_s",
        "sample_m2_s",
        "above_m2_s",
        "reference_potential_kg",
        "sample_potential_kg",
        "potential_kg",
        "detached_kg",
    ]
    with (dest / "chart.js").open("w") as out:
        out.write("// Generated from zone.csv by reduce.py\nconst profiles = {};\n")
        for k, zones in sorted(groups.items()):
            name = "-".join(map(str, k))
            values = [[float(f"{z[f]:.9g}") for f in fields] for z in zones]
            out.write(f'profiles["{name}"] = {json.dumps(values)};\n')
    print(len(totals), len(data["ZONE"]), ret)
    for k in ("class_error", "water_error"):
        print(k, max(t[k] for t in totals.values()))


if __name__ == "__main__":
    reduce(*map(Path, sys.argv[1:]))

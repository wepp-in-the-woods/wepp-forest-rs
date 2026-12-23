"""Audit the captured steps, receiver minute, source ledgers and dry controls."""

import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPATIAL = HERE.parent / "20261221_spatial_convergence"
ANCHOR = """day start_s dt_s n area_m2 length_m alpha ks_m_s depression_m front_m retained_m mobile_m room_m width_m top_m slope critical_Pa rain_m_s volume_m3 slot_s incoming_kg background_m3 h_m q_m3_s shear_Pa rill_kg inter_kg"""
KEY = "fixture mode n hz"
TRIAL = (
    KEY
    + """ steps initial_m3 volume_m3 background_m3 accepted_m3 donor_m3 due_m3 rain_m3 soil_m3 toe_m3 closing_m3 critical_Pa dx_m h_m q_m3_s first_Pa first_time_s peak_Pa above_s wet_m2_s above_m2_s max_above_m2 inter_kg rill_kg donor_max_error residence_s"""
)
DAY = "fixture accepted_m3 due_m3 future_m3 accepted_kg transit_kg incoming_kg"
ITEMS = [
    "initial",
    "incoming",
    "accepted",
    "generated",
    "deposited",
    "exported",
    "closing",
    "pending",
]
CLASS = (
    KEY + " ofe day " + " ".join(f"{item}{k}_kg" for item in ITEMS for k in range(1, 6))
)
LABELS = ["dry_clear", "dry_load", "dry_return", "direct", "return"]
BOX = {
    "pulse": 0,
    "sixteenth": 1 / 16,
    "eighth": 1 / 8,
    "quarter": 1 / 4,
    "half": 1 / 2,
    "rect": 1,
    "double": 2,
}
DONORS = {
    prefix + str(n): prefix + str(n // 2)
    for prefix in ("d", "fast")
    for n in (3, 6, 12, 24)
}
MODES = ["base", *BOX, *DONORS]


def read(folder):
    data = defaultdict(list)
    for i in (1641, 1617):
        with (folder / str(i) / "observer/log").open() as log:
            for line in log:
                name, _, rest = line.partition(" ")
                if name not in ("ANCHOR", "TRIAL", "CLASS", "DAY"):
                    continue
                fields = globals()[name].split()
                row = {}
                for field, value in zip(fields, rest.split(), strict=True):
                    if field in ("fixture", "mode"):
                        row[field] = value
                    elif field in ("day", "n", "hz", "ofe", "steps"):
                        row[field] = int(value)
                    else:
                        row[field] = float(value)
                        assert math.isfinite(row[field]) and row[field] >= 0, (
                            field,
                            value,
                        )
                data[name].append(row)
    return data


def write(dest, name, rows):
    with (dest / (name + ".csv")).open("w") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def budget(x, y):
    error = 0.0 if x == y else abs(x - y) / max(x, y)
    assert error <= 1e-7, (x, y, error)
    return error


def anchors(rows):
    assert sorted(r["day"] for r in rows) == [714, 1328]
    for r in rows:
        d = r["day"] == 1328

        def match(name, d=d):
            with (SPATIAL / (name + ".csv")).open() as f:
                (hit,) = [
                    q
                    for q in csv.DictReader(f)
                    if (q["id"], q["mode"], q["date"], q["ofe"])
                    == (
                        ("1641", "profile", "0004/233", "2")
                        if d
                        else ("1617", "fixed", "2001/348", "3")
                    )
                ]
                return hit

        e, c, s = map(match, ("events", "contact", "pulse"))
        assert r["n"] == int(e["cells"])
        assert r["start_s"] == float(s["start_s"])
        assert r["volume_m3"] == float(s["direct_m3" if d else "toe_m3"])
        assert r["background_m3"] == float(s["toe_m3" if d else "direct_m3"])
        for field in ("critical_Pa", "shear_Pa"):
            assert r[field] == float(e[field])
        for field, old in [("dt_s", "dt_s"), ("h_m", "depth_m"), ("q_m3_s", "Q_m3_s")]:
            assert r[field] == float(c[old]), (r[field], c[old])


def key(r):
    return tuple(r[k] for k in KEY.split())


def audit(data):
    controls = {r["day"]: r for r in data["ANCHOR"]}
    classes = defaultdict(list)
    for row in data["CLASS"]:
        classes[key(row)].append(row)
    rows = {key(r): r for r in data["TRIAL"]}
    expected = {
        (label, mode, n * m, hz)
        for label in LABELS
        for mode in MODES
        for n in [32 if label == "return" else 20]
        for m in (1, 2, 4, 8)
        for hz in (32, 64)
    }
    expected.update((label, "midnight", 20, 64) for label in ("dry_load", "dry_return"))
    tail = ("pulse", "rect", "eighth")
    expected.update(
        ("tail", mode, n, hz)
        for mode in tail
        for n in (20, 40, 80, 160)
        for hz in (32, 64)
    )
    assert set(rows) == expected and len(rows) == len(data["TRIAL"])
    assert set(classes) <= expected
    for k, r in rows.items():
        label, mode, n, hz = k
        c = controls[714 if label == "return" else 1328]
        ref = rows[label, "pulse" if label == "tail" else "base", c["n"], hz]
        b = controls[714 if "return" in label else 1328]
        assert r["steps"] == ref["steps"] and r["rain_m3"] == ref["rain_m3"]
        budget(r["initial_m3"], ref["initial_m3"])
        assert r["volume_m3"] == (0.0 if mode == "base" else b["volume_m3"])
        assert r["background_m3"] == c["background_m3"]
        supplied = r["volume_m3"] + r["background_m3"]
        r["link_error"] = budget(
            supplied, r["accepted_m3"] + r["donor_m3"] + r["due_m3"]
        )
        r["water_error"] = budget(
            r["initial_m3"] + r["accepted_m3"] + r["rain_m3"],
            r["toe_m3"] + r["soil_m3"] + r["closing_m3"],
        )
        if mode == "pulse" and (label.startswith("dry") or label == "tail"):
            h = supplied * n / c["area_m2"]
            q = c["alpha"] * c["area_m2"] / c["length_m"] * h**1.5
            assert math.isclose(h, r["h_m"], rel_tol=4 * sys.float_info.epsilon)
            assert math.isclose(q, r["q_m3_s"], rel_tol=16 * sys.float_info.epsilon)
        seen = set()
        error = 0.0
        for row in classes[k]:
            src = row["ofe"], row["day"]
            assert src not in seen
            seen.add(src)
            for i in range(1, 6):
                (
                    initial,
                    incoming,
                    accepted,
                    generated,
                    deposited,
                    exported,
                    closing,
                    pending,
                ) = [row[f"{item}{i}_kg"] for item in ITEMS]
                if incoming:
                    assert src[0] == 1 and src[1] in (
                        [713, 714] if label == "return" else [1328]
                    )
                if generated:
                    assert src[0] == (3 if label == "return" else 2)
                    assert src[1] == c["day"] + int(mode == "midnight")
                error = max(
                    error,
                    budget(incoming, accepted + pending),
                    budget(
                        initial + accepted + generated, deposited + exported + closing
                    ),
                )
        r["class_error"] = error
        for item in ITEMS:
            r[item + "_kg"] = math.fsum(
                row[f"{item}{i}_kg"] for row in classes[k] for i in range(1, 6)
            )
        budget(r["generated_kg"], r["rill_kg"] + r["inter_kg"])
        if label != "return":
            budget(
                r["incoming_kg"],
                c["incoming_kg"]
                if label in ("dry_load", "direct", "tail") and mode != "base"
                else 0.0,
            )
        if mode not in DONORS:
            assert r["donor_m3"] == r["due_m3"] == r["pending_kg"] == 0.0
        else:
            assert r["donor_m3"] > 0 and r["due_m3"] > 0
        if label in ("direct", "return"):
            for item in ("initial", "incoming"):
                comparison = (label, mode, c["n"], hz)
                for i in range(1, 6):
                    col = f"{item}{i}_kg"
                    base = {
                        (x["ofe"], x["day"]): x[col]
                        for x in classes[comparison]
                        if x[col]
                    }
                    here = {(x["ofe"], x["day"]): x[col] for x in classes[k] if x[col]}
                    assert base.keys() == here.keys()
                    for origin, value in base.items():
                        budget(value, here[origin])
        assert (r["above_m2_s"] > 0) == (r["peak_Pa"] > r["critical_Pa"])
        assert (r["above_s"] > 0) == (r["first_Pa"] > r["critical_Pa"])
        assert r["rill_kg"] == 0 or r["above_m2_s"] > 0
        if label == "tail":
            short = rows["dry_load", mode, n, hz]
            assert (
                r["toe_m3"] >= short["toe_m3"]
                and r["exported_kg"] >= short["exported_kg"]
            )
        if label == "return":
            assert r["incoming_kg"] == ref["incoming_kg"] > 0
    assert sorted(r["fixture"] for r in data["DAY"]) == ["dry_load", "dry_return"]
    for day in data["DAY"]:
        label = day["fixture"]
        a = rows[label, "midnight", 20, 64]
        b = rows[label, "eighth", 20, 64]
        for field in a.keys() - {"mode", "class_error"}:
            budget(a[field], b[field])
        assert day["due_m3"] > 0 and day["future_m3"] == a["volume_m3"] / 2
        budget(day["accepted_m3"] + day["due_m3"], day["future_m3"])
        budget(day["accepted_kg"] + day["transit_kg"], day["incoming_kg"])
        budget(day["incoming_kg"], a["incoming_kg"])
        budget(
            day["accepted_kg"], a["incoming_kg"] * day["accepted_m3"] / a["volume_m3"]
        )
    return rows


def recession(rows, anchor):
    # For a rectangular supply ending at T, the rarefaction reaches
    # the shock at 3T. After the shock passes the toe, the fan alone
    # determines remaining water. Include the impulse limit T = 0.
    c = next(r for r in anchor if r["day"] == 1328)
    for (label, mode, n, hz), r in sorted(rows.items()):
        if label != "tail":
            continue
        duration = c["slot_s"] * BOX[mode]
        coeff = 4 * c["area_m2"] * c["length_m"] ** 2 / (27 * c["alpha"] ** 2)
        fan_time = math.sqrt(coeff / r["volume_m3"])
        assert fan_time >= 2 * duration and duration + fan_time < 600
        exact = coeff / (600 - duration) ** 2
        yield {
            "mode": mode,
            "n": n,
            "hz": hz,
            "duration_s": duration,
            "front_s": duration + fan_time,
            "exact_storage_m3": exact,
            "closing_m3": r["closing_m3"],
            "error_m3": r["closing_m3"] - exact,
            "toe_m3": r["toe_m3"],
            "detached_kg": r["generated_kg"],
            "deposited_kg": r["deposited_kg"],
            "exported_kg": r["exported_kg"],
            "mobile_kg": r["closing_kg"],
        }


def differences(rows):
    for (label, mode, n, hz), b in sorted(rows.items()):
        if mode == "midnight":
            continue
        for axis, prev in [
            ("receiver", (label, mode, n // 2, hz)),
            ("clock", (label, mode, n, hz // 2)),
            (
                "donor",
                (label, DONORS.get(mode), n, hz),
            ),
        ]:
            if prev not in rows:
                continue
            a = rows[prev]
            if axis == "donor":
                assert b["donor_max_error"] < a["donor_max_error"]
            row = {"axis": axis, "fixture": label, "mode": mode, "n": n, "hz": hz}
            for field in (
                "first_Pa",
                "peak_Pa",
                "above_s",
                "above_m2_s",
                "rill_kg",
                "inter_kg",
                "deposited_kg",
                "exported_kg",
                "closing_kg",
                "toe_m3",
            ):
                row["delta_" + field] = b[field] - a[field]
            for field in ("above_s", "above_m2_s", "rill_kg", "generated_kg", "toe_m3"):
                row["switch_" + field] = int((b[field] > 0) != (a[field] > 0))
            yield row


def main(folder, dest):
    data = read(folder)
    anchors(data["ANCHOR"])
    rows = audit(data)
    diff = list(differences(rows))
    dest.mkdir()
    for tag in ("ANCHOR", "DAY", "TRIAL", "CLASS"):
        write(dest, tag.lower(), sorted(data[tag], key=lambda r: tuple(r.values())))
    write(dest, "changes", diff)
    write(dest, "recession", list(recession(rows, data["ANCHOR"])))
    print(len(rows), "cases,", len(data["CLASS"]), "source rows,", len(diff), "pairs")
    for k in ("link_error", "water_error", "class_error"):
        print(k, max(r[k] for r in rows.values()))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

"""Check paired routes and reselect shear on the frozen calibration windows."""

import csv
import math
import statistics
import sys
from datetime import date, timedelta
from pathlib import Path

base, trials, fixed, native, output = map(Path, sys.argv[1:])
output.mkdir(exist_ok=True)
here = Path(__file__).resolve().parent


def save(name, rows):
    with (output / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read(root, site):
    with (root / "routed/water_events.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    outlet, end = {"10336660": (892, 1992), "14139800": (1161, 1986)}[site]
    assert len(rows) == (date(end + 1, 1, 1) - date(1980, 1, 1)).days
    data = {}
    for i, (year, day, element, *values) in enumerate(rows):
        d = date(1980, 1, 1) + timedelta(days=i)
        assert (int(year), int(day), int(element)) == (
            d.year,
            d.timetuple().tm_yday,
            outlet,
        )
        data[d] = tuple(map(float, values))
        assert all(map(math.isfinite, data[d]))
    return data


def score(site, name, data, period):
    ratios, model, measured = [], [], []
    for row in windows:
        if (row["site"], row["period"]) != (site, period):
            continue
        start, end = map(date.fromisoformat, (row["start"], row["end"]))
        mass = sum(
            data[start + timedelta(days=i)][3] for i in range((end - start).days + 1)
        )
        obs = float(row["observed_kg"])
        ratios.append(mass / obs)
        model.append(mass)
        measured.append(obs)
        if period == "test":
            events.append(
                dict(
                    **row,
                    trial=name,
                    predicted_kg=mass,
                    ratio=mass / obs,
                    hit=0.5 <= mass / obs <= 1.5,
                )
            )
    loss = statistics.median(abs(math.log(r)) if r else math.inf for r in ratios)
    return {
        "site": site,
        "trial": name,
        "period": period,
        "events": len(ratios),
        "hits": sum(0.5 <= r <= 1.5 for r in ratios),
        "low": sum(r < 0.5 for r in ratios),
        "high": sum(r > 1.5 for r in ratios),
        "median_abs_log_ratio": loss,
        "measured_kg": sum(measured),
        "modeled_kg": sum(model),
        "bias_pct": 100 * (sum(model) / sum(measured) - 1),
    }


def differences(a, b):
    day = max(a, key=lambda d: abs(b[d] - a[d]))
    return {
        "before_kg": math.fsum(a.values()),
        "after_kg": math.fsum(b.values()),
        "changed_days": sum(a[d] != b[d] for d in a),
        "max_date": day if a[day] != b[day] else "",
        "before_day_kg": a[day] if a[day] != b[day] else "",
        "after_day_kg": b[day] if a[day] != b[day] else "",
        "delta_kg": b[day] - a[day],
    }


with (here / "windows.csv").open() as f:
    windows = list(csv.DictReader(f))
forest = {}
for line in native.read_text().splitlines()[9:]:
    day, month, year, _, volume, peak, kg, *_, element = line.split()
    assert element == "892"
    forest[date(1979 + int(year), int(month), int(day))] = float(kg)

events, changes, invalid, scores, parity = [], [], [], [], []
# Streamflow choices stay fixed because the water series must be identical.
for site, original, fitted, shear in [
    ("10336660", 19, "k75", [10, 15, 25, 35, 50]),
    ("14139800", 160, "rock25", [70, 100, 130, 145, 170]),
]:
    routes = {}
    names = ["current", fitted, "rock50"]
    names += ["k85", "rock25"] if original == 19 else ["k110", "k120"]
    names += [f"{prefix}{s}" for prefix in ["control", "tau"] for s in shear]
    for name in names:
        path = Path(f"{site}_current") if name == "current" else Path(site, name)
        src = (base if name == "current" else trials) / path
        dst = fixed / path
        old, new = read(src, site), read(dst, site)
        for file in ["chan.out", "chanwb.out"]:
            assert (src / "routed" / file).read_bytes() == (
                dst / "routed" / file
            ).read_bytes()
        for d in old:
            assert old[d][:2] == new[d][:2] and min(new[d]) >= 0, (site, name, d)
            if min(old[d][2:]) < 0:
                invalid.append(
                    {
                        "site": site,
                        "trial": name,
                        "date": d,
                        "inlet_before_kg": old[d][2],
                        "inlet_after_kg": new[d][2],
                        "outlet_before_kg": old[d][3],
                        "outlet_after_kg": new[d][3],
                    }
                )
        a, b = ({d: r[3] for d, r in data.items()} for data in [old, new])
        changes.append(dict(site=site, trial=name, days=len(a), **differences(a, b)))
        if name == "control10":
            assert a.keys() == forest.keys()
            for model, series in [("parent", a), ("fixed", b)]:
                parity.append(
                    dict(
                        model=model,
                        **differences(forest, series),
                        mae_kg=statistics.mean(
                            abs(series[d] - forest[d]) for d in series
                        ),
                    )
                )
            save(
                "trace.csv",
                [
                    {
                        "date": d,
                        "parent_kg": a[d],
                        "fixed_kg": b[d],
                        "forest_kg": forest[d],
                    }
                    for d in a
                    if a[d] != b[d]
                ],
            )
        routes[name] = new
    selected = {"current"}
    for prefix, flow in [("control", "current"), ("tau", fitted)]:
        rank = {}
        for s in [original, *shear]:
            name = flow if s == original else f"{prefix}{s}"
            row = score(site, name, routes[name], "fit")
            scores.append(row)
            rank[name] = (-row["hits"], row["median_abs_log_ratio"], abs(s - original))
        winner = min(rank, key=rank.get)
        selected.add(winner)
        print(site, prefix, winner)
    if site == "10336660":
        selected.add("tau35")  # Previously selected after excluding 10 Pa.
    for name in sorted(selected):
        scores.append(score(site, name, routes[name], "test"))
        print(scores[-1])

assert len(invalid) == 9 and len(changes) == 30
save("events.csv", events)
save("changes.csv", changes)
save("invalid.csv", invalid)
save("scores.csv", scores)
save("parity.csv", parity)

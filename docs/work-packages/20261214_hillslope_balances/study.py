"""Replay the fixed panel and compare physical dates and whole-hill exports."""

import argparse
import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261213_archive_parity"))
from compare import ROOT, events, keys
from replay import execute

PANEL = [110, 1514, 748, 509, 1414, 1495, 1500, 1600]
PAIRS = [
    ("old", "forest"),
    ("old", "rs"),
    ("forest", "rs"),
    ("freeze_parent", "freeze"),
    ("peak_parent", "peak"),
]
MODELS = list(dict.fromkeys(name for pair in PAIRS for name in pair))


def run(work, i, row, name):
    folder = work / str(i) / name
    binary = work / name / "src/wepp_hill"
    if name in ("old", "oldhill"):
        binary = (
            work / "release" / ("wepp_260430" if name == "old" else "wepp_260430_hill")
        )
    if name == "rs":
        binary = HERE.parents[2] / "target/release/wepp-forest-rs"

    # Ask all native models for ASCII PASS, even for Pullman's .hbp output name.
    def ascii_pass(deck):
        if ".hbp" in deck.read_text():
            deck.write_text(deck.read_text().replace(".hbp", ".pass.dat"))

    status = execute(
        folder, row, binary, "", name != "rs", ascii_pass if name != "rs" else None
    )
    if status != "ok":
        raise ValueError((folder, status))
    if name == "rs":
        control = Path(row["run"]).name
        subprocess.run(
            [binary, "hillslopes", folder / "out", control[1:-4], control],
            cwd=folder / "runs",
            check=True,
            env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")},
        )


def one(folder, field):
    (path,) = (folder / "output").glob(f"*.{field}.dat")
    return path


def geometry(folder):
    (slope,) = (folder / "runs").glob("*.slp")
    lines = iter(
        line.split("#")[0].strip().split()
        for line in slope.read_text().splitlines()
        if line.split("#")[0].strip()
    )
    next(lines)
    n = int(next(lines)[0])
    width = float(next(lines)[1])
    lengths = []
    for _ in range(n):
        lengths.append(float(next(lines)[1]))
        next(lines)
    return width, np.array(lengths)


def native(folder, index, first, hourly):
    wat = one(folder, "wat")
    with wat.open() as f:
        if ("HOURLY" in next(f)) != hourly:
            raise ValueError(wat)
        rows = [v for v in map(str.split, f) if v and v[0].isdigit()]
    a = np.asarray(rows, dtype=float)
    if a.shape != (len(index), 25) or not np.array_equal(a[:, [0, 2, 1]], index):
        raise ValueError(wat)
    if a[:, 17:19].any():
        raise ValueError("Unexpected tile or irrigation")
    event = events(one(folder, "element"), first)
    peak, sed = np.array([event.pop(key, (0.0, 0.0)) for key in index]).T
    if event:
        raise ValueError(next(iter(event)))
    return np.column_stack(
        (
            a[:, 3],
            a[:, 5],
            a[:, 6],
            a[:, 7] + a[:, 8],
            a[:, 9],
            a[:, 12],
            a[:, 20],
            a[:, 15],
            peak,
            sed,
        )
    )


def rust(folder, index, first):
    with (folder / "daily.csv").open() as f:
        reader = csv.reader(f)
        header = next(reader)
        a = np.asarray(list(reader), dtype=float)
    a[:, 1] += first - 1
    if not np.array_equal(a[:, :3], index):
        raise ValueError(folder)
    return a[
        :,
        [
            header.index(k)
            for k in (
                "precipitation_mm",
                "runoff_mm",
                "transpiration_mm",
                "evaporation_mm",
                "deep_percolation_mm",
                "lateral_flow_mm",
                "soil_water_total_mm",
                "snow_water_mm",
                "peak_mm_h",
                "sed_leave_kg_m",
            )
        ],
    ]


def pass_events(folder):
    if folder.name == "rs":
        table = pq.read_table(
            folder / "out/interchange/H.pass.parquet",
            columns=["year", "julian", "event", "tdet", "tdep", "runvol"],
        )
        for r in table.to_pylist():
            if r["event"] == "EVENT":
                yield (r["year"], r["julian"]), (r["tdet"], abs(r["tdep"]), r["runvol"])
    else:
        with one(folder, "pass").open() as f:
            for line in f:
                if line.startswith("EVENT "):
                    v = line.split()
                    yield (
                        (int(v[1]), int(v[2])),
                        (float(v[13]), abs(float(v[14])), float(v[7])),
                    )


def history(folder, row, index, width, lengths):
    first, years = int(row["first_year"]), int(row["years"])
    is_rs = folder.name == "rs"
    a = (
        rust(folder, index, first)
        if is_rs
        else native(folder, index, first, row["balance"] == "hourly")
    )
    a = a.reshape(-1, len(lengths), a.shape[1])
    weights = lengths / lengths.sum()
    p, q, ep, es, dp, lat, soil, snow, peak, sed = a.transpose(2, 0, 1)
    # Terminal Q is already normalized to the whole slope. Lateral flow is local.
    h = {
        "P_mm": p @ weights,
        "Q_mm": q[:, -1],
        "ET_mm": (ep + es) @ weights,
        "deep_mm": dp @ weights,
        "lateral_mm": lat[:, -1] * weights[-1],
        "soil_mm": soil @ weights,
        "snow_mm": snow @ weights,
        "peak_mm_h": peak[:, -1],
        "SedLeave_kg_m": sed[:, -1],
    }
    net = h["P_mm"] - h["Q_mm"] - h["ET_mm"] - h["deep_mm"] - h["lateral_mm"]
    h["residual_mm"] = net[1:] - np.diff(h["soil_mm"] + h["snow_mm"])
    dates = [(y, d) for o, y, d in index if o == len(lengths)]
    slots = {key: j for j, key in enumerate(dates)}
    det, dep, delivered, vol = np.zeros((4, len(dates)))
    for key, (x, y, volume) in pass_events(folder):
        j = slots.pop(key)
        vol[j] = volume
        det[j], dep[j], delivered[j] = x, y, sed[j, -1] * width
    h.update(
        pass_runvol_m3=vol, pass_det_kg=det, pass_dep_kg=dep, pass_export_kg=delivered
    )
    if not all(np.isfinite(v).all() for v in h.values()):
        raise ValueError(folder)
    if is_rs:
        mass = h["SedLeave_kg_m"].sum() * width
    else:
        loss = (
            one(folder, "loss")
            .read_text()
            .split("AVERAGE ANNUAL SEDIMENT LEAVING PROFILE")[-1]
        )
        mass = (
            float(re.search(r"([0-9.]+)\s+kg \(based on profile width", loss)[1])
            * years
        )
    summary = {
        k: v.sum() for k, v in h.items() if k not in ("soil_mm", "snow_mm", "peak_mm_h")
    }
    summary.update(
        soil_change_mm=h["soil_mm"][-1] - h["soil_mm"][0],
        snow_change_mm=h["snow_mm"][-1] - h["snow_mm"][0],
        max_abs_residual_mm=max(abs(h["residual_mm"])),
        mean_abs_residual_mm=np.mean(abs(h["residual_mm"])),
        export_kg=mass,
        yield_t_ha_yr=10 * mass / (width * lengths.sum() * years),
        Q_mm_yr=h["Q_mm"].sum() / years,
        pass_events=len(dates) - len(slots),
        pass_gap_kg=(det - dep - delivered).sum(),
        max_abs_pass_gap_kg=max(abs(det - dep - delivered)),
    )
    return summary, h


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument(
        "--read-only", action="store_true", help="reuse runs in scratch"
    )
    args = parser.parse_args()
    work = args.work.resolve()
    with (ROOT / "inventory.csv").open() as f:
        rows = dict(enumerate(csv.DictReader(f), 1))
    if not args.read_only:
        with ThreadPoolExecutor(6) as pool:
            jobs = [
                pool.submit(run, work, i, rows[i], m)
                for i in PANEL
                for m in MODELS + ["oldhill"]
            ]
            for job in jobs:
                job.result()
    totals, changes, unmatched = [], [], []
    for i in PANEL:
        row = rows[i]
        base = work / str(i)
        for field in ("wat", "element", "loss", "pass"):
            if (
                one(base / "old", field).read_bytes()
                != one(base / "oldhill", field).read_bytes()
            ):
                raise ValueError((i, field))
        width, lengths = geometry(base / "rs")
        index = list(keys(*(int(row[k]) for k in ("first_year", "years", "ofes"))))
        dates = [(o, y, d) for o, y, d in index if o == len(lengths)]
        series = {}
        for m in MODELS:
            t, series[m] = history(base / m, row, index, width, lengths)
            totals.append(
                dict(
                    id=i,
                    model=m,
                    days=len(dates),
                    years=row["years"],
                    length_m=sum(lengths),
                    width_m=width,
                    **t,
                )
            )
        f, r = series["forest"], series["rs"]
        for j in np.flatnonzero((f["pass_runvol_m3"] > 0) != (r["pass_runvol_m3"] > 0)):
            ofe, year, day = dates[j]
            record = {"id": i, "ofe": ofe, "year": year, "julian": day}
            for name in ("forest", "rs"):
                for field in (
                    "Q_mm",
                    "SedLeave_kg_m",
                    "pass_runvol_m3",
                    "pass_det_kg",
                    "pass_dep_kg",
                ):
                    record[f"{name}_{field}"] = series[name][field][j]
            unmatched.append(record)
        for left, right in PAIRS:
            for field, a in series[left].items():
                b = series[right][field]
                diff = b - a
                j = abs(diff).argmax()
                ofe, year, day = dates[j + len(dates) - len(a)]
                changes.append(
                    {
                        "id": i,
                        "reference": left,
                        "candidate": right,
                        "field": field,
                        "outlet_ofe": ofe,
                        "year": year,
                        "julian": day,
                        "ref_day": a[j],
                        "candidate_day": b[j],
                        "max_abs": abs(diff[j]),
                        "signed_delta": diff[j],
                        "sum_abs": sum(abs(diff)),
                    }
                )
    for filename, records in [
        ("balances", totals),
        ("differences", changes),
        ("unmatched_pass", unmatched),
    ]:
        if not records:
            continue
        with (work / f"{filename}.csv").open("w") as f:
            writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            for r in records:
                writer.writerow(
                    {
                        k: format(v, ".12g") if isinstance(v, float) else v
                        for k, v in r.items()
                    }
                )


if __name__ == "__main__":
    main()

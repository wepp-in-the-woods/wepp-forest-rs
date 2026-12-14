"""Compare study residuals, independently measured carry and unrounded fluxes."""

import csv
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent / "20261214_hillslope_balances"
sys.path.insert(0, str(STUDY))
from study import PANEL, ROOT, geometry, history, keys, one

ROAD = 1600
PATCH = ("parent", "fix")


def read_trace(path, index):
    # List-directed REAL text round-trips through binary32. Accumulate in double.
    a = np.loadtxt(path, dtype=np.float32, ndmin=2).astype(float)
    if not np.isfinite(a).all() or not np.array_equal(a[:, :3], index):
        raise ValueError(path)
    return a[:, 3:].T


def native(folder, clean, index):
    for field in ("wat", "element", "loss"):
        if one(folder, field).read_bytes() != one(clean, field).read_bytes():
            raise ValueError((folder, field, "trace changed output"))
    return native_depths(read_trace(folder / "runs/fort.888", index))


def native_depths(data):
    (
        p,
        ep,
        es,
        er,
        dp,
        lat,
        water,
        ice,
        snow,
        density,
        plant,
        residue,
        q,
        effective,
        length,
        runon,
        subrin,
        tile,
        irr,
        applied,
    ) = data
    if tile.any() or irr.any() or applied.any() or residue.any():
        raise ValueError("unexpected drainage, irrigation or residue carry")
    # Use local depths for the boundary check, including on lower OFEs.
    return (
        np.array(
            [
                p,
                ep + es + er,
                dp,
                lat,
                water + ice,
                snow * density / 1000,
                plant + residue,
                q * effective / length,
                runon,
                subrin,
            ]
        )
        * 1000
    )


def rust(folder, index, lengths):
    path = folder / "out/interchange/H.wat.parquet"
    t = pq.read_table(path)
    if not np.array_equal(
        np.column_stack([t[k] for k in ("OFE", "year", "julian")]), index
    ):
        raise ValueError(path)

    def col(k):
        return t[k].to_numpy().astype(float)

    if col("Tile").any() or col("Irr").any():
        raise ValueError(path)
    # Parquet Q uses cumulative area. Recover each OFE's local outflow depth.
    q = col("Q").reshape(-1, len(lengths)) * np.cumsum(lengths) / lengths
    return np.array(
        [
            col("P"),
            col("Ep") + col("Es") + col("Er"),
            col("Dp"),
            col("latqcc"),
            col("SoilWaterTotal"),
            col("Snow-Water"),
            col("InterceptionStorage"),
            q.ravel(),
            col("UpStrmQ"),
            col("SubRIn"),
        ]
    )


def budget(data, lengths):
    n = len(lengths)
    weights = lengths / lengths.sum()
    p, et, dp, lat, soil, snow, carry, q, upstream, subrin = data.reshape(10, -1, n)
    if not np.isfinite(data).all() or (carry < 0).any():
        raise ValueError("invalid water value")
    hill = {
        "P": p @ weights,
        "ET": et @ weights,
        "deep": dp @ weights,
        "lateral": lat[:, -1] * weights[-1],
        "Q": q[:, -1] * weights[-1],
        "soil": soil @ weights,
        "snow": snow @ weights,
        "carry": carry @ weights,
    }
    net = hill["P"] - hill["ET"] - hill["deep"] - hill["lateral"] - hill["Q"]
    base = net[1:] - np.diff(hill["soil"] + hill["snow"])
    residual = base - np.diff(hill["carry"])
    local = (p + upstream + subrin - et - dp - lat - q)[1:] - np.diff(
        soil + snow + carry, axis=0
    )

    # A boundary is counted once on each side in whole-hill mm.
    def mismatch(inflow, outflow):
        incoming = inflow * weights
        incoming[:, 1:] -= outflow[:, :-1] * weights[:-1]
        return abs(incoming).max()

    checks = {
        "max_surface_transfer_gap_mm": mismatch(upstream, q),
        "max_lateral_transfer_gap_mm": mismatch(subrin, lat),
        "max_local_abs_mm": abs(local).max(),
        "max_aggregation_gap_mm": abs(local @ weights - residual).max(),
    }
    return hill, base, residual, checks


def winter(folder, index, data, lengths):
    tmin, warm, rain, release = read_trace(folder / "runs/fort.889", index)
    rain_out, melt_out = read_trace(folder / "runs/fort.890", index)
    n = len(lengths)
    change = (rain + release - rain_out - melt_out) * 1000
    loss = change.reshape(-1, n) @ (lengths / lengths.sum())
    records = []
    for j, (o, y, d) in enumerate(index):
        if (y, d) == (2009, 1):
            records.append(
                {
                    "model": folder.name,
                    "ofe": o,
                    "year": y,
                    "julian": d,
                    "Tmin_C": tmin[j],
                    "P_mm": data[0, j],
                    "snow_open_mm": data[5, j - n],
                    "snow_close_mm": data[5, j],
                    "warm_override_mm": warm[j] * 1000,
                    "rain_before_mm": rain[j] * 1000,
                    "release_before_mm": release[j] * 1000,
                    "rain_after_mm": rain_out[j] * 1000,
                    "release_after_mm": melt_out[j] * 1000,
                    "removed_mm": change[j],
                }
            )
    return records, loss


def describe(v):
    return {"sum_mm": v.sum(), "max_abs_mm": abs(v).max(), "mean_abs_mm": abs(v).mean()}


def save(work, name, rows):
    with (work / name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: format(v, ".12g") if isinstance(v, float) else v
                    for k, v in row.items()
                }
            )


def main(study, work):
    with (ROOT / "inventory.csv").open() as stream:
        rows = dict(enumerate(csv.DictReader(stream), 1))
    with (STUDY / "balances.csv").open() as stream:
        published = {(int(r["id"]), r["model"]): r for r in csv.DictReader(stream)}
    summaries, examples, releases, changes = [], [], [], []
    for i in PANEL:
        row = rows[i]
        index = list(keys(*(int(row[k]) for k in ("first_year", "years", "ofes"))))
        width, lengths = geometry(study / str(i) / "rs")
        dates = [(y, d) for o, y, d in index if o == len(lengths)]
        patch = {}
        observations = {}
        worst = set()
        for m in ["old", "forest", "rs"] + (list(PATCH) if i == ROAD else []):
            clean = (work / "clean" if m in PATCH else study) / str(i) / m
            folder = work / str(i) / m
            summary, daily = history(clean, row, index, width, lengths)
            reported = daily["residual_mm"]
            if m not in PATCH:
                for k in ("residual_mm", "max_abs_residual_mm", "mean_abs_residual_mm"):
                    if format(summary[k], ".12g") != published[i, m][k]:
                        raise ValueError(("study drift", i, m, k))
            data = (
                rust(clean, index, lengths)
                if m == "rs"
                else native(folder, clean, index)
            )
            h, base, full, checks = budget(data, lengths)
            series = {
                "published": reported,
                "published_with_carry": reported - np.diff(h["carry"]),
                "direct": base,
                "direct_with_carry": full,
            }
            for method, v in series.items():
                j = int(abs(v).argmax()) + 1
                y, d = dates[j]
                summaries.append(
                    {
                        "id": i,
                        "model": m,
                        "method": method,
                        "days": len(v),
                        **describe(v),
                        "year": y,
                        "julian": d,
                        "signed_worst_mm": v[j - 1],
                    }
                )
            observations[m] = (series, h)
            worst.update(int(abs(v).argmax()) + 1 for v in series.values())
            if i == ROAD:
                if m != "rs":
                    records, removed = winter(folder, index, data, lengths)
                    releases.extend(records)
                    checks.update(
                        removed_mm=removed[1:].sum(),
                        residual_less_removed_mm=(full - removed[1:]).sum(),
                    )
                else:
                    checks.update(removed_mm="", residual_less_removed_mm="")
                changes.append(
                    {
                        "model": m,
                        **checks,
                        "Q_mm": summary["Q_mm"],
                        "SedLeave_kg_m": summary["SedLeave_kg_m"],
                        "LOSS_kg": summary["export_kg"],
                    }
                )
                if m in PATCH:
                    patch[m] = {**daily, "full_mm": full}
        for m, (series, h) in observations.items():
            for j in sorted(worst):
                y, d = dates[j]
                examples.append(
                    {
                        "id": i,
                        "model": m,
                        "year": y,
                        "julian": d,
                        **{k + "_mm": v[j - 1] for k, v in series.items()},
                        **{k + "_mm": v[j] for k, v in h.items()},
                        **{
                            k + "_open_mm": h[k][j - 1]
                            for k in ("soil", "snow", "carry")
                        },
                    }
                )
        if i == ROAD:
            impacts = []
            for k in ("Q_mm", "SedLeave_kg_m", "full_mm"):
                a, b = patch["parent"][k], patch["fix"][k]
                j = int(abs(b - a).argmax())
                y, d = dates[j + len(dates) - len(a)]
                impacts.append(
                    {
                        "field": k,
                        "year": y,
                        "julian": d,
                        "parent": a[j],
                        "fix": b[j],
                        "delta": b[j] - a[j],
                        "parent_sum": a.sum(),
                        "fix_sum": b.sum(),
                    }
                )
            save(work, "impact.csv", impacts)
    save(work, "closure.csv", summaries)
    save(work, "events.csv", examples)
    save(work, "winter.csv", releases)
    save(work, "road.csv", changes)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

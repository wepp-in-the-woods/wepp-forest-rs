"""Summarize saved candidate output. No model execution."""

import argparse
import csv
import math
from collections import defaultdict
from itertools import groupby
from pathlib import Path
from statistics import median

MODELS = {"P0", "P1", "P2", "P3", "P4", "W32", "P6a", "P6b", "P6c"}


def rows(path):
    with path.open() as f:
        yield from csv.DictReader(f)


def write(path, records):
    with path.open("w") as f:
        if not records:
            return
        writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def percent(x, base):
    return 100 * x / base if base else None


def pair(event, model, ref, name, valid):
    peak = model["peak_mm_h"]
    reference = ref["peak_mm_h"]
    return {
        "event": event,
        "peak": peak,
        "reference": reference,
        "delta": peak - reference,
        "valid": valid,
        "failed": not model["sediment_ok"],
        "source": model["source_mm"],
        "aligned": model["aligned_mm_h"],
        "step_peak": model["step_mm_h"],
        "lag": (model["start_s"] - ref["start_s"]) / 60
        if peak * reference > 0 and name != "P0"
        else None,
        "out": model["out_mm"],
        "ref_out": ref["out_mm"],
        "tail": model["tail_mm"],
        "storage": model["storage_mm"],
        "balance": model["residual_mm"],
        "exported": model["export_kg_m"],
        "ref_export": ref["export_kg_m"],
        "native": model["native_export_kg_m"],
        "steps": model["steps"],
        "rejected": model["rejected"],
        "calls": model["solves"],
        "gaps": model["gaps"],
        "active": model["active_bins"],
        "route_us": model["route_ns"] / 1000,
        "erosion_us": model["erosion_ns"] / 1000,
    }


def scores(records):
    def total(key):
        return math.fsum(r[key] for r in records)

    def magnitude(a, b):
        return math.fsum(abs(r[a] - r[b]) for r in records)

    good = [r for r in records if r["valid"]]

    def matched(key):
        return math.fsum(r[key] for r in good)

    def difference(key):
        return math.fsum(abs(r["exported"] - r[key]) for r in good)

    n = len(records)
    timing = [r for r in records if r["lag"] is not None]
    weight = sum(r["reference"] for r in timing)
    return {
        "days": n,
        "source_mm": total("source"),
        "surface_days": sum(r["out"] > 0 for r in records),
        "peak_sum_mm_h": total("peak"),
        "aligned_sum_mm_h": total("aligned"),
        "step_sum_mm_h": total("step_peak"),
        "peak_abs_pct": percent(magnitude("peak", "reference"), total("reference")),
        "peak_bias_pct": percent(total("delta"), total("reference")),
        "peak_mae_mm_h": magnitude("peak", "reference") / n,
        "timed_days": len(timing),
        "weighted_abs_min": sum(abs(r["lag"]) * r["reference"] for r in timing) / weight
        if weight
        else None,
        "out_mm": total("out"),
        "ref_out_mm": total("ref_out"),
        "recession_mm": total("tail"),
        "storage_mm": total("storage"),
        "max_residual_mm": max(abs(r["balance"]) for r in records),
        "sediment_days": len(good),
        "holds": total("failed"),
        "export_kg_m": matched("exported"),
        "ref_export_kg_m": matched("ref_export"),
        "native_kg_m": matched("native"),
        "export_abs_pct": percent(difference("ref_export"), matched("ref_export")),
        "export_native_abs_pct": percent(difference("native"), matched("native")),
        "steps": total("steps"),
        "rejected": total("rejected"),
        "solves": total("calls"),
        "active_bins": matched("active"),
        "gap_days": sum(r["gaps"] > 0 for r in good),
        "median_route_us": median(r["route_us"] for r in records),
        "mean_route_us": total("route_us") / n,
        "mean_erosion_us": total("erosion_us") / n,
    }


def summarize(root):
    if not (root / "complete").is_file():
        raise ValueError("incomplete manual replay")
    groups = defaultdict(list)
    coverage = []
    holds = []
    audit = {
        "rows": 0,
        "max_sediment_residual_kg_m": 0.0,
        "max_water_residual_mm": 0.0,
        "max_aligned_excess_mm_h": 0.0,
        "hourly_direct_controls": 0,
    }
    failures = 0
    for case in rows(root / "completed.csv"):
        control = case["control"]
        directory = root / Path(control).with_suffix("")
        climate = case["climate"]
        bp = climate != "cligen"

        def key(row):
            return tuple(int(row[k]) for k in ("year", "julian_day", "ofe"))

        # Validate against the original aligned clock before scoring rolling windows.
        expected = {
            key(r): r
            for r in rows(directory / "comparison.csv")
            if r["method"] == "refined"
            or (bp and float(r["direct_peak_mm_h"] or 0) > 0)
        }
        count = 0
        with (directory / "model.log").open() as log:
            for line in log:
                if line.startswith("SEDIMENT_HOLD,"):
                    holds.append([control, *line.strip().split(",", 9)[1:]])
        for date, series in groupby(rows(directory / "candidates.csv"), key):
            event = (control, *date)
            batch = list(series)
            values = {
                r["candidate"]: {
                    k: (v == "true" if k == "sediment_ok" else float(v or 0))
                    for k, v in r.items()
                    if k != "candidate"
                }
                for r in batch
            }
            if len(batch) != len(values) or values.keys() != MODELS.union(
                {"P5"} if bp else set()
            ):
                raise ValueError(f"unpaired candidates at {event}")
            for name, m in values.items():
                audit["rows"] += 1
                if not all(math.isfinite(x) for x in m.values()):
                    raise ValueError(f"non-finite value at {event} for {name}")
                audit["max_aligned_excess_mm_h"] = max(
                    audit["max_aligned_excess_mm_h"], m["aligned_mm_h"] - m["peak_mm_h"]
                )
                audit["max_water_residual_mm"] = max(
                    audit["max_water_residual_mm"], abs(m["residual_mm"])
                )
                if not m["sediment_ok"]:
                    failures += 1
                    continue
                residual = (
                    m["detachment_kg_m"] - m["deposition_kg_m"] - m["export_kg_m"]
                )
                audit["max_sediment_residual_kg_m"] = max(
                    audit["max_sediment_residual_kg_m"], abs(residual)
                )
            count += 1
            if date in expected:
                old = expected.pop(date)
                if not bp and values["P0"]["return_mm"] == 0:
                    if values["P0"]["export_kg_m"] != float(old["hourly_export_kg_m"]):
                        raise ValueError(f"direct hourly export mismatch at {event}")
                    audit["hourly_direct_controls"] += 1
                if bp:
                    # Relative bound for regrouping nonnegative native steps.
                    tol = (values["P5"]["steps"] + 288) * math.ulp(1.0) * 2
                    for new, prior in [
                        (values["P0"]["hourly_mm_h"], "hourly_direct_peak_mm_h"),
                        (values["P5"]["aligned_mm_h"], "direct_peak_mm_h"),
                    ]:
                        if not math.isclose(new, float(old[prior]), rel_tol=tol):
                            raise ValueError(
                                f"native clock mismatch at {event}: {new} vs {old[prior]}"
                            )
            elif not bp or values["P5"]["out_mm"] > 0:
                raise ValueError(f"unexpected event at {event}")
            valid = all(m["sediment_ok"] for m in values.values())
            mechanism = "mixed" if values["P0"]["return_mm"] > 0 else "direct"
            for ref in ["P5", "W32"] if bp else ["W32"]:
                for name, m in values.items():
                    if ref == "W32" and name == "P5":
                        continue
                    rec = pair(event, m, values[ref], name, valid)
                    split = (
                        [("outlet", "flow" if values["P5"]["out_mm"] else "no_flow")]
                        if bp
                        else []
                    )
                    for group, value in split + [
                        ("all", "all"),
                        ("id", case["id"]),
                        ("texture", case["texture"]),
                        ("severity", case["severity"]),
                        ("mechanism", mechanism),
                    ]:
                        groups[climate, ref, name, group, value].append(rec)
        if expected:
            raise ValueError(f"missing dates for {control}")
        coverage.append({"control": control, "days": count})
    totals, strata, extremes = [], [], []
    for (climate, ref, name, group, value), records in sorted(groups.items()):
        label = {"climate": climate, "reference": ref, "candidate": name}
        result = {
            k: (float(f"{v:.10g}") if isinstance(v, float) else v)
            for k, v in scores(records).items()
        }
        if group != "all":
            strata.append(dict(**label, group=group, value=value, **result))
            continue
        totals.append(dict(**label, **result))
        for quantity, a, b in [
            ("peak_mm_h", "peak", "reference"),
            ("export_kg_m", "exported", "ref_export"),
            ("out_mm", "out", "ref_out"),
            ("export_vs_native_kg_m", "exported", "native"),
        ]:
            available = (
                [r for r in records if r["valid"]] if a == "exported" else records
            )
            if not available:
                continue
            r = max(available, key=lambda x: abs(x[a] - x[b]))
            control, y, j, ofe = r["event"]
            extremes.append(
                dict(
                    **label,
                    quantity=quantity,
                    control=control,
                    year=y,
                    julian_day=j,
                    ofe=ofe,
                    estimate=r[a],
                    comparison=r[b],
                    delta=r[a] - r[b],
                )
            )
    with (root / "holds.csv").open("w") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "control",
                "year",
                "julian_day",
                "ofe",
                "candidate",
                "begin_s",
                "end_s",
                "outlet_m",
                "generated_m",
                "reason",
            ]
        )
        w.writerows(holds)
    if len(holds) != failures:
        raise ValueError("sediment holds do not match failed event rows")
    write(root / "audit.csv", [audit])
    write(root / "totals.csv", totals)
    write(root / "strata.csv", strata)
    write(root / "extremes.csv", extremes)
    write(root / "coverage.csv", coverage)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    summarize(parser.parse_args().root)

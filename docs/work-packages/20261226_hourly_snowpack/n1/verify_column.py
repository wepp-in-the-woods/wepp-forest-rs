"""Manual N1 verification. Read the existing CDP histories without altering them."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
COUPLED = HERE.parents[1] / "20261223_blackwood_snow/coupled"
sys.path.insert(0, str(COUPLED))
# isort: split
import simulate as prior

COMPARE = [
    "q0",
    "k",
    "swe",
    "depth",
    "temp",
    "out",
    "melt",
    "freeze",
    "heat",
    "excess",
    "unused",
    "cold_h",
]
FIELDS = [*COMPARE, "rain_out", "cold"]
UNITS = {"depth": "m", "temp": "degC", "cold_h": "h", "q0": "mm/h", "k": "mm/h/K"}


def run(exe, inputs, *args):
    output = subprocess.run(
        [exe, *args], input=inputs, stdout=subprocess.PIPE, check=True
    )
    return np.frombuffer(output.stdout, dtype="<f8")


def physical(w, control):
    # Recover the original wind term including the control's f32 roundoff.
    # Where the CDP experiment used empirical solar absorption, feed the
    # same energy through the boundary with the original albedo of 0.50.
    return [
        w.sw.where(w.substitute, 2 * w.original_sw),
        w.albedo.where(w.substitute, 0.5),
        w.lw,
        control.q0 * 1000 * prior.F - w.original_sw - w.original_lw,
        control.k * 1000 * prior.F - prior.B,
    ]


def compare(w, mode, case, ref, y, differences):
    # Compare flows as daily totals and stocks at the final hour.
    end = w.index.hour == 23
    days = w.index.normalize()
    count = w.season.value_counts().max()
    for k in COMPARE:
        d = (y[k] - ref[k]).abs()
        ix = d.gt(0)
        worst = d.idxmax()
        first = d[ix].index.min() if ix.any() else None
        # Require exact stocks and transfers on archived inputs. For
        # reassembled fluxes allow first-order accumulation of roundoff
        # over the longest winter at each field's own scale. The direct
        # heat integral uses post-refreeze capacity rather than re-summing
        # initial ice and precipitation. Only the heat ledger may round.
        rounds = count if case == "fluxes" else (1 if k == "heat" else 0)
        tolerance = rounds * np.finfo("f8").eps * ref[k].abs().max()
        row = {
            "mode": mode,
            "case": case,
            "field": k,
            "unit": UNITS.get(k, "mm"),
            "different": ix.sum(),
            "max_abs": d.max(),
            "roundoff_check": tolerance,
        }
        if k in ("swe", "depth", "temp"):
            row["daily_max_abs"] = d[end].max()
        elif k in ("melt", "freeze", "out", "heat", "excess", "unused"):
            row["daily_max_abs"] = (
                (ref[k].groupby(days).sum() - y[k].groupby(days).sum()).abs().max()
            )
            row["reference_total"] = ref[k].sum()
            row["column_total"] = y[k].sum()
        for label, at in (("first", first), ("worst", worst if ix.any() else None)):
            if at is None:
                continue
            row[label] = at
            row[label + "_reference"] = ref.at[at, k]
            row[label + "_column"] = y.at[at, k]
            for var in ["rain", "snow", "air"]:
                row[label + "_" + var] = w.at[at, var]
            for var in ["swe", "depth", "temp"]:
                row[label + "_opening_ref_" + var] = prior.opening(w, ref[var]).at[at]
                row[label + "_opening_col_" + var] = prior.opening(w, y[var]).at[at]
        differences.append(row)


def storms(w, y, events):
    start = w.index.get_indexer(events.start)
    end = w.index.get_indexer(events.end)
    assert (start >= 0).all() and np.array_equal(end - start + 1, events.hours)

    def total(series):
        v = series.to_numpy()
        return np.array([v[i : j + 1].sum() for i, j in zip(start, end, strict=True)])

    def change(series):
        return (
            series.iloc[end].to_numpy()
            - prior.opening(w, series).iloc[start].to_numpy()
        )

    water = total(w.p) - total(y.out) - change(y.swe)
    fresh = prior.C * w.snow * w.air.astype("f4").astype(float).clip(upper=0)
    heat = total(fresh + w.rain + y.rain_heat + y.heat - y.excess - y.out) + change(
        y.cold
    )
    return np.max(abs(water)), np.max(abs(heat))


def convert(a):
    # Raw executable records use metres of water. Preserve physical depth in m.
    for field in a:
        if field not in ("depth", "temp", "cold_h"):
            a[field] *= 1000
    return a


def verify(history, archived, work):
    work.mkdir(exist_ok=True, parents=True)
    w, _, forcing = prior.inputs(history)
    pd.testing.assert_frame_equal(w, pd.read_parquet(archived / "weather.parquet"))
    events = pd.read_csv(COUPLED / "events.csv", parse_dates=["start", "end"]).query(
        "source=='q5'"
    )
    assert (
        len(events) == 308
        and w.manual.count() == 297
        and prior.complete(w).sum() == 58440
    )
    scores = []
    differences = []
    winters = []
    for mode in ["D", "S"]:
        exe = work / ("column-" + mode)
        flags = ["--cfg", "standard"] if mode == "S" else []
        subprocess.run(
            ["rustc", "--edition", "2024", "-O", *flags, HERE / "column.rs", "-o", exe],
            check=True,
        )
        # Recover the pre-conversion hourly inputs, including S precision,
        # from the archived harness. It only retained D histories on disk.
        raw = run(prior.build(work, mode), forcing).reshape(
            len(w), -1, len(prior.FIELDS)
        )
        control = pd.DataFrame(raw[:, 0, :], index=w.index, columns=prior.FIELDS)
        # Match the input round trip from mm to metres in the selected
        # water precision. Report conservation against original rain/snow.
        typed = w.copy()
        for field in ("rain", "snow"):
            typed[field] = (w[field] / 1000).astype(
                "f4" if mode == "S" else "f8"
            ).astype(float) * 1000
        for case in [*prior.TRIALS, "fluxes"]:
            arm = "both" if case == "fluxes" else case
            original = pd.DataFrame(
                raw[:, prior.TRIALS.index(arm), :].copy(),
                index=w.index,
                columns=prior.FIELDS,
            )
            dry = (
                physical(w, control) if case == "fluxes" else [original.q0, original.k]
            )
            inputs = [
                w["first"],
                w.air.astype("f4"),
                w.snow / 1000,
                w.rain / 1000,
                original.rain_heat,
                *dry,
            ]
            binary = np.column_stack(inputs).astype("<f8").tobytes()
            a = run(exe, binary, case).reshape(len(w), len(FIELDS))
            y = convert(pd.DataFrame(a.copy(), index=w.index, columns=FIELDS))
            ref = convert(original)
            if mode == "D":
                retained = pd.read_parquet(archived / (arm + ".parquet"))
                np.testing.assert_array_equal(ref, retained[prior.FIELDS])
            y["rain_heat"] = ref.rain_heat
            np.testing.assert_array_equal(y.rain_out, np.minimum(y.out, typed.rain))
            np.testing.assert_array_equal(y.swe.gt(0), ref.swe.gt(0))
            np.testing.assert_allclose(
                y.cold, -prior.C * y.swe * y.temp, atol=1e-12, rtol=0.0
            )
            compare(w, mode, case, ref, y, differences)
            balances = pd.DataFrame(prior.audit(w, y, mode, case))
            winters.append(balances)
            prior.terms(typed, y.assign(passage=0.0), arm)
            water, heat = storms(w, y, events)
            hours = prior.complete(w)
            scores.append(
                {
                    "mode": mode,
                    "case": case,
                    "hours": len(w),
                    "pit_mae_mm": (w.manual - y.swe).abs().mean(),
                    "collector_mae_mm_h": (w.q5 - y.out).abs()[hours].mean(),
                    "delivery_mm": y.out.sum(),
                    "last_swe_mm": balances.terminal.sum(),
                    "hour_water_mm": balances.max_water.max(),
                    "hour_heat_mm": balances.max_heat.max(),
                    "storm_water_mm": water,
                    "storm_heat_mm": heat,
                    "winter_water_mm": balances.water_residual.abs().max(),
                    "winter_heat_mm": balances.heat_residual.abs().max(),
                }
            )
            print(
                mode,
                case,
                len(y),
                "hours",
                len(balances),
                "winters",
                len(events),
                "events",
                flush=True,
            )
    diff = pd.DataFrame(differences)
    for name, table in [
        ("differences", diff),
        ("scores", pd.DataFrame(scores)),
        ("winters", pd.concat(winters)),
    ]:
        table.to_csv(work / (name + ".csv"), index=False, float_format="%.17g")
    bad = diff[~diff.max_abs.le(diff.roundoff_check)]
    assert bad.empty, bad[["mode", "case", "field", "max_abs", "roundoff_check"]]
    print("Hourly histories, atmospheric integrals, ice presence and balances verified")


if __name__ == "__main__":
    verify(*[Path(p).resolve() for p in sys.argv[1:]])

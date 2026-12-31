"""Compare staged v3 output to v2 routed quantities and an independent deep ledger."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from replay import CASES, HERE

IDS = json.loads((HERE / "ids.json").read_text())
TABLES = json.loads((HERE / "interfaces.json").read_text())["tables"]
STUDY = HERE.parents[1] / "20261228_sediment"
TYPES = {
    "date32": pa.date32(),
    "u32": pa.uint32(),
    "f64": pa.float64(),
    "f64[5]": pa.list_(pa.field("element", pa.float64(), False), 5),
    "bool": pa.bool_(),
}


def read(folder, role):
    table = TABLES[role]
    frame = pq.read_table(folder / "interchange" / table["file"])
    schema = pa.schema(
        [
            pa.field(k, TYPES[t.rstrip("?")], t.endswith("?"))
            for k, t in table["fields"]
        ],
        metadata={"schema": IDS[role]},
    )
    assert frame.schema.equals(schema, check_metadata=True)
    result = {}
    for k, t in table["fields"]:
        a = frame[k].combine_chunks()
        if not t.endswith("?"):
            assert not a.null_count
        result[k] = (
            a.values.to_numpy().reshape(-1, 5)
            if t == "f64[5]"
            else a.to_numpy(zero_copy_only=False)
        )
    return result


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def audit(name, current, old, n):
    for file in (
        "interchange/chanwb.parquet",
        "interchange/sediment.channel.daily.parquet",
        "interchange/reach_groundwater.parquet",
    ):
        assert sha(old / file) == sha(current / file), (name, file)
    if name in CASES:
        assert sha(old / "sediment_budget.csv") == sha(current / "sediment_budget.csv")
    reach, g, x = [read(current, k) for k in ("ledger", "gauge", "interval")]
    for role, t in [("gauge", g), ("interval", x)]:
        q = t["gauge_m3"]
        kg = t["sediment_kg"]
        assert np.array_equal(q, t["routed_m3"])
        before = pq.read_table(old / "interchange" / TABLES[role]["file"])
        for k in ["routed_m3", "sediment_kg", "date"]:
            np.testing.assert_array_equal(t[k], before[k].to_numpy())
        np.testing.assert_array_equal(
            t["class_kg"],
            before["class_kg"].combine_chunks().values.to_numpy().reshape(-1, 5),
        )
        np.testing.assert_allclose(kg, t["class_kg"].sum(axis=1), rtol=1e-13)
        c = t["concentration_mg_l"]
        assert np.array_equal(np.isnan(c), q == 0)
        np.testing.assert_allclose(c[q > 0], 1000 * kg[q > 0] / q[q > 0], rtol=1e-14)
    assert np.array_equal(x["date"], g["date"].repeat(144))
    assert np.array_equal(x["start_s"], np.tile(np.arange(144) * 600, len(g["date"])))
    assert np.array_equal(reach["date"], g["date"].repeat(n))
    assert np.array_equal(
        reach["reach_id"], np.tile(np.arange(1, n + 1), len(g["date"]))
    )
    assert np.array_equal(g["gauge_peak_m3_s"], g["routed_peak_m3_s"])
    for k in ["gauge_m3", "sediment_kg"]:
        np.testing.assert_allclose(g[k], x[k].reshape(-1, 144).sum(axis=1), rtol=1e-13)
    flags = (x["gauge_m3"] == 0) & (x["sediment_kg"] > 0)
    assert np.array_equal(flags, x["mass_without_water"])
    assert np.array_equal(flags.reshape(-1, 144).any(axis=1), g["mass_without_water"])
    deep = reach["deep_seepage_m3"].reshape(-1, n).sum(axis=1)
    start = g["opening_deep_aquifer_m3"]
    end = g["closing_deep_aquifer_m3"]
    assert (
        start[0] == 0 and np.array_equal(start[1:], end[:-1]) and (end >= start).all()
    )
    np.testing.assert_allclose(deep, g["deep_seepage_m3"], rtol=1e-14)
    np.testing.assert_allclose(end, np.cumsum(deep), rtol=1e-13)
    assert (end[-1] == 0) == (name == "spring100")
    state = json.loads((current / "groundwater.restart.json").read_text())
    key = state["watershed"]["values"]
    assert [key[0], *key[2:7]] == [
        IDS[k] for k in ("cache", "watershed", "channel", "ledger", "gauge", "interval")
    ]
    restart = state["restart"]["values"]
    assert restart[0] == IDS["restart"]
    assert int(restart[5], 16) == int(end[-1].view(np.uint64))
    err = abs(g["basin_residual_m3"])
    return {
        "case": name,
        "days": len(end),
        "deep_m3": end[-1],
        "max_deep_error_m3": abs(deep - (end - start)).max(),
        "max_daily_basin_error_m3": err.max(),
        "net_basin_error_m3": g["basin_residual_m3"].sum(),
        "flagged_intervals": flags.sum(),
        "gauge_sha256": sha(current / "interchange/gauge_groundwater.parquet"),
        "interval_sha256": sha(current / "interchange/gauge_interval.parquet"),
    }


def screen(z, r, w):
    rows = []
    obs = pd.read_csv(
        STUDY / "storage/results/daily.csv", index_col="date", parse_dates=["date"]
    )
    weeks = pd.read_csv(STUDY / "recession/results/summer.csv").query(
        "period=='low' and run=='L50T30'"
    )
    ix = pd.DatetimeIndex(
        [day for row in weeks.itertuples() for day in pd.date_range(row.start, row.end)]
    )
    assert len(ix) == 77
    for case in pd.read_csv(STUDY / "storage/results/scores.csv").itertuples():
        if case.run.startswith(("K", "C")):
            continue
        folder = (z if case.run.startswith("local") else r) / case.run
        file = folder / "out/interchange/gauge_groundwater.parquet"
        source = pd.read_parquet(file).set_index("date")
        source.index = pd.to_datetime(source.index)
        g = source.loc[obs.index]
        q = g.routed_m3 / 86400
        np.testing.assert_allclose(g.gauge_m3 / 86400, obs[case.run], rtol=1e-12)
        if case.run in CASES:
            out = pd.read_parquet(
                w / case.run / "out/interchange/gauge_groundwater.parquet"
            )
            np.testing.assert_array_equal(source.routed_m3, out.gauge_m3)

        def metrics(v):
            return {
                "mean": v.mean(),
                "bias_pct": 100 * (v.sum() / obs.observed.sum() - 1),
                "matched_low": v.loc[ix].mean(),
                "nse": 1
                - ((v - obs.observed) ** 2).sum()
                / ((obs.observed - obs.observed.mean()) ** 2).sum(),
            }

        rows.append(
            {
                "case": case.run,
                "replayed": case.run in CASES,
                "turnover_days": case.turnover,
                "capacity_mm": case.depth_mm,
                "local_fraction": case.f,
                "observed_low": obs.observed.loc[ix].mean(),
                "observed_mean": obs.observed.mean(),
                **{"previous_" + k: v for k, v in metrics(obs[case.run]).items()},
                **metrics(q),
                "deep_mm_per_year": 1000
                * g.deep_seepage_m3.sum()
                / g.basin_area_m2.iloc[0]
                * 365.25
                / len(g),
            }
        )
    assert len(rows) == 21
    return rows


def main(f, z, r, w, out):
    out.mkdir(exist_ok=True)
    rows = [audit(k, w / "checks" / k, f / k, 3) for k in ("fork", "pulse")]
    rows.extend(audit(k, w / k / "out", r / k / "out", 315) for k in CASES)
    for name, data in [("checks", rows), ("screen", screen(z, r, w))]:
        pd.DataFrame(data).to_csv(
            out / (name + ".csv"), index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

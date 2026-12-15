"""Check outlet parity, summarize fixed windows and compare channel controls."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work, out = map(Path, sys.argv[1:])
ref = Path(__file__).resolve().parents[1] / "20261214_blackwood_sediment"


def dated(file):
    return pd.read_csv(file, index_col="date", parse_dates=["date"])


obs = dated(ref / "daily.csv")
day = obs[["obs_q", "obs_kg", "rock25_surface_m3", "rock25_hills_kg"]].copy()
day["event"] = 0
events = pd.read_csv(ref / "events.csv").query("flow=='rock25' and pa==19")
for e in events.itertuples():
    day.loc[e.start : e.end, "event"] = e.event
test = day.loc["1986":"1992-09-29"]
largest = test[test.event > 0].groupby("event").obs_kg.sum().nlargest(2).index
day["group"] = np.select(
    [
        day.event.isin(largest),
        day.event > 0,
        day.rock25_surface_m3 == 0,
        day.rock25_hills_kg == 0,
    ],
    ["floods", "other_events", "no_runoff", "runoff_no_sediment"],
    default="other_input",
)
day["group"] = day.group.where(day.index.isin(test.index), "unscored")
comparisons = []
for name in ("t19", "t10", "low19", "off19", "off10"):
    route = pd.read_csv(work / "rust" / name / "routed/water_events.csv")
    assert (route.element == 892).all()
    assert np.array_equal(route.year, day.index.year) and np.array_equal(
        route.day, day.index.dayofyear
    )
    assert np.isfinite(route.values).all() and (route >= 0).all().all()
    if name == "t19":
        baseline = route
        day["rust_m3"] = route.volume_m3.values
        day["rust_peak"] = route.peak_m3_s.values
        np.testing.assert_allclose(
            day.rust_m3 / 86400, obs.rock25_q, rtol=1e-11, atol=0
        )
    assert baseline[["volume_m3", "peak_m3_s"]].equals(
        route[["volume_m3", "peak_m3_s"]]
    )
    day[name + "_kg"] = route.outlet_sediment_kg.values
    if name.startswith("off"):
        assert (day.loc[day.group == "no_runoff", name + "_kg"] == 0).all()
    if name not in ("t19", "t10"):
        continue
    pa = name[1:]
    budget = dated(out / f"budget{pa}.csv")
    assert budget.index.equals(day.index)
    for a, b in [
        (day[name + "_kg"], obs["rock25_" + pa + "_kg"]),
        (budget.outlet_kg, day[name + "_kg"]),
        (budget.hills_kg, day.rock25_hills_kg),
    ]:
        np.testing.assert_allclose(a, b, rtol=2e-11, atol=0)
    assert (budget.surface_m3 == 0).equals(day.rock25_surface_m3 == 0)
    assert (budget.min_after_ft > 0).all()
    native = pd.read_csv(
        work / "forest" / name / "output/ebe_pw0.txt",
        sep=r"\s+",
        skiprows=9,
        header=None,
    )
    assert native[10].eq(892).all()
    dt = pd.to_datetime(
        {"day": native[0], "month": native[1], "year": native[2] + 1979}
    )
    assert day.index.equals(pd.DatetimeIndex(dt))
    for key, col, src in [
        ("kg", 6, day[name + "_kg"]),
        ("m3", 4, day.rust_m3),
        ("peak", 5, day.rust_peak),
    ]:
        other = day[f"forest_{name}_{key}"] = pd.Series(
            native[col].values, index=day.index
        )
        assert np.isfinite(other).all() and (other >= 0).all()
        delta = src - other
        date = delta.abs().idxmax()
        comparisons.append(
            {
                "pa": pa,
                "field": key,
                "date": date.date(),
                "rust": src[date],
                "forest": other[date],
                "delta": delta[date],
                "rust_total": src.sum() if key != "peak" else None,
                "forest_total": other.sum() if key != "peak" else None,
                "abs_sum": delta.abs().sum(),
            }
        )
rows = []
test = day[day.group != "unscored"]
assert len(test) == 2464 and (test.group == "no_runoff").sum() == 1729
for name in [
    "obs",
    "rock25_hills",
    "t19",
    "t10",
    "forest_t19",
    "forest_t10",
    "low19",
    "off19",
    "off10",
]:
    key = name + "_kg"
    ev = test[test.event > 0].groupby("event").sum(numeric_only=True)
    ratio = ev[key] / ev.obs_kg
    assert len(ratio) == 17
    rows.append(
        dict(
            trial=name,
            may1_kg=day.loc["1987-05-01", key],
            within=ratio.between(0.5, 1.5).sum(),
            events_kg=ev[key].sum(),
            **test.groupby("group")[key].sum().add_suffix("_kg").to_dict(),
            validation_kg=test[key].sum(),
            history_kg=day[key].sum(min_count=len(day)),
        )
    )
scores = pd.DataFrame(rows)
for file, table in [
    ("scores", scores),
    ("outlet", day.reset_index()),
    ("parity", pd.DataFrame(comparisons)),
]:
    table.to_csv(out / f"{file}.csv", index=False, float_format="%.12g")
print(scores.round(2).to_string(index=False))

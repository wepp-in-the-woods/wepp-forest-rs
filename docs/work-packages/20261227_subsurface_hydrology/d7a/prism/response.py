"""Compare generated storm rates and flood leverage at fixed D6 settings."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from scores import CAL, case_path, save, skill

DATES = CAL[CAL.year >= 1981]
PAIR = ("D25", "Q25")


def intensity(work):
    areas = pd.read_csv(ROOT / "passes.csv").pivot(
        index="hill", columns="model", values="area"
    )
    assert areas.index.tolist() == list(range(1, 602))
    np.testing.assert_array_equal(areas.D25, areas.Q25)
    calendar = np.column_stack([DATES.year, DATES.month, DATES.day])
    annual = pd.read_csv(HERE / "precip.csv").query("month == 0").set_index("source")
    rows = []
    for key, source in zip(PAIR, ("Daymet deck", "PRISM interpolated"), strict=True):
        home = case_path(work, key) / "runs"
        totals = []
        for hill, area in areas[key].items():
            path = home / f"p{hill}.cli"
            if key == "D25":
                # Skip the header and the archived deck's extra leap year.
                a = np.loadtxt(path, skiprows=15 + 366, usecols=(2, 1, 0, 3, 4, 6))
            else:
                columns = [
                    "year",
                    "month",
                    "day_of_month",
                    "precip_mm",
                    "duration_h",
                    "peak_intensity_ratio",
                ]
                a = (
                    pq.ParquetFile(str(path) + ".parquet")
                    .read(columns=columns, use_threads=False)
                    .to_pandas()
                    .to_numpy()
                )
            np.testing.assert_array_equal(a[:, :3], calendar)
            p, h, ratio = a[a[:, 3] > 0, 3:].T
            assert (h > 0).all() and np.isfinite(ratio).all()
            mean = p / h
            peak = mean * ratio
            totals.append(
                area
                * np.array(
                    [
                        p.sum(),
                        len(p),
                        h.sum(),
                        mean.sum(),
                        peak.sum(),
                        (peak > 25).sum(),
                    ]
                )
            )
        depth, wet, hours, rate, peak, high = np.sum(totals, axis=0) / (
            areas[key].sum() * DATES.year.nunique()
        )
        np.testing.assert_allclose(
            [depth, wet], annual.loc[source, ["x120", "positive"]].astype(float)
        )
        rows.append(
            {
                "model": key,
                "annual_mm": depth,
                "wet_days_y": wet,
                "mm_per_wet_day": depth / wet,
                "duration_h": hours / wet,
                "mean_mm_h": rate / wet,
                "peak_mm_h": peak / wet,
                "peak_above_25_mm_h_days_y": high,
            }
        )
    save("intensity", rows, HERE)


def response():
    q = pd.read_csv(ROOT / "daily.csv", index_col="date", parse_dates=True).loc[
        "1981":, ["obs", *PAIR]
    ]
    assert q.index.equals(DATES) and q.notna().all().all()
    events = pd.read_csv(ROOT / "floods.csv", parse_dates=["date"])
    events = events.query("pool == 'all'").set_index(["model", "rank"]).sort_index()
    dates = pd.DatetimeIndex(events.loc["D25"].date)
    assert dates.equals(pd.DatetimeIndex(events.loc["Q25"].date))
    assert len(dates) == 50 and q.obs.loc[dates].is_monotonic_decreasing
    # Each gauge-selected week counts once, in descending order of peak flow.
    weeks = pd.Series(0, index=q.index)
    for rank, date in enumerate(dates, 1):
        weeks.loc[pd.date_range(date - pd.Timedelta(days=3), periods=7)] = rank
    assert (weeks > 0).sum() == 350
    gap = ((q.Q25 - q.obs) ** 2 - (q.D25 - q.obs) ** 2) / (
        (q.obs - q.obs.mean()) ** 2
    ).sum()
    mask = [("weeks", n, (weeks > 0) & (weeks <= n)) for n in range(51)]
    mask += [
        ("peak_dates", None, q.index.isin(dates)),
        ("highest_1pct", None, q.obs >= q.obs.quantile(0.99)),
    ]
    results = []
    for exclusion, n, omit in mask:
        keep = q.loc[~omit]
        r = {
            "exclusion": exclusion,
            "weeks": n,
            "last_peak": dates[n - 1].date() if n else None,
            "days": len(keep),
            "omitted_nse_contribution": gap[omit].sum(),
        }
        for key in PAIR:
            stats = skill(keep[key], keep.obs)
            for metric in ("nse", "kge"):
                r[f"{key}_{metric}"] = stats[metric]
        results.append(r)
    full = results[0]
    np.testing.assert_allclose(gap.sum(), full["D25_nse"] - full["Q25_nse"])
    save("leverage", results, HERE)

    summary = []
    for key in PAIR:
        e = events.loc[key]
        np.testing.assert_allclose(e.same, q[key].loc[dates])
        np.testing.assert_allclose(
            e.best, q[key].rolling(3, center=True).max().loc[dates]
        )
        np.testing.assert_allclose(
            e.sim7, q[key].rolling(7, center=True).sum().loc[dates] * 86400
        )
        summary.append(
            {
                "model": key,
                "change_r": q[key].diff().corr(q.obs.diff()),
                "peak_day_mae_m3s": (e.same - e.obs).abs().mean(),
                "nearby_peak_mae_m3s": (e.best - e.obs).abs().mean(),
                "early": (e.lag < 0).sum(),
                "on_time": (e.lag == 0).sum(),
                "late": (e.lag > 0).sum(),
                "week_mae_million_m3": (e.sim7 - e.obs7).abs().mean() / 1e6,
            }
        )
    save("response", summary, HERE)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        intensity(Path(sys.argv[1]).resolve())
    response()

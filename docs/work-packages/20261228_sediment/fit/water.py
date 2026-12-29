"""Rank on discharge alone, using identical paired gauge weeks and event masks."""

import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

package = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(package / "outlet"), str(package / "calibration"), str(package)]
from routes import DATES, save, score
from run import BATCH, HERE, sha

REFERENCE = {
    "L50T30": (50, 30, 0.0),
    "spring50": (50, 10, 0.5),
    "spring100": (50, 10, 1.0),
}


def locations(w, v):
    return {
        **{name: (w / name, p, "control") for name, p in REFERENCE.items()},
        **{
            name: (v / name, p, stage)
            for stage, group in BATCH.items()
            for name, p in group.items()
        },
    }


def gauge(case):
    g = pd.read_parquet(case / "out/interchange/gauge_groundwater.parquet")
    g.index = pd.DatetimeIndex(g.date)
    assert g.index.equals(DATES)
    assert np.array_equal(g.gauge_m3, g.routed_m3) and np.array_equal(
        g.gauge_peak_m3_s, g.routed_peak_m3_s
    )
    assert g.gauge_m3.ge(0).all() and g.deep_seepage_m3.ge(0).all()
    np.testing.assert_array_equal(
        g.opening_deep_aquifer_m3, g.closing_deep_aquifer_m3.shift(fill_value=0)
    )
    np.testing.assert_allclose(
        g.deep_seepage_m3.cumsum(), g.closing_deep_aquifer_m3, rtol=1e-12
    )
    return g


def main(w, v, out):
    out.mkdir(exist_ok=True)
    obs, load, event, _ = score.observations()
    qo = obs.mean_m3_s.loc[load.index]
    assert len(qo) == 3925 and qo.index.equals(event.index)
    dates = qo.index
    low = pd.read_csv(HERE.parent / "recession/results/summer.csv").query(
        "period=='low' and run=='L50T30'"
    )
    weeks = [pd.date_range(i.start, i.end) for i in low.itertuples()]
    assert len(weeks) == 11
    measured = np.array([qo.loc[ix].mean() for ix in weeks])
    np.testing.assert_allclose(measured, low.obs, rtol=1e-10)
    daily = pd.DataFrame({"observed": qo, "event": event})
    ref = pd.read_csv(
        HERE.parents[1] / "20261227_subsurface_hydrology/d7a/daily.csv",
        parse_dates=["date"],
        index_col="date",
    ).loc[dates]
    summaries = []
    events = []
    lows = []
    rows = locations(w, v)
    for name in ["F", *rows]:
        if name == "F":
            q = ref.F
            record = {"run": name, "stage": "historical"}
        else:
            case, (d, t, f), stage = rows[name]
            cfg = tomllib.loads((case / "runs/gw.channel.toml").read_text())
            assert (
                cfg["schema"] == "wepp-forest-channel-groundwater-v2"
                and len(cfg["reaches"]) == 315
            )
            assert all(
                (
                    k["shallow_turnover_days"],
                    k["local_return_fraction"],
                    k["initial_shallow_fraction"],
                )
                == (t, f, 0)
                for k in cfg["reaches"]
            )
            assert sha(case / "runs/width.toml") == sha(w / "spring100/runs/width.toml")
            g = gauge(case).loc[dates]
            q = g.gauge_m3 / 86400
            rec = (
                g.deep_seepage_m3.sum()
                * 1000
                / g.basin_area_m2.iloc[0]
                * 365.25
                / len(dates)
            )
            record = {
                "run": name,
                "stage": stage,
                "storage_mm": d,
                "turnover_days": t,
                "local_fraction": f,
                "deep_mm_yr": rec,
            }
        daily[name] = q
        level = np.array([q.loc[ix].mean() for ix in weeks])
        for week, m, o in zip(weeks, level, measured, strict=True):
            lows.append(
                {
                    "run": name,
                    "start": week[0],
                    "end": week[-1],
                    "model": m,
                    "observed": o,
                }
            )
        for i in range(1, 37):
            sel = event == i
            s, r = q[sel], qo[sel]
            events.append(
                {
                    "run": name,
                    "event": i,
                    "start": s.index[0],
                    "end": s.index[-1],
                    "peak_obs": r.max(),
                    "peak_sim": s.max(),
                    "lag": (s.idxmax() - r.idxmax()).days,
                    "volume_obs_Mm3": r.sum() * 0.0864,
                    "volume_sim_Mm3": s.sum() * 0.0864,
                }
            )
        peaks = pd.DataFrame(events[-36:])

        def bias(idx, q=q):
            return 100 * (q[idx].sum() / qo[idx].sum() - 1)

        summaries.append(
            {
                **record,
                **score.flow(q, qo),
                "low_obs": measured.mean(),
                "low_sim": level.mean(),
                "low_mae": np.mean(abs(level - measured)),
                "high_weeks": sum(level > measured),
                "dry_days": sum(q == 0),
                "may_june_pct": bias(dates.month.isin([5, 6])),
                "summer_pct": bias(dates.month.isin([7, 8, 9])),
                "storm_pct": bias(event > 0),
                "floods_pct": bias(event.isin([22, 23])),
                "peak_mae": abs(peaks.peak_sim - peaks.peak_obs).mean(),
                "peak_same": sum(peaks.lag == 0),
            }
        )
    results = pd.DataFrame(summaries)
    winner = results[results.stage != "historical"].sort_values(
        "joint", ascending=False
    )
    print(
        winner[
            [
                "run",
                "joint",
                "nse",
                "kge",
                "bias_pct",
                "low_sim",
                "low_mae",
                "summer_pct",
                "storm_pct",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )
    for key, df in [
        ("water", results),
        ("peaks", pd.DataFrame(events)),
        ("weeks", pd.DataFrame(lows)),
        ("flow", daily.rename_axis("date").reset_index()),
    ]:
        save(df, out / (key + ".csv"))
    (out / "selected.txt").write_text(winner.iloc[0].run + "\n")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

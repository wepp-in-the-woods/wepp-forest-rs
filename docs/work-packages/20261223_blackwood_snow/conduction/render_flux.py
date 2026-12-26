"""Offline display of matched hours and uninterrupted fixed-arrival histories."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from score_flux import DATES, EVAL, HERE, HISTORY, MAIN, SITES, load, storage

# isort: split
from render_heat import encode


def table(name):
    return pd.read_csv(HERE / (name + ".csv"))


def build(work):
    days = table("clear_cold")
    dry = pd.read_csv(HERE.parent / "melt/days.csv")
    daily = {}
    hourly = {}
    for site in SITES.index:
        df = pd.read_parquet(work / f"{site}-{MAIN}.parquet")
        v = df.loc[EVAL]
        z = pd.concat(
            [
                v.obs.s,
                v.obs.d,
                v.clock.rain,
                v.clock.snow,
                *[v[m][["s", "r", "m", "f", "d", "t"]] for m in HISTORY],
            ],
            axis=1,
        )
        daily[site] = {
            str(y): encode(g) for y, g in z.groupby(EVAL.year + (EVAL.month >= 10))
        }
        a, b, x, _ = load(work, site, "D", MAIN)
        times = pd.DatetimeIndex(pd.to_datetime(dry.loc[dry.site == site, "day"]))
        wet = pd.DatetimeIndex(
            np.concatenate([pd.date_range(p, q).values for p, q in storage.EVENTS[:4]])
        )
        cold = set(days.loc[days.site == site, "day"])
        sample = {}
        for d in times.union(wet):
            first = DATES.get_loc(d) * 24
            sl = slice(first, first + 24)
            key = str(d.date())
            h, t, sd, sc = a[sl], b[sl], x[sl, 0, :], x[sl, 2, :]
            series = pd.DataFrame(
                {
                    "swe": h[:, 4] * 1000,
                    "t0": np.where(h[:, 4] > 0, t[:, 1], np.nan),
                    "air": t[:, 0],
                    "surface": np.where(
                        (sd[:, 10] > 0) & (sd[:, 0] > 0), sd[:, 12], np.nan
                    ),
                    "inside": np.where(sd[:, 0] > 0, sd[:, 13], np.nan),
                    "bulk": h[:, 13] * 1000,
                    "drain": sd[:, 3] * 1000,
                    "contact": sc[:, 3] * 1000,
                    "returned": sc[:, 9] * 1000,
                    "snow": t[:, 10] * 1000,
                    "rain": h[:, 3] * 1000,
                    "q": t[:, 3] * 1000,
                    "g": sd[:, 10] * 1000,
                    "depth": h[:, 6],
                    "melt": sd[:, 4] * 1000,
                }
            )
            group = "storm" if d in wet else "cold" if key in cold else "dry"
            sample[key] = [group, round(series.returned.sum(), 5), encode(series)]
        hourly[site] = sample
    scored = (
        table("scores")
        .query("mode=='D'")
        .groupby(["case", "arm"], as_index=False)
        .mean(numeric_only=True)
    )
    paired = table("contrasts").query("site=='all'")
    html = (HERE / "viewer.html").read_text()
    for k, v in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "CSS": (HERE.parent / "air/air.css").read_text(),
        "SITES": json.dumps(SITES.name.to_dict()),
        "HOURS": json.dumps(hourly, separators=(",", ":")),
        "DAYS": json.dumps(daily, separators=(",", ":")),
        "SCORES": scored.to_json(orient="records", double_precision=6),
        "PAIRS": paired.to_json(orient="records", double_precision=6),
    }.items():
        html = html.replace("@@" + k + "@@", v)
    assert "@@" not in html
    (HERE / "conduction.html").write_text(html)


if __name__ == "__main__":
    build(Path(sys.argv[1]))

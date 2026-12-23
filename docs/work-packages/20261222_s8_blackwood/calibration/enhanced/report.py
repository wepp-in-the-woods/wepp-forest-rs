"""Package the routed resistance experiment for inspection without network access."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from run import EVENTS, FACTORS

HERE = Path(__file__).resolve().parent


def run(cal, root, dest):
    series = {}
    table = pd.read_csv(dest / "comparison.csv")
    observed = pd.read_csv(cal / "continuous/observations.csv", parse_dates=["time"])
    gauge = pd.read_csv(
        HERE.parent.parent / "daily.csv", parse_dates=["date"]
    ).set_index("date")
    rows = []
    for event, center in EVENTS.items():
        d = pd.Timestamp(center)
        days = pd.date_range(d - pd.Timedelta(days=3), periods=7)
        obs = observed.loc[observed.event == str(center)]
        t = (obs.time - days[0]).dt.total_seconds().to_numpy() / 600
        assert t.min() >= 0 and t.max() < 1008
        v = obs.q.to_numpy()
        data = {
            "dates": days.strftime("%Y-%m-%d").tolist(),
            "obs": list(zip(t.tolist(), v.tolist())),
            "volume": 86400 * gauge.loc[days, "mean_m3_s"].sum(),
            "trials": [],
        }
        for m in FACTORS:
            if not ((table.event == event) & (table["mode"] == m)).any():
                continue
            line = (
                table.loc[(table.event == event) & (table["mode"] == m)]
                .iloc[0]
                .to_dict()
            )
            raw = pd.read_csv(root / f"results/{event}/m{m}/flow.csv")
            dates = pd.to_datetime(raw.year.astype(str), format="%Y") + pd.to_timedelta(
                raw.day - 1, unit="D"
            )
            ix = raw.index[dates.isin(days)]
            f = raw.loc[ix[0] - 1 : ix[-1]]
            assert len(f) == 1009 and f.end_s.iat[0] == 86400
            q = f.outlet_m3_s.to_numpy().astype(np.float32).astype(float)
            supply = f.external_m3_s.to_numpy()[1:]
            np.testing.assert_allclose(np.trapezoid(q, dx=600), line["volume_m3"])
            sim = np.interp(t, np.arange(len(q)), q)
            line.update(
                rmse=np.mean((sim - v) ** 2) ** 0.5,
                mae=abs(sim - v).mean(),
                obs_peak=v.max(),
                obs_volume=data["volume"],
                volume_bias=100 * (line["volume_m3"] / data["volume"] - 1),
                week_equivalent_h=line["volume_m3"] / 3600 / q.max(),
                peak_bias=100 * (q.max() / v.max() - 1),
                peak_index=int(q.argmax()),
                observed_index=t[v.argmax()],
                relative_cost=line["seconds"]
                / table.loc[
                    (table.event == event) & (table["mode"] == 1), "seconds"
                ].item(),
            )
            rows.append(line)
            data["trials"].append(
                dict(**line, q=q.round(6).tolist(), supply=supply.round(6).tolist())
            )
        series[event] = data
    pd.DataFrame(rows).to_csv(dest / "outlet.csv", index=False)
    shared = (HERE.parent / "viewer.html").read_text()
    head = shared.split("<main>")[0].replace(
        "Streamflow calibration", "Dynamic surface resistance"
    )
    axes = shared[shared.index("function axes(") : shared.index("const year=")]
    page = (HERE / "viewer.html").read_text()
    (dest.parent / "resistance.html").write_text(
        head
        + page.replace("/*AXES*/", axes).replace(
            "/*DATA*/", json.dumps(series, separators=(",", ":"), allow_nan=False)
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["capture", "work", "dest"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run(args.capture, args.work, args.dest)

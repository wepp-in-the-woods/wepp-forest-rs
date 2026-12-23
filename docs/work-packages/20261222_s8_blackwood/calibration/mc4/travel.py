"""Prepare offline time-step and friction comparisons for five Blackwood events."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from summary import CENTERS, HERE


def samples(folder, day, step):
    # 48 hours including both midnight endpoints. Subsampling here
    # affects only display. Keep the unrounded solver peaks in the table.
    d = pd.Timestamp(day)
    days = pd.read_csv(folder / "days.csv")
    index = days.index[(days.year == d.year) & (days.day == d.day_of_year)].item()
    first = index * 86400 // step
    data = pd.read_csv(
        folder / "flow.csv", skiprows=range(1, first), nrows=1 + 172800 // step
    )
    assert len(data) == 1 + 172800 // step and data.end_s.iat[0] == 86400
    grid = np.arange(2881) * 60
    flow = np.interp(grid, np.arange(len(data)) * step, data.outlet_m3_s)
    # Rates represent constant means inside the original 600 s bins.
    source = data.external_m3_s[1:].to_numpy().reshape(288, 600 // step)
    assert np.all(source == source[:, 0:1])
    return flow.round(5).tolist(), source[:, 0].round(5).tolist()


def generate(cal, dest):
    mc = cal / "mc"
    observations = pd.read_csv(
        cal / "continuous/observations.csv", parse_dates=["time"]
    )
    table = pd.read_csv(dest / "timesteps.csv")
    friction = pd.read_csv(dest / "friction.csv")
    events = {}
    for event, day in CENTERS.items():
        start = pd.Timestamp(day)
        obs = observations[observations.event == day]
        off = (obs.time - start).dt.total_seconds() / 60
        points = [[x, q] for x, q in zip(off, obs.q) if 0 <= x < 2880]
        lines = []
        fixed = table[(table.event == event) & (table.n == table.history_n)]
        for _, row in fixed.iterrows():
            step = int(row.step_s)
            folder = mc / "results" / event / f"{round(row.n * 1000):03}-{step}"
            q, source = samples(folder, day, step)
            lines.append(dict(friction=1, q=q, source=source, **row.to_dict()))
        if event == "jan97":
            for _, row in friction.iterrows():
                step = int(row.step_s)
                if row.friction == 1 and row.n == 0.04:
                    continue
                if row.friction == 1:
                    folder = mc / "results/jan97" / f"same-{step}"
                else:
                    folder = (
                        mc
                        / "friction/results"
                        / f"f{int(row.friction)}-{round(row.n * 1000):03}-{step}"
                    )
                q, source = samples(folder, day, step)
                lines.append(dict(q=q, source=source, **row.to_dict()))
        events[event] = {"day": day, "points": points, "lines": lines}
    shared = (HERE.parent / "viewer.html").read_text()
    head = shared.split("<main>")[0].replace(
        "Streamflow calibration", "Channel travel time"
    )
    axes = shared[shared.index("function axes(") : shared.index("const year=")]
    html = (HERE / "travel-viewer.html").read_text()
    (dest.parent / "travel.html").write_text(
        head
        + html.replace("/*AXES*/", axes).replace(
            "/*DATA*/", json.dumps(events, separators=(",", ":"), allow_nan=False)
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("calibration", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    generate(args.calibration, args.dest)

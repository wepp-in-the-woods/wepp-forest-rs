"""Manual storm-clock replay on the original calibrated MC4 capture."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "mc4"))
import friction
import summary

NAMES = {1: "Generated", 2: "Uniform 24 h", 3: "Ward timing"}
CENTER = "1997-01-01"


def build(cal, w, out):
    planes = pd.concat([pd.read_csv(w / f"work/H{i}/ofes.csv") for i in range(1, 602)])
    assert len(planes) == 2335 * 3 * 4
    assert not planes.duplicated(["hill", "ofe", "day", "factor"]).any()
    assert planes.groupby(["hill", "ofe", "day"]).precip_mm.nunique().max() == 1
    assert (planes.alpha_source == planes.alpha_applied).all()
    for key in [
        "soil_open_m3",
        "mobile_open_m3",
        "retained_open_m3",
        "transit_open_m3",
    ]:
        assert (
            planes[planes.day == 1].groupby(["hill", "ofe"])[key].nunique().max() == 1
        )
    planes["p_m3"] = planes.precip_mm * planes.area_m2 / 1000
    by_day = planes.groupby(["factor", "day"])[
        [c for c in planes if c.endswith("_m3")] + ["area_m2"]
    ].sum()
    by_day["p_mm"] = by_day.p_m3 * 1000 / by_day.area_m2
    by_day.to_csv(out / "planes.csv")
    flow = []
    for m, name in NAMES.items():
        rates, lat, base = friction.hills(w / f"f{m}")
        stage = w / f"inputs-{m}"
        stage.mkdir(exist_ok=True)
        friction.assemble(
            cal,
            stage,
            m,
            "jan97",
            [(1997, i) for i in range(1, 5)],
            8,
            rates,
            lat,
            base,
        )
        for day in range(4):
            flow.append(
                {
                    "name": name,
                    "day": day + 1,
                    "surface_m3": rates[:, day].astype(float).sum() * 600,
                    "lateral_and_tile_m3": lat[:, day].astype(float).sum(),
                    "base_m3": base[:, day].astype(float).sum(),
                }
            )
        for dt in (600, 5):
            dest = w / f"routed/{m}-{dt}"
            if m == 1 and dt == 5:
                continue
            dest.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                [
                    cal / f"mc/route{dt}",
                    stage,
                    "jan97",
                    dest,
                    *([] if m == 1 else ["0.040"]),
                ],
                check=True,
            )
            if m == 1:
                for path in ["flow.csv", "days.csv"]:
                    assert (dest / path).read_bytes() == (
                        cal / "mc/results/jan97/040-600" / path
                    ).read_bytes()
    pd.DataFrame(flow).to_csv(out / "supply.csv", index=False)


def summarize(cal, w, out):
    records = []
    g = pd.read_csv(cal / "continuous/observations.csv", parse_dates=["time"])
    g = g[g.event == CENTER]
    t = (g.time - pd.Timestamp(CENTER)).dt.total_seconds().to_numpy()
    mask = (t >= 0) & (t < 2 * 86400)
    obs = g.q.to_numpy()
    np.testing.assert_array_equal(t[mask], np.arange(192) * 900)
    data = {"obs": obs[mask].tolist(), "runs": []}
    data["volume"] = (
        pd.read_csv(HERE.parent / "attribution.csv")
        .set_index("date")
        .at[CENTER, "obs_m3"]
    )
    for dt in (600, 5):
        for m, name in NAMES.items():
            folder = (
                cal / "mc/results/jan97/040-5"
                if m == 1 and dt == 5
                else w / f"routed/{m}-{dt}"
            )
            metrics = summary.metrics(folder, CENTER)
            n = 86400 // dt
            days = pd.read_csv(folder / "days.csv")
            first = days.index[(days.year == 1997) & (days.day == 1)].item() * n
            f = pd.read_csv(
                folder / "flow.csv", skiprows=range(1, first), nrows=1 + 2 * n
            )
            assert f.end_s.iloc[0] == 86400 and f.day.iloc[-1] == 2
            q = f.outlet_m3_s.to_numpy().astype(np.float32).astype(float)
            sim = np.interp(t[mask], np.arange(len(q)) * dt, q)
            a = dict(
                name=name,
                **metrics,
                midnight_m3_s=q[n],
                rmse48_m3_s=np.mean((sim - obs[mask]) ** 2) ** 0.5,
                volume48_m3=np.trapezoid(q, dx=dt),
            )
            records.append(a)
            data["runs"].append(
                dict(
                    **a,
                    curve=q[:: 300 // dt].round(6).tolist()
                    if dt < 600
                    else np.interp(np.arange(577) / 2, np.arange(289), q)
                    .round(6)
                    .tolist(),
                )
            )
    pd.DataFrame(records).to_csv(out / "timing.csv", index=False)
    data["depth"] = pd.read_csv(out / "planes.csv").p_mm.iloc[:2].tolist()
    shared = (HERE.parent / "viewer.html").read_text()
    head = shared.split("<main>")[0].replace("Streamflow calibration", "Storm timing")
    axes = shared[shared.index("function axes(") : shared.index("const year=")]
    page = (HERE / "viewer.html").read_text()
    (out.parent / "storm.html").write_text(
        head
        + page.replace("/*AXES*/", axes).replace(
            "/*DATA*/",
            json.dumps(
                data, separators=(",", ":"), allow_nan=False, default=lambda x: x.item()
            ),
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cal", "work", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    if not args.summarize:
        build(args.cal, args.work, args.out)
    summarize(args.cal, args.work, args.out)

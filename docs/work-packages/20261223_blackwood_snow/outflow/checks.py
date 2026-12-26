"""Manual checks of the paired analysis, using scalar classifications in source units."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sources import HERE, smet, table
from study import profile, state


def boundaries():
    h = np.array([[0.1, 0.2]] * 5)
    t = np.array([[-1, -0.21], [-1, -0.2], [-0.2, 0.2], [-0.3, 0.21], [-2, -2]])
    x = pd.DataFrame({"depth": [0.301] * 4 + [0.300]})
    assert state(profile(x, h, t)).tolist() == [
        "cold",
        "mixed",
        "near",
        "missing",
        "missing",
    ]


def independent(root, site):
    # Use integer millimetres for sensor geometry, hundredths of a degree
    # for temperatures and raw collector counts for the 0.4 mm screen.
    if site == "CDP":
        d = table(root / "774221.tab")
        h = d.iloc[:, 1:12].to_numpy()
        t = d.iloc[:, 12:23].to_numpy()
        depth = d.iloc[:, 0]
        raw = table(root / "774238.tab").reindex(d.index)
        q = raw.iloc[:, [2, 3]].to_numpy()
        scale = np.array([9.6, 10.0])
    else:
        raw = smet(root / "w.smet")
        z = smet(root / "w2.smet")
        d = z[z.index.minute == 0].loc[: raw.index.max()]
        h = d[["HTS1", "HTS2", "HTS3"]].to_numpy()
        t = d[["TS1", "TS2", "TS3"]].to_numpy() - 273.15
        depth = np.minimum(d.HS, raw.HS.reindex(d.index) / 100)
        q = (
            raw.LYSI.reindex(d.index).to_numpy()
            + raw.LYSI.reindex(d.index - pd.Timedelta(minutes=30)).to_numpy()
        )[:, None]
        scale = np.array([0.4])
    counts = {"cold": 0, "mixed": 0, "near": 0}
    detections = []
    for when, mm, levels, temps, flow in zip(
        d.index, depth.to_numpy() * 1000, h * 1000, t * 100, q, strict=True
    ):
        if np.isnan(mm) or np.isnan(flow).any():
            continue
        inside = [
            round(b)
            for a, b in zip(levels, temps, strict=True)
            if a > 10 and round(mm) - round(a) > 100 and np.isfinite(b)
        ]
        if len(inside) < 2 or max(inside) > 20:
            continue
        label = (
            "cold" if max(inside) < -20 else "mixed" if min(inside) < -20 else "near"
        )
        counts[label] += 1
        if label == "cold" and (flow >= scale).all():
            detections.append(when)
    v = pd.read_csv(HERE / "profiles.csv").query("site==@site and group=='all'")
    assert counts == dict(zip(v.profile, v.hours, strict=True))
    times = (
        pd.read_csv(HERE / "detections.csv", parse_dates=["time"])
        .query("site==@site")
        .time
    )
    assert detections == times.tolist()
    a = pd.read_parquet(root / f"{site}.parquet")
    assert (a.weather.eq("dry") == a.p.eq(0).rolling(24).sum().eq(24)).all()
    for r in (
        pd.read_csv(HERE / "runs.csv", parse_dates=["start", "end"])
        .query("site==@site")
        .itertuples()
    ):
        u = a.loc[r.start : r.end]
        assert len(u) == r.hours and (u.state == "cold").all() and u.q.ge(0.4).all()
        assert np.isclose(u.q5.sum(), r.q5)
    print(site, counts, len(times), "cold flow hours verified")


if __name__ == "__main__":
    boundaries()
    for site in ["CDP", "WFJ"]:
        independent(Path(sys.argv[1]), site)

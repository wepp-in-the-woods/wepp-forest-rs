"""Reconcile soil transfers, surface routing and the archived hydrograph by hour."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))
from layers import reduce_one
from panel import digest
from replay import DIA, HERE
from results import load, save


def analyze(w, g):
    rel = Path(g) / "blackwood/101/D/candidate"
    base = w / rel
    stats = load(base, "1997-12-31")
    pd.testing.assert_frame_equal(
        pd.read_parquet(base / "daily.parquet"),
        pd.read_parquet(DIA / rel / "daily.parquet"),
        check_exact=True,
    )
    for k in ["wat", "pass"]:
        assert stats[k] == digest(
            DIA / rel / "hills/101/interchange" / f"H.{k}.parquet"
        )
    target = w / "filtered" / rel
    target.mkdir(parents=True, exist_ok=True)
    with (
        (base / "err").open("rb") as log,
        (target / "err").open("wb") as out,
        (target / "surface").open("wb") as surf,
    ):
        for line in log:
            if line.startswith(b"TOE,"):
                surf.write(line[4:])
            elif any(
                key in line[:14] for key in (b",1997,1,", b",1997,2,", b",1997,3,")
            ):
                out.write(line)
    _, check = reduce_one(target)
    assert check["days"] == 3
    n = stats["columns"]
    a = pd.read_parquet(target / "layers.parquet")
    a.hour += 24 * (pd.to_datetime(a.date).dt.day - 1)
    a["space"] = ((a.ul - a.opening - a.ice).clip(lower=0)).where(a.bottom <= 200, 0)
    a["up200"] = a.up.where(a.bottom == 200, 0)
    a["net"] = a.received - a.lateral
    a["net200"] = a.net.where(a.bottom <= 200, 0)
    a["net400"] = a.net.where(a.bottom == 400, 0)
    a["netdeep"] = a.net.where(a.bottom > 400, 0)
    a["down200"] = a.down.where(a.bottom == 200, 0)
    b = a.groupby(["hour", "cell"])[
        [
            "intake",
            "returned",
            "net",
            "net200",
            "net400",
            "netdeep",
            "up200",
            "down200",
            "space",
        ]
    ].sum()
    s = pd.read_csv(
        target / "surface",
        names=[
            "day",
            "cell",
            "h",
            "area",
            "start",
            "moving",
            "inflow",
            "reflow",
            "rain",
            "soil",
            "direct",
            "retained",
            "mobile",
            "reinf",
            "capture",
            "bypass",
            "room",
        ],
    )
    assert s.area.nunique() == 1 and s.bypass.eq(0).all()
    s["hour"] = 24 * (s.day - 1) + s.h + 1
    s = s.set_index(["hour", "cell"]).sort_index()
    assert len(s) == len(b) == n * 72 and s.index.equals(b.index)
    for k in ["inflow", "reflow"]:
        s[k] /= s.area
    cols = [
        "start",
        "moving",
        "inflow",
        "reflow",
        "rain",
        "soil",
        "direct",
        "retained",
        "mobile",
        "reinf",
        "capture",
        "room",
    ]
    s[cols] *= 1000
    s = s.join(b)
    assert (s.reinf == 0).all()
    s["store"] = s.retained + s.mobile - s.start - s.moving
    residual = s.rain + s.inflow + s.reflow - s.soil - s.direct - s.store
    np.testing.assert_allclose(residual, 0, atol=1e-9)
    np.testing.assert_allclose(s.intake, s.soil, rtol=0, atol=1e-9)
    s = s.reset_index()

    def upstream(field, lag):
        return s[field].shift(n * lag + 1, fill_value=0).where(s.cell > 1, 0)

    np.testing.assert_allclose(upstream("returned", 1), s.reflow, atol=1e-9, rtol=0)
    s["travel"] = upstream("direct", 0) - s.inflow
    s["waiting"] = upstream("returned", 0) - s.reflow
    s["export"] = (s.direct + s.returned).where(s.cell == n, 0)
    s["gross"] = s.returned.where(s.cell < n, 0)
    s["toe_return"] = s.returned - s.gross
    s["toe_direct"] = s.export - s.toe_return
    s["band"] = 1 + (s.cell - 1) // (n // 26)
    s["no_room"] = s.room.eq(0).astype(float)
    fields = [
        "rain",
        "intake",
        "reinf",
        "capture",
        "store",
        "gross",
        "toe_return",
        "toe_direct",
        "export",
        "travel",
        "waiting",
        "returned",
        "net",
        "net200",
        "net400",
        "netdeep",
        "up200",
        "down200",
        "space",
        "room",
        "no_room",
    ]
    hourly = s.groupby("hour")[fields].sum() / n
    change = (
        hourly.rain
        + hourly.returned
        - hourly.intake
        - hourly.store
        - hourly.travel
        - hourly.waiting
    )
    np.testing.assert_allclose(change, hourly.export, atol=1e-9, rtol=0)
    ref = pd.read_csv(HERE.parent / "d6_diagnostic/hydrograph.csv")
    ref = ref.loc[(ref.trial == g) & (ref.hour <= 72)].set_index("hour")
    np.testing.assert_allclose(
        hourly.export, ref.rate, atol=1e-9, rtol=2 * np.finfo("f").eps
    )
    bands = (
        s.groupby(["hour", "band"])[fields + ["inflow", "reflow", "direct"]].sum() / n
    )
    print(
        g,
        check["worst_m"],
        abs(residual).max(),
        abs(hourly.export - ref.rate).max(),
        s.reinf.sum() / n,
        flush=True,
    )
    return hourly.reset_index().assign(trial=g), bands.reset_index().assign(trial=g)


if __name__ == "__main__":
    data = [
        analyze(Path(sys.argv[1]).resolve(), g)
        for g in ["flux", "half", "flux_cross", "half_cross"]
    ]
    h, b = map(pd.concat, zip(*data))
    save(h, HERE / "surface.csv")
    save(b[b.band >= 21], HERE / "bands.csv")

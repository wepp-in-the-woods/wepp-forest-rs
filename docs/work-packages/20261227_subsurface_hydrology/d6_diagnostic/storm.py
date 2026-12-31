"""Compare the crossed initial states, fixed-date peaks and whole-event maximum."""

import io
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from exchange import jobs
from layers import reduce_one
from replay import ARC, case
from results import ARCHIVE, load, save


def analyze(args):
    w, g, parent, stock = args
    base = case(w, g, "blackwood", 101)
    assert (base / "exit").read_text().strip() == "0"
    stats = load(base, "1997-12-31")
    df = pd.read_parquet(base / "daily.parquet")
    hist = pd.read_parquet(case(ARC, parent, "blackwood", 101) / "daily.parquet").loc[
        :"1997"
    ]
    pd.testing.assert_frame_equal(df.loc[:"1996"], hist.loc[:"1996"], check_exact=True)
    if g in ("flux", "half"):
        assert df.compare(hist).index.to_list() == list(
            pd.date_range("1997-12-30", "1997-12-31")
        )
    if g.endswith("_self"):
        expected = pd.read_parquet(case(w, parent, "blackwood", 101) / "daily.parquet")
        pd.testing.assert_frame_equal(df, expected, check_exact=True)
    out = case(w / "filtered", g, "blackwood", 101)
    out.mkdir(parents=True, exist_ok=True)
    delta = []
    with (base / "err").open("rb") as f, (out / "err").open("wb") as dst:
        for line in f:
            if line.startswith(b"SWAP,"):
                delta.append(float(line.split(b",")[1]))
            if b",1997,1," in line[:15]:
                dst.write(line)
    if stock is not None:
        np.testing.assert_allclose(
            delta,
            (stock[:, :, 1] - stock[:, :, 0]).sum(axis=1),
            rtol=0,
            atol=6 * np.finfo(float).eps,
        )
    _, check = reduce_one(out)
    assert check["days"] == 1
    data = pd.read_parquet(out / "layers.parquet")
    n = stats["columns"]
    assert data.area.nunique() == 1 and len(data) == n * 24 * 6
    data["toe"] = data.lateral.where(data.cell == n, 0)
    data["space"] = ((data.ul - data.opening - data.ice).clip(lower=0)).where(
        data.bottom <= 200, 0
    )
    fields = ["opening", "intake", "returned", "toe", "closing", "space"]
    hourly = data.groupby("hour")[fields].sum() / n
    encoded = pd.read_csv(
        io.BytesIO(
            subprocess.check_output([ARCHIVE / "hours", base / "hills/101/H101.hbp"])
        )
    )
    event = encoded.query("year==1997 and julian==1").set_index("hour")
    hourly["surface"] = event.surface_m3 * 1000 / stats["area"]
    first = df.loc["1997-01-01"]
    np.testing.assert_allclose(
        hourly[["surface", "toe"]].sum(),
        first[["surface", "lateral"]],
        rtol=5 * np.finfo("f").eps,
    )
    hourly["trial"] = g
    weekly = df.loc["1997-01-01":"1997-01-07"]
    result = {
        "trial": g,
        "delta_liquid_mm": np.mean(delta) * 1000 if delta else 0,
        "opening": hourly.opening.iloc[0],
        "surface": first.surface,
        "peak": first.peak,
        "hour": first.hour,
        "intake": hourly.intake.sum(),
        "returned": hourly.returned.sum(),
        "toe": hourly.toe.sum(),
        "closing": hourly.closing.iloc[-1],
        "week_surface": weekly.surface.sum(),
        "week_peak": weekly.peak.max(),
        "peak_date": weekly.peak.idxmax().date(),
        "peak_hour": weekly.loc[weekly.peak.idxmax(), "hour"],
    }
    data["parent"] = (data.cell - 1) // (n // 26) + 1
    cells = data.groupby(["parent", "hour"])[fields].sum() / (n / 26)
    cells["trial"] = g
    return stats, check, result, hourly.reset_index(), cells.reset_index()


def main(w):
    pairs = [(w, g, g, None) for g in ["flux", "half"]] + [
        (w, g, grid, a) for _, g, _, _, grid, _, _, a in jobs(w)
    ]
    with ProcessPoolExecutor(4) as pool:
        parts = list(pool.map(analyze, pairs))
    for i, name in enumerate(["runs", "balance", "event", "hours", "cells"]):
        group = [x[i] for x in parts]
        out = pd.DataFrame(group) if i < 3 else pd.concat(group, ignore_index=True)
        save(out, w / (name + ".csv"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

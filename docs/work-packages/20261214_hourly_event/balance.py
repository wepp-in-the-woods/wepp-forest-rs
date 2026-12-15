"""Audit daily storage, WQ ledgers and delivery from the full instrumented replay."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
release = root / sys.argv[2]
water = root / "warchive"
inventory = pd.read_csv(
    Path(__file__).resolve().parents[3] / "diagnostics/hillslopes/inventory.csv"
)


def one(i):
    deck = inventory.iloc[i - 1]
    q = release / str(i)
    inst = water / str(i)
    x = pd.read_csv(inst / "daily.csv")
    original = pd.read_csv(q / "daily.csv")
    assert x[original.columns].equals(original), i
    residual = (
        x.precipitation_mm
        + x.surface_runon_mm
        + x.subsurface_runon_mm
        + x.get("irrigation_mm", 0)
        - x.qofe_mm
        - x.lateral_flow_mm
        - x.tile_mm
        - x.transpiration_mm
        - x.evaporation_mm
        - x.deep_percolation_mm
        - x.storage_change_mm
        - x.winter_trace_mm
    )
    assert np.isfinite(residual).all()
    k = residual.abs().idxmax()
    n = deck.ofes
    out = {
        "id": i,
        "ofes": n,
        "year": deck.first_year + x.simulation_year[k] - 1,
        "julian": x.julian_day[k],
        "ofe": x.ofe[k],
        "residual_mm": residual[k],
        "sum_mm": residual.sum(),
        "mean_abs_mm": residual.abs().mean(),
        "rows": len(x),
    }
    if pd.notna(deck.wq_config):
        wq = pd.read_csv(
            q / "ledger.csv",
            usecols=["residual", "scaled_residual", "sediment", "sediment_in"],
        )
        assert np.isfinite(wq.to_numpy()).all()
        out.update(
            wq_rows=len(wq),
            wq_abs=wq.residual.abs().max(),
            wq_scaled=wq.scaled_residual.abs().max(),
        )
    return out


ids = pd.read_csv(release / "verified.csv").query('balance=="hourly"').id.tolist()
with ProcessPoolExecutor(12) as pool:
    a = pd.DataFrame(pool.map(one, ids))
a.to_csv(root / "balance.csv", index=False, float_format="%.12g")
print(a.loc[a.residual_mm.abs().nlargest(6).index].to_string(index=False))
print(a.wq_rows.count(), a.wq_rows.sum(), a.wq_abs.max(), a.wq_scaled.max())
for _, g in a.groupby(a.ofes > 1):
    print(len(g), g.residual_mm.abs().max(), np.average(g.mean_abs_mm, weights=g.rows))

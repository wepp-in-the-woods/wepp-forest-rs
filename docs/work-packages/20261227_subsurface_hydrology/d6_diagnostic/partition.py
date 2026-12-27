"""Attribute flux differences with a two-factor exchange on common parent support."""

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import case
from results import ARCHIVE, save


def main(w):
    e = pd.read_csv(w / "event.csv").set_index("trial")
    c = pd.read_csv(w / "cells.csv")
    rows = []
    positions = []
    trace = []
    for name in [
        "surface",
        "peak",
        "week_surface",
        "week_peak",
        "intake",
        "returned",
        "toe",
    ]:
        x = e[name]
        state = ((x.flux_cross - x.flux) + (x.half_flat - x.half_cross)) / 2
        grid = ((x.half_cross - x.flux) + (x.half_flat - x.flux_cross)) / 2
        detail = x.half - x.half_flat
        assert np.isclose(state + grid + detail, x.half - x.flux)
        rows.append(
            {
                "quantity": name,
                "fine_minus_coarse": x.half - x.flux,
                "inherited": state,
                "grid_and_other_state": grid,
                "subcell_detail": detail,
                "interaction": (x.half_flat - x.half_cross) - (x.flux_cross - x.flux),
            }
        )
    for g in e.index:
        base = case(w, g, "blackwood", 101)
        f = pd.read_csv(
            io.BytesIO(
                subprocess.check_output(
                    [ARCHIVE / "hours", base / "hills/101/H101.hbp"]
                )
            )
        )
        f = f.query("year==1997 and 1<=julian<=7").copy()
        a = pd.read_csv(w / "runs.csv").set_index("grid").at[g, "area"]
        rates = (
            f.set_index(24 * (f.julian - 1) + f.hour).surface_m3.reindex(
                range(1, 169), fill_value=0
            )
            * 1000
            / a
        )
        np.testing.assert_allclose(
            [rates.max(), rates.sum()],
            e.loc[g, ["week_peak", "week_surface"]].astype(float),
            rtol=6 * np.finfo("f").eps,
        )
        trace.extend({"trial": g, "hour": k, "rate": v} for k, v in rates.items())
        pos = c[c.trial == g].groupby("parent")[["intake", "returned"]].sum() / 26
        np.testing.assert_allclose(
            pos.sum(), e.loc[g, ["intake", "returned"]].astype(float), rtol=2e-9
        )
        positions.append(pos.reset_index().assign(trial=g))
    save(pd.DataFrame(trace), w / "hydrograph.csv")
    save(pd.concat(positions), w / "position.csv")
    save(pd.DataFrame(rows), w / "effects.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

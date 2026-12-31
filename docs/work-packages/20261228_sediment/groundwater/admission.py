"""Compare first groundwater admission with terminal flow on archived routes."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from baseline import score, sha


def history(folder, n, audit):
    outlet = folder / "chanwb.parquet"
    assert sha(outlet) == audit.water_sha256
    q = pd.read_parquet(outlet)
    assert len(q) == audit.days and q.Elmt_ID.nunique() == 1
    dates = pd.date_range("1980-01-01", periods=len(q))
    np.testing.assert_array_equal(q.year, dates.year)
    np.testing.assert_array_equal(q.julian, dates.day_of_year)
    file = folder / "chnwb.parquet"
    cols = ["year", "julian", "wepp_id", "Base (mm)", "Area (m^2)"]
    reach = pd.read_parquet(file, columns=cols)
    assert len(reach) == len(q) * n
    np.testing.assert_array_equal(reach.year, dates.year.repeat(n))
    np.testing.assert_array_equal(reach.julian, dates.day_of_year.repeat(n))
    np.testing.assert_array_equal(reach.wepp_id, np.tile(np.arange(1, n + 1), len(q)))
    # chnwb writes the first admission as depth over the channel soil footprint.
    base = (reach["Base (mm)"] * reach["Area (m^2)"] / 1000).to_numpy().reshape(-1, n)
    assert np.isfinite(base).all() and base.min() >= 0
    np.testing.assert_allclose(base[:, -1], q["Baseflow (m^3)"], rtol=1e-12)
    water = pd.DataFrame(
        {
            "first": base.sum(axis=1),
            "terminal": q["Outflow (m^3)"].to_numpy(),
            "active": (base > 0).sum(axis=1),
        },
        index=dates,
    )
    generated = pd.read_parquet(
        folder / "loss_pw0.all_years.hill.parquet", columns=["year", "Baseflow Volume"]
    )
    yearly = water.groupby(dates.year)["first"].sum()
    hills = generated.groupby("year")["Baseflow Volume"].sum()
    np.testing.assert_array_equal(yearly.index, hills.index)
    return water, (yearly - hills).abs().max(), sha(file)


def main(a, b, dest):
    audit = pd.read_csv(HERE.parent / "results/audit.csv", index_col="run")
    _, _, ids, _ = score.observations()
    rows = []
    for key, case, n in [
        ("D10", a / "base/blackwood/D-both", 315),
        ("D25", a / "D25/blackwood/D-both", 315),
        ("Rule", b / "blackwood", 315),
        ("A", b / "map", 371),
    ]:
        water, error, digest = history(case / "out/interchange", n, audit.loc[key])
        groups = {"history": water}
        if key != "A":
            for label, mask in [
                ("scored", ids >= 0),
                ("events", ids > 0),
                ("outside", ids == 0),
                ("floods", ids.isin([22, 23])),
            ]:
                groups[label] = water.loc[ids[mask].index]
        for period, block in groups.items():
            vol = block.sum()
            rows.append(
                {
                    "run": key,
                    "period": period,
                    "days": len(block),
                    "admission_m3": vol["first"],
                    "terminal_m3": vol.terminal,
                    "ratio_pct": 100 * vol["first"] / vol.terminal,
                    "positive_reach_days_pct": 100 * vol.active / (n * len(block)),
                    "max_annual_admission_vs_hills_m3": error,
                    "chnwb_sha256": digest,
                }
            )
    pd.DataFrame(rows).to_csv(dest, index=False, float_format="%.12g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

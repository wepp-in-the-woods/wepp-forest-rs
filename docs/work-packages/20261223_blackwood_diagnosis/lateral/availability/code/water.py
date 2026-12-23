"""Aggregate all daily passes, separate toe delivery from gross inter-OFE fluxes."""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from common import COLUMNS, DATES, FACT, SITES, cal, read, run, save, sys

years = DATES.year >= 1982
spring = years & (DATES.month >= 4) & (DATES.month <= 7)
periods = {
    "annual": years,
    "Apr-Jul": spring,
    "Apr-May": spring & (DATES.month <= 5),
    "Jun-Jul": spring & (DATES.month >= 6),
    "Nov-Dec": years & (DATES.month >= 11),
    "antecedent": (DATES >= "2005-04-19") & (DATES <= "2005-05-18"),
    "event": (DATES == "2005-05-19"),
    "week": (DATES >= "2005-05-16") & (DATES <= "2005-05-22"),
}


def summarize(h):
    d, area = read(run(m), h, "s7")
    assert len(area) == SITES.at[h, "size"]
    assert abs(area.sum() - SITES.at[h, "sum"]) <= 1e-5 * area.sum()
    assert np.isfinite(d).all()
    key = ["surface", "lateral", "base", "liquid", "et", "deep"]
    k = [COLUMNS.index(v) for v in key]
    v = d[:, k]
    supply = d[:, :4].sum(axis=1)
    rows = []
    for label, sel in periods.items():
        row = {
            "model": m,
            "hill": h,
            "period": label,
            "ofes": len(area),
            "area_m2": area.sum(),
        }
        row.update({name + "_m3": qty for name, qty in zip(key, v[sel].sum(axis=0))})
        row["supply_m3"] = supply[sel].sum()
        row["storage_gain_m3"] = np.diff(d[:, COLUMNS.index("soil")])[sel[1:]].sum()
        rows.append(row)
    return d, rows


if __name__ == "__main__":
    for m in sys.argv[3:]:
        total = np.zeros((len(DATES), len(COLUMNS)))
        records = []
        with ProcessPoolExecutor(3) as pool:
            for d, rows in pool.map(summarize, range(1, 602)):
                total += d
                records.extend(rows)
        data = pd.DataFrame(records)
        assert data[data.period == "annual"].ofes.sum() == 2335
        assert np.allclose(data[data.period == "annual"].area_m2.sum(), FACT * 1000)
        if m in ("D10", "D25"):
            expected = (
                np.load(cal / "spring/full/totals.npz")["D"]
                if m == "D10"
                else np.load(cal / "lateral/D25/total.npy")
            )
            np.testing.assert_allclose(total, expected, rtol=1e-12)
        np.save(m + ".npy", total)
        save(data, "hill-water-" + m)
        print(m, len(data), flush=True)

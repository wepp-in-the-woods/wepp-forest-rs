"""Check R1's paired reductions against the R0 contacts and original handoff volumes."""

import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from replay import load


def check(work):
    root = work / "results"
    hills = pd.read_csv(root / "paired.csv")
    cases = hills[hills.role.isin(["majority", "plurality"])]
    assert len(hills) == 102 and len(cases) == 68
    assert hills.hbp_identical_A.all()
    assert hills.hbp_identical_B.equals(hills.values_changed.eq(0))
    local = pd.read_csv(root / "local_A.csv")
    events = load("events").query("autumn")
    arrivals = load("arrivals").merge(events[["date"]])
    original = arrivals.merge(
        local,
        left_on=["date", "hill", "ofe"],
        right_on=["event", "hill", "ofe"],
        validate="1:1",
    )
    assert len(original) == 71 * 23
    for k, v in [("liquid", "liquid_mm"), ("arrival", "arriving_mm")]:
        np.testing.assert_allclose(original[k], original[v], rtol=1e-10)
    # Accumulate volumes before converting to depth. Select by calendar date,
    # independently of the simulation-day indexing used for the published tables.
    combined = (
        pd.read_csv(root / "windows.csv").query("weight=='area'").set_index("event")
    )
    area = cases.area_m2_A.sum()
    with duckdb.connect(config={"threads": 4}) as con:
        for arm in "AB":
            files = [
                str(work / arm / f"interchange/H{i}.recharge.parquet")
                for i in cases.hill
            ]
            table = con.read_parquet(files)
            table.create_view("passes", replace=True)
            raw = con.sql("""select date, count(*) n, sum(surface_m3+lateral_m3) v
                from passes group by date order by date""").df()
            assert raw.n.eq(68).all() and len(raw) == 8766
            volume = raw.set_index("date").v
            mm = (
                np.array(
                    [volume.loc[r.first : r.last].sum() for r in events.itertuples()]
                )
                * 1000
                / area
            )
            other = combined.loc[events.date, "quick_" + arm]
            print(arm, "max difference in mm", max(abs(mm - other)))
            np.testing.assert_allclose(mm, other, rtol=1e-10)
    print("Selected area / basin", area / load("ofes").area_m2.sum())
    print(
        "Equivalent basin depth, mm",
        combined.d_quick.sum() * area / load("ofes").area_m2.sum(),
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))

"""Evaluate uniform hillslope controls and repeat matched N5 observations."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from run_links import HERE

sys.path.insert(0, str(HERE.parent / "storage"))
import results
from results import flights, summary

# isort: split
from hills import calendar, read


def uniform(work, out):
    rows = []
    for home in sorted((work / "uniform").iterdir()):
        mode, arm, n = home.name.split("-")
        (home / "output").mkdir(exist_ok=True)
        link = home / "output/H1.hbp"
        if not link.exists():
            link.hardlink_to(home / "hills/1/H1.hbp")
        x, a, _, _ = read(home, 1, calendar("cedar"), False)
        assert a["area"] == 12800 and a["ofes"] == int(n)
        x /= a["area"]
        x["delivery"] = x.surface + x.lateral + x.base
        x["ds"] = x.soil.diff()
        assert np.max(abs(x.lateral - x.wat_lateral)) < 0.0001
        for label, start, stop, years in [
            ("annual", "1982", "2002", 21),
            ("validation", "1995", "2002", 8),
            ("oct", "1994-10-26", "1994-10-27", 1),
            ("nov", "1999-11-25", "1999-11-25", 1),
        ]:
            y = x.loc[start:stop]
            row = {
                "mode": mode,
                "arm": arm,
                "n": int(n),
                "period": label,
                "area": a["area"],
                "max_hill_gap_m3": a.get("hill_peak"),
                "pass_sha": a["pass_sha256"],
            }
            row.update(
                (
                    y[
                        [
                            "precip",
                            "liquid",
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "deep",
                            "et",
                            "ds",
                        ]
                    ].sum()
                    / years
                ).to_dict()
            )
            row["peak"] = y.delivery.max()
            row["peak_date"] = y.delivery.idxmax().date()
            rows.append(row)
    frame = pd.DataFrame(rows)
    assert len(rows) == 64
    for m in "DS":
        assert frame.query("mode==@m and n==1").pass_sha.nunique() == 1
    frame.sort_values(["mode", "period", "arm", "n"]).to_csv(
        out / "uniform.csv", index=False, float_format="%.10g"
    )


def panel(terrain, work, out):
    results.ARMS = summary.ARMS = flights.ARMS = ["archive", "active", "top", "same"]
    summary.REF.update(top="active", same="top")
    summary.DATES["cedar"] = ["1994-10-26", *summary.DATES["cedar"]]
    summary.summarize(work, out)
    flights.sample(terrain, work, out)
    results.seasons(work, out)


if __name__ == "__main__":
    terrain, work, out = map(Path, sys.argv[1:4])
    uniform(work, out)
    if len(sys.argv) == 4:
        panel(terrain, work, out)

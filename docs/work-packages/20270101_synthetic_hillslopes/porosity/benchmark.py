"""Report time, resource use, complete runoff and sediment for release checks."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
rows = []


def report(label, hill, tag, years):
    path = root / tag / "interchange"
    daily = (
        pd.read_parquet(path / f"H{hill}.recharge.parquet")
        if (path / f"H{hill}.recharge.parquet").exists()
        else None
    )
    text = (root / (tag + ".log")).read_text()
    checks = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        text,
    )
    assert len(checks) == 5 and all(
        int(d) == years and abs(float(m)) <= float(b) for _, d, _, m, b in checks
    )
    wall, user, system, rss = map(float, (root / (tag + ".time")).read_text().split())
    if daily is not None:
        assert len(daily) == years
        classes = np.stack(daily.class_kg)
        assert classes.min() >= 0
        np.testing.assert_allclose(
            classes.sum(1), daily.sediment_kg, rtol=1e-9, atol=1e-8
        )
    else:
        assert tag == "cedar"
        daily = pd.read_parquet(path / "H.pass.parquet")
        assert len(daily) == years
        daily["surface_m3"] = daily.runvol
        daily["sediment_kg"] = daily.runvol * daily[
            [f"sedcon_{i}" for i in range(1, 6)]
        ].sum(axis=1)
    rows.append(
        {
            "run": tag,
            "deck": label,
            "hill": hill,
            "days": years,
            "wall_s": wall,
            "cpu_s": round(user + system, 2),
            "max_kib": int(rss),
            "surface_m3": daily.surface_m3.sum(),
            "sediment_kg": daily.sediment_kg.sum(),
            "water_residual_m3": max(abs(float(m)) for _, _, _, m, _ in checks),
        }
    )
    return daily


changes = []
for hill in [350, 548]:
    a, b, c, d = [
        report("Blackwood rectangle", hill, f"{build}-{hill}", 16802)
        for build in ["parent", "merged", "merged2", "parent2"]
    ]
    assert a.equals(d) and b.equals(c)
    assert a.date.equals(b.date)
    for k in ("surface_m3", "lateral_m3", "bottom_drainage_m3", "sediment_kg"):
        j = np.abs(a[k] - b[k]).idxmax()
        changes.append(
            {
                "hill": hill,
                "quantity": k,
                "parent_total": a[k].sum(),
                "merged_total": b[k].sum(),
                "date": a.date[j],
                "julian": pd.Timestamp(a.date[j]).day_of_year,
                "parent_day": a[k][j],
                "merged_day": b[k][j],
            }
        )
report("Blackwood G2 HSB", 548, "blackwood", 16802)
report("Cedar HSB", 1, "cedar", 8766)
pd.DataFrame(rows).to_csv(root / "benchmark.csv", index=False)
pd.DataFrame(changes).to_csv(root / "changes.csv", index=False)

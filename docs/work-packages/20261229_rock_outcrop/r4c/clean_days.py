"""Quantify channel activity when every event supplies water without sediment."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATES = pd.date_range("1980-01-01", "2003-12-31")


def main(x, s, w):
    handoff = pd.read_csv(ROOT / "r4/results/handoff.csv.gz").set_index(["arm", "hill"])
    prior = pd.read_csv(ROOT / "r4a/results/inventory.csv").set_index(["arm", "hill"])
    output = []
    for a in ["A", "D0"]:
        hills = np.zeros(len(DATES), dtype=int)
        loaded = np.zeros(len(DATES), dtype=int)
        for h in range(1, 865):
            data = (x / a / str(h) / "terminal").read_bytes()
            assert (
                hashlib.sha256(data).hexdigest() == handoff.loc[(a, h), "terminal_sha"]
            )
            t = np.frombuffer(data, "<f8").reshape(len(DATES), 7)
            assert np.all(t[:, [0, 5]] >= 0)
            flags = np.fromfile(s / f"scan-{a}" / f"{h}.tags", "u1")
            wet = (flags & 1) != 0
            assert np.array_equal(wet, t[:, 0] >= 0.5e-9)
            assert np.array_equal((flags & 14) != 0, wet & (t[:, 5] > 0))
            ref = prior.loc[a, h]
            assert (
                wet.sum() == ref.events and (wet & (t[:, 5] == 0)).sum() == ref.zero
            ), (a, h)
            hills += wet
            loaded += (flags & 14) != 0
        folder = x / "network" / a / "main/output/interchange"
        reach = pd.read_parquet(
            folder / "sediment.channel.daily.parquet",
            columns=["year", "julian", "wepp_id", "bed_remobilization_kg"],
        )
        daily = reach.groupby(["year", "julian"])
        assert len(reach) == 371 * len(DATES) and (daily.wepp_id.nunique() == 371).all()
        remob = daily.bed_remobilization_kg.sum()
        assert list(remob.index) == list(
            zip(DATES.year, DATES.day_of_year, strict=True)
        )
        gauge = pd.read_parquet(
            folder / "gauge_interval.parquet", columns=["date", "sediment_kg"]
        )
        gauge["date"] = pd.to_datetime(gauge.date)
        byday = gauge.groupby("date")
        assert (byday.size() == 144).all()
        load = byday.sediment_kg.sum()
        assert load.index.equals(DATES)
        days = pd.DataFrame(
            {
                "arm": a,
                "date": DATES,
                "flowing_hills": hills,
                "remobilized_kg": remob.to_numpy(),
                "gauge_kg": load.to_numpy(),
            }
        )
        clean = days[(hills > 0) & (loaded == 0)]
        print(
            a,
            len(clean),
            clean.remobilized_kg.sum(),
            clean.gauge_kg.sum(),
            clean.nlargest(1, "gauge_kg").to_string(index=False),
        )
        for year, group in clean.groupby(clean.date.dt.year):
            top = group.loc[group.gauge_kg.idxmax()]
            output.append(
                {
                    "arm": a,
                    "year": year,
                    "days": len(group),
                    "remobilized_kg": group.remobilized_kg.sum(),
                    "gauge_kg": group.gauge_kg.sum(),
                    "peak_date": top.date.date(),
                    "peak_flowing_hills": top.flowing_hills,
                    "peak_remobilized_kg": top.remobilized_kg,
                    "peak_gauge_kg": top.gauge_kg,
                }
            )
    pd.DataFrame(output).to_csv(
        w / "results/clean_days.csv", index=False, float_format="%.12g"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

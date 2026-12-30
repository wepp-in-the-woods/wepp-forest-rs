"""Reconcile terminal water for the original R1 hills on every published project."""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from score import HERE, cases, columns, days, emit, x


def compare(inputs):
    r1 = HERE.parent / "r1/results"
    roster = pd.read_csv(r1 / "decks.csv").set_index("hill")
    windows = pd.read_csv(HERE.parent / "r0/results/events.csv")
    autumn = np.zeros(len(days), dtype=bool)
    for event in windows[windows.autumn].itertuples():
        autumn[days.slice_indexer(event.first, event.last)] = True
    assert autumn.sum() == 161
    years = days.year >= 1982
    areas = pd.read_csv(r1 / "histories_A.csv").set_index("hill").area_m2
    output = []
    for a in inputs:
        root = x / "network" / a / "output/interchange"
        original = (
            pd.read_csv(r1 / f"histories_{a}.csv").set_index("hill")
            if a in ["A", "B"]
            else None
        )
        for i, role in roster.role.items():
            t = pq.read_table(
                root / f"H{i}.recharge.parquet",
                columns=["date", *columns],
                use_threads=False,
            )
            np.testing.assert_array_equal(
                t["date"].to_numpy(), days.to_numpy(dtype="datetime64[D]")
            )
            data = np.column_stack([t[k].to_numpy() for k in columns])
            scale = 1000 / areas.at[i]
            annual = data[years].sum(axis=0)
            weeks = data[autumn].sum(axis=0)
            water = annual[[0, 1, 3]] * scale / 22
            if original is not None:
                expected = original.loc[
                    i, ["surface_annual", "lateral_annual", "recharge_annual"]
                ].to_numpy(dtype=float)
                np.testing.assert_allclose(water, expected, rtol=1e-9, atol=1e-9)
            output.append(
                {
                    "model": a,
                    "hill": i,
                    "role": role,
                    "area_m2": areas.at[i],
                    "surface_mm_yr": water[0],
                    "lateral_mm_yr": water[1],
                    "recharge_mm_yr": water[2],
                    "autumn_direct_mm": scale * (weeks[0] + weeks[1]),
                    "autumn_recharge_mm": scale * weeks[3],
                    "annual_t_ha": annual[4] / 1000 / (areas.at[i] / 10000) / 22,
                }
            )
    return pd.DataFrame(output)


if __name__ == "__main__":
    assert __debug__
    result = compare(cases)
    assert len(result) == 102 * len(cases)
    emit(result, "cohort.csv")

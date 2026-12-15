"""Reduce per-reach observations in deck order. Preserve both mass conversions."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True)
days = pd.date_range("1980", "1992-12-31", name="date")
focus = pd.Timestamp("1987-05-01")
names = [
    "year",
    "j",
    "element",
    "length_m",
    "width_m",
    "slope",
    "opening_m3",
    "surface_m3",
    "lateral_m3",
    "base_m3",
    "local_m3",
    "loss_m3",
    "upstream_m3",
    "volume_m3",
    "peak_cms",
    "closing_m3",
    "delta_m3",
    "hills_kg",
    "inlet_kg",
    "detached_kg",
    "deposited_kg",
    "export_kg",
    "sent_kg",
    "before_ft",
    "after_ft",
    "max_shear_psf",
]
decks = work / "trace"
reaches = []
for pa in (19, 10):
    deck = decks / f"t{pa}"
    for file in ("water_events.csv", "chan.out", "chanwb.out"):
        assert (deck / "routed" / file).read_bytes() == (
            work / "rust" / deck.name / "routed" / file
        ).read_bytes()
    topology = np.loadtxt(deck / "runs/pw0.str", skiprows=1, dtype=int)[:, 4:7]
    assert np.array_equal(np.sort(topology[topology > 0]), np.arange(587, 892))
    total = []
    previous = None
    for chunk in pd.read_csv(
        deck / "log", names=names, chunksize=306 * 100, float_precision="round_trip"
    ):
        # Each routing day joins all threads. Emission order within a day varies.
        chunk = chunk.sort_values(["year", "j", "element"])
        assert np.isfinite(chunk.values).all()

        def grid(col, chunk=chunk):
            return chunk[col].to_numpy().reshape(-1, 306)

        index = days[len(total) * 100 : len(total) * 100 + len(chunk) // 306]
        assert (grid("element") == np.arange(587, 893)).all()
        assert (grid("year") == index.year.to_numpy()[:, None]).all()
        assert (grid("j") == index.dayofyear.to_numpy()[:, None]).all()
        for field in (
            "hills_kg",
            "detached_kg",
            "deposited_kg",
            "inlet_kg",
            "export_kg",
            "sent_kg",
        ):
            assert grid(field).min() >= 0, field
        if previous is not None:
            assert np.array_equal(previous, grid("before_ft")[0])
        assert np.array_equal(grid("after_ft")[:-1], grid("before_ft")[1:])
        previous = grid("after_ft")[-1]
        supply = grid("hills_kg").astype(float)
        for col in topology.T:
            supply[:, col > 0] += grid("sent_kg")[:, col[col > 0] - 587]
        # Each source and each class is summed in a different order in Rust.
        np.testing.assert_allclose(
            supply, grid("inlet_kg"), rtol=32 * np.finfo(float).eps, atol=0
        )
        z = pd.DataFrame(index=index)
        for field in (
            "opening_m3",
            "surface_m3",
            "lateral_m3",
            "base_m3",
            "local_m3",
            "loss_m3",
            "closing_m3",
            "delta_m3",
            "hills_kg",
            "detached_kg",
            "deposited_kg",
        ):
            z[field] = grid(field).sum(axis=1)
        z["outlet_m3"] = grid("volume_m3")[:, -1]
        z["outlet_kg"] = grid("export_kg")[:, -1]
        z["min_before_ft"] = grid("before_ft").min(axis=1)
        z["min_after_ft"] = grid("after_ft").min(axis=1)
        z["above_critical"] = (grid("max_shear_psf") > pa * 0.021).sum(axis=1)
        z["detaching"] = (grid("detached_kg") > 0).sum(axis=1)
        z["depositing"] = (grid("deposited_kg") > 0).sum(axis=1)
        z["residual_kg"] = z.outlet_kg - z.hills_kg - z.detached_kg + z.deposited_kg
        z["handoff_kg"] = (grid("sent_kg")[:, :-1] - grid("export_kg")[:, :-1]).sum(
            axis=1
        )
        if focus in index:
            sample = chunk[
                (chunk.year == focus.year) & (chunk.j == focus.dayofyear)
            ].copy()
            sample.insert(0, "pa", pa)
            sample["net_kg"] = sample.detached_kg - sample.deposited_kg
            sample["above_critical"] = sample.max_shear_psf > pa * 0.021
            sample[["parent1", "parent2", "parent3"]] = topology
            reaches.append(sample)
        total.append(z)
    daily = pd.concat(total)
    assert daily.index.equals(days)
    daily.to_csv(out / f"budget{pa}.csv", float_format="%.12g")
    print(
        pa,
        daily.loc[focus].round(5).to_dict(),
        "max abs residual (kg)",
        daily.residual_kg.abs().max(),
    )
pd.concat(reaches).to_csv(out / "reaches.csv", float_format="%.12g", index=False)

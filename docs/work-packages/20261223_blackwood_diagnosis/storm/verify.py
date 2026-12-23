"""Read only completed branches. Check the unmodified branch against each full pass."""

import csv
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from schedule import events, here, old

sys.path.insert(0, str(old / "enhanced"))
import measure

measure.EVENTS = {k: date.fromisoformat(dt) for k, dt in events.items()}
dates = {k: list(measure.days(dt))[3:] for k, dt in measure.EVENTS.items()}
fields = [
    "area_m2",
    "alpha_source",
    "alpha_applied",
    "precip_mm",
    "liquid_m3",
    "net_m3",
    "excess_m3",
    "entry_m3",
    "reinfiltration_m3",
    "capture_m3",
    "returns_m3",
    "mobile_open_m3",
    "retained_open_m3",
    "transit_open_m3",
    "mobile_close_m3",
    "retained_close_m3",
    "transit_close_m3",
    "soil_open_m3",
    "soil_close_m3",
    "intake_m3",
    "outlet_m3",
    "lat_in_m3",
    "lat_out_m3",
    "deep_m3",
    "tile_m3",
    "soil_et_m3",
    "swe_close_m3",
    "ks_m_s",
    "depression_m",
    "slope",
]
fields.extend(f"release_{i:02d}" for i in range(24))
hashes = {
    int(r["hill"]): r["hbp_sha256"]
    for r in csv.DictReader(
        (here.parent / "lateral/availability/passes-P25.csv").open()
    )
}


def read(folder, archive, h):
    f = archive / f"output/H{h}.hbp"
    assert hashlib.sha256(f.read_bytes()).hexdigest() == hashes[h]
    baseline = {(y, j): p for y, j, p in measure.control(f)}
    count = int((archive / f"runs/p{h}.slp").read_text().splitlines()[1])
    trace = (folder / "trace").read_text().splitlines()
    assert sum(l.startswith("BRANCH") for l in trace) == 10
    planes = {}
    for line in trace:
        if line.startswith("PLANE,"):
            _, m, y, j, i, *nums = line.split(",")
            key = tuple(map(int, [m, y, j, i]))
            assert key not in planes and len(nums) == len(fields)
            planes[key] = list(map(float, nums))
    assert len(planes) == count * 5 * 4 * 3
    water = np.zeros((5, 3, 4, 146), np.float32)
    values = np.zeros((5, 3, 4, count, len(fields)))
    for e, (key, days) in enumerate(dates.items()):
        for m in range(3):
            for offset, (y, j) in enumerate(days):
                raw = (folder / f"{key}_{m + 1}_{offset}.bin").read_bytes()
                if m == 0:
                    assert raw == baseline[y, j], (h, y, j, "control mismatch")
                rates, lat, base = measure.payload(raw, y, j)
                water[e, m, offset, :144] = rates
                water[e, m, offset, 144:] = lat, base
                for i in range(count):
                    values[e, m, offset, i, :] = planes[m + 1, y, j, i + 1]
    assert np.isfinite(values).all() and np.isfinite(water).all() and water.min() >= 0.0
    assert (values[..., 1] == values[..., 2]).all()
    for field in ["area_m2", "precip_mm"]:
        assert np.all(np.ptp(values[..., fields.index(field)], axis=1) == 0), (h, field)
    for field in [
        "soil_open_m3",
        "mobile_open_m3",
        "retained_open_m3",
        "transit_open_m3",
    ]:
        assert np.all(np.ptp(values[:, :, 0, :, fields.index(field)], axis=1) == 0), (
            h,
            field,
        )
    values[..., 3] *= values[..., 0] * 0.001
    return water, values.sum(axis=3), count


def collect(w, archive):
    def load(h):
        return read(w / "work" / str(h), archive, h)

    with ThreadPoolExecutor(max_workers=6) as pool:
        water, totals, counts = zip(*pool.map(load, range(1, 602)))
    assert sum(counts) == 2335
    amounts = np.zeros((602, 5, 3, 4, 146), np.float32)
    amounts[1:] = water
    np.save(w / "hill.npy", amounts)
    columns = fields.copy()
    columns[3] = "precip_m3"
    table = pd.DataFrame(
        np.sum(totals, axis=0).reshape(-1, len(fields)), columns=columns
    )
    # Internal OFE discharges would count water again at every boundary.
    table = table[
        [
            "area_m2",
            "precip_m3",
            "liquid_m3",
            "net_m3",
            "entry_m3",
            "reinfiltration_m3",
            "soil_open_m3",
            "soil_close_m3",
            "deep_m3",
            "soil_et_m3",
            "swe_close_m3",
        ]
    ]
    table.index = pd.MultiIndex.from_product(
        [events, ["generated", "uniform", "station"], range(4)],
        names=["event", "schedule", "offset"],
    )
    table["surface_m3"] = (
        amounts[..., :144].astype(float).sum(axis=(0, 4)).flatten() * 600
    )
    table["lateral_tile_m3"] = amounts[..., 144].astype(float).sum(axis=0).flatten()
    table["base_m3"] = amounts[..., 145].astype(float).sum(axis=0).flatten()
    table.to_csv(w / "hills.csv", float_format="%.12g")
    print(
        "Verified 12,020 original payloads, 36,060 total payloads and 140,100 OFE days."
    )


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))

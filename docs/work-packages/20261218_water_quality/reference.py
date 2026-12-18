"""Read-only arithmetic check on the three retained ADR-0163 examples."""

from collections import defaultdict
from math import fsum
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path("/home/workdir/wq-output-evidence")


def annual(folder, hill, year, last, expected):
    series = defaultdict(list)
    keys = "runoff_n sediment_n vertical_n runoff_p sediment_mineral_p sediment_organic_p vertical_p"
    fields = "wepp_id date ofe_id soil_layer ofe_length ofe_width " + keys
    table = pq.read_table(ROOT / folder / "H.wq.daily.parquet", columns=fields.split())
    for r in table.to_pylist():
        if r["wepp_id"] != hill or r["date"].year != year:
            continue
        layer = r["soil_layer"]
        if layer in (1, last):
            area = r["ofe_length"] * r["ofe_width"]
            if layer == 1:
                r["sediment_mineral_p"] += r["sediment_organic_p"]
                series["area"].append(area)
                for k in ("runoff_n", "sediment_n", "runoff_p", "sediment_mineral_p"):
                    series[k].append(area * r[k])
            else:
                for k in ("vertical_n", "vertical_p"):
                    series[k].append(area * r[k])
    days = 366 if year == 2000 else 365
    assert len(series["area"]) == (3 if hill == 11 else 1) * days
    area = fsum(series["area"]) / days
    for k, target in zip(keys.replace("sediment_organic_p ", "").split(), expected, strict=True):
        flux = fsum(series[k]) / area
        if target is not None:
            assert abs(flux - target) < 1e-9, (k, flux, target)
        print(folder, year, "sediment_p" if k == "sediment_mineral_p" else k, flux)


if __name__ == "__main__":
    for case, values in [
        (221, [0.029, 0.294, 0.028, 0.044, 0.183, 0]),
        (222, [0.031, 0.298, 0.011, 0.044, 0.184, 0]),
    ]:
        annual(
            f"project/_pups/omni/scenarios/agriculture_{case}/wepp/output/interchange", 1, 2009, 10, values
        )
    annual("layouts-final/multi/wepp/output", 11, 2000, 3, [None, None, 0.06766666666666667, None, None, 0])

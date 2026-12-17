"""Independent daily process diagnostics from each of 586 single-OFE hills."""

import io
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

days = pd.date_range("1980-01-01", "1992-12-31", name="date")

env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}

columns = [
    "precipitation_mm",
    "runoff_mm",
    "snow_water_mm",
    "lateral_flow_mm",
    "soil_water_total_mm",
    "liquid_input_mm",
    "transpiration_mm",
    "evaporation_mm",
    "deep_percolation_mm",
]


def hills(root):
    runs = root / "runs"

    def hill(i):
        lines = (runs / f"p{i}.slp").read_text().splitlines()
        assert int(lines[1]) == 1
        area = float(lines[2].split()[1]) * float(lines[3].split()[1])
        raw = subprocess.check_output(
            [
                root.parents[2] / root.name.split("-")[0],
                "run",
                f"p{i}.run.toml",
                "--output",
                "daily",
            ],
            cwd=runs,
            env=env,
            stderr=subprocess.PIPE,
        )
        table = pd.read_csv(io.BytesIO(raw))
        assert table.ofe.eq(1).all()
        assert np.array_equal(table.simulation_year, days.year - 1979)
        assert np.array_equal(table.julian_day, days.dayofyear)
        values = table[columns].to_numpy()
        assert np.isfinite(values).all()
        return area, area * values

    total = 0.0
    sums = np.zeros((len(days), len(columns)))
    with ThreadPoolExecutor(4) as ex:
        for area, values in ex.map(hill, range(1, 587)):
            total += area
            sums += values
    print(root.name, total, flush=True)
    frame = pd.DataFrame(sums / total, index=days, columns=columns)
    frame.to_csv(root / "hills.csv", float_format="%.12g")


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        hills(Path(folder).absolute())

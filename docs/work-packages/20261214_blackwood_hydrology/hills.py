"""Independent daily process diagnostics from each of 586 single-OFE hills."""

import io
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from score_flow import days
from simulate import run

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
            [run.RUST, "run", f"p{i}.run", "--output", "daily"], cwd=runs, env=run.ENV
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
    with ThreadPoolExecutor(8) as ex:
        for area, values in ex.map(hill, run.HILLS):
            total += area
            sums += values
    print(root.name, total, flush=True)
    frame = pd.DataFrame(sums / total, index=days, columns=columns)
    frame.to_csv(root / "hills.csv", float_format="%.12g")


if __name__ == "__main__":
    for folder in sys.argv[1:]:
        hills(Path(folder).resolve())

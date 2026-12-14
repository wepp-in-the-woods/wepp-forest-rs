"""Compare completed hillside passes before channel routing. Never route a partial network."""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run import ENV, HILLS, RUST
from score import DAYS


def extract(work):
    native = work / "reference"
    missing = [h for h in HILLS if not (native / f"output/H{h}.hbp").stat().st_size]
    assert missing == [296]
    view = work / "compare"
    (view / "runs").mkdir(parents=True)
    os.symlink(native / "output", view / "output")
    shutil.copyfile(native / "runs/pw0.run", view / "runs/pw0.run")
    # Remove only the missing hillslope from the boundary reader's left/right/top list.
    lines = (native / "runs/pw0.str").read_text().splitlines()
    changed = 0
    for j in range(1, len(lines)):
        row = lines[j].split()
        if "296" in row[1:4]:
            row[row.index("296")] = "0"
            lines[j] = " ".join(row)
            changed += 1
    assert changed == 1
    (view / "runs/pw0.str").write_text("\n".join(lines) + "\n")

    def collect(name):
        with (work / f"{name}.csv").open("wb") as out:
            subprocess.run(
                [
                    RUST,
                    "pass-boundary",
                    work / name / "runs/pw0.run",
                    "--forest-sources",
                ],
                stdout=out,
                env=ENV,
                check=True,
            )

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(collect, ("control", "compare")))


def compare(work):
    keys = ["year", "day", "element", "hill"]
    cols = ["surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg"]
    values = []
    for name in ("compare", "control"):
        frame = pd.read_csv(work / f"{name}.csv")
        if name == "control":
            assert (frame.hill == 296).sum() == len(DAYS)
            frame = frame[frame.hill != 296]
        assert len(frame) == 863 * len(DAYS)
        assert set(frame.hill) == set(HILLS) - {296}
        assert np.array_equal(frame.year, np.tile(DAYS.year, 863))
        assert np.array_equal(frame.day, np.tile(DAYS.dayofyear, 863))
        assert np.ptp(frame.hill.to_numpy().reshape(863, -1), axis=1).max() == 0
        if name == "compare":
            ids = frame[keys].to_numpy()
        else:
            assert np.array_equal(frame[keys].to_numpy(), ids)
        values.append(frame[cols].to_numpy())
        del frame
    surface = (values[0][:, 0] > 0) != (values[1][:, 0] > 0)
    differing = pd.DataFrame(ids[surface], columns=keys)
    differing["forest_m3"] = values[0][surface, 0]
    differing["rust_m3"] = values[1][surface, 0]
    differing.sort_values(["year", "day", "hill"]).to_csv(
        work / "pass_mismatches.csv", index=False, float_format="%.12g"
    )
    rows = []
    for j, col in enumerate(cols):
        left, right = [v[:, j] for v in values]
        delta = right - left
        i = np.argmax(abs(delta))
        rows.append(
            dict(
                quantity=col,
                n=len(left),
                forest=left.sum(),
                rust=right.sum(),
                bias_pct=100 * delta.sum() / left.sum(),
                abs_daily_pct=100 * abs(delta).sum() / left.sum(),
                **dict(zip(keys, ids[i])),
                forest_worst=left[i],
                rust_worst=right[i],
                delta_worst=delta[i],
            )
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if "--extract" in sys.argv:
        extract(work)
    rows = compare(work)
    print(rows.to_string(index=False))
    rows.to_csv(work / "boundary.csv", index=False, float_format="%.12g")

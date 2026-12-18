"""Replay and audit the Grand Lake cell-limit experiments from the repository root."""
import argparse
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

from check import daily_tables, differences
from replay import stage


def run(root, case, step):
    name = f"{case}-{step}"
    deck = stage(root / "inputs" / name, case if case in ("two", "midnight") else "edge")
    if case == "long":
        slope = deck / "pw0.slp"
        assert slope.read_text().count("2 894.0") == 1
        slope.write_text(slope.read_text().replace("2 894.0", "2 1788.0"))
    hill = deck / "p1.run.toml"
    if case.isdigit():
        hill.write_text(hill.read_text().replace("start_s = 540", f"start_s = {case}"))
    channel = deck / "pw0.run.toml"
    channel.write_text("".join(line for line in channel.read_text().splitlines(True)
                               if not line.startswith("steps =")))
    with channel.open("a") as runfile:
        runfile.write(f'\n[short_storm]\nseconds = {step}\ncheck_spacing = true\n'
                      f'output = "../../../../{name}"\n')
    subprocess.run([sys.executable, "-B", "tools/short_storm.py", channel, hill], check=True)


def history(folder):
    summary, data, ebe = daily_tables(folder)
    assert list(summary.index) == [(1, i) for i in range(1, 366)]
    water = pd.read_parquet(folder / "watershed/interchange/chanwb.parquet")
    water = water.set_index(["year", "julian"])
    assert water.index.equals(data.index)
    np.testing.assert_array_equal(water["Outflow (m^3)"], ebe.runoff_volume)
    data["peak_m3_s"] = ebe.peak_runoff.astype(float)
    data["volume_m3"] = ebe.runoff_volume.astype(float)
    data["loss_m3"] = water["Loss (m^3)"].astype(float)
    data["balance_m3"] = water["Balance (m^3)"].astype(float)
    data["storage_change_m3"] = np.diff(summary.storage_m3, prepend=0.)
    return data


def audit(root, case, step):
    path = root / f"{case}-{step}"
    a, b = (history(path / f"{step}{suffix}") for suffix in ("", "-double"))
    np.testing.assert_array_equal(a.hills_kg, b.hills_kg)
    return differences(path.name, a, b)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    root = args.root
    rows = []
    cases = [(name, 10) for name in ("420", "480", "540", "midnight", "two", "long")]
    for case, step in cases + [("two", 5)]:
        if not args.audit_only:
            run(root, case, step)
        rows.extend(audit(root, case, step))
    columns = "case quantity year julian standard double change period_standard period_double".split()
    pd.DataFrame(rows, columns=columns).to_csv(root / "balances.csv", index=False, float_format="%.12g")

"""Separate the beta input count check (H055) from the low bed values (N001)."""

import csv
import datetime as dt
import math
import shutil
import sys
from pathlib import Path

from basins import HASHES, checksum, execute
from routing import save


def case(original, variant):
    lines = original.splitlines()
    assert lines[0] == "7778" and lines[-1] == "1 10000.0 0.01"
    if variant.startswith("k_"):
        lines[-1] = "1 10000.0 " + variant[2:]
    else:
        count = int(variant)
        original_layer = lines[-2].split()
        assert float(original_layer[0]) == 1600 and float(lines[-3].split()[0]) == 1040
        lines[-6] = lines[-6].replace("\t 4\t", f"\t {count}\t")
        assert f"\t {count}\t" in lines[-6]
        # Divide the last horizon into identical pieces. No change to the bottom or properties.
        lines[-2:-1] = [
            " ".join([str(round(1040 + 560 * i / (count - 3))), *original_layer[1:]])
            for i in range(1, count - 2)
        ]
    return "\n".join(lines) + "\n"


def study(work, bin_dir, dest):
    for prog in ["beta_hill", "rust"]:
        assert checksum(bin_dir / prog) == HASHES[prog]
    dest.mkdir()
    summary = []
    baseline = {}
    day_one = {}
    for name in [
        "4",
        "22",
        "23",
        "24",
        "k_0.00000036",
        "k_0.000005",
        "k_0.00001",
        "k_0.00002",
    ]:
        for program in ["beta", "rust"]:
            folder = dest / name / program
            runs = folder / "runs"
            shutil.copytree(
                work / "agriculture/alfalfa-with-cuttings" / program / "runs", runs
            )
            (folder / "output").mkdir()
            sol = runs / "p2.sol"
            sol.write_text(case(sol.read_text(), name))
            if program == "beta":
                code = execute(
                    bin_dir / "beta_hill", [], runs, folder / "log", runs / "p2.run"
                )
                if code or "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in (
                    folder / "log"
                ).read_text(errors="replace"):
                    assert (
                        name == "24"
                        and code != 0
                        and "SOIL INPUT HORIZON COUNT INVALID"
                        in (folder / "log").read_text()
                    )
                    summary.append(
                        {
                            "case": name,
                            "program": program,
                            "result": "rejected above 23 horizons",
                            "days": 0,
                        }
                    )
                    continue
                rows = [
                    s.split()
                    for s in (folder / "output/H2.wat.dat").read_text().splitlines()
                    if s.split() and s.split()[0].isdigit()
                ]
                seep = [float(r[9]) for r in rows]
            else:
                code = execute(
                    bin_dir / "rust",
                    ["run", "p2.run.toml"],
                    runs,
                    folder / "log",
                    target=folder / "daily.csv",
                )
                assert code == 0
                with (folder / "daily.csv").open() as f:
                    seep = [float(r["deep_percolation_mm"]) for r in csv.DictReader(f)]
            first = dt.date(1, 1, 1)
            assert len(seep) == (dt.date(6, 1, 1) - first).days
            assert all(math.isfinite(v) and v >= 0 for v in seep)
            if name == "4":
                baseline[program] = seep
            if name.startswith("k_"):
                day_one[program, name] = seep[0]
            ref = baseline[program]
            p = max(range(len(seep)), key=lambda i: abs(seep[i] - ref[i]))
            summary.append(
                {
                    "case": name,
                    "program": program,
                    "result": "complete",
                    "days": len(seep),
                    "day1_deep_mm": seep[0],
                    "total_deep_mm": math.fsum(seep),
                    "max_gap_date": first + dt.timedelta(days=p),
                    "reference_deep_mm": ref[p],
                    "trial_deep_mm": seep[p],
                    "max_abs_mm": abs(seep[p] - ref[p]),
                }
            )
    for prog in baseline:
        assert (
            day_one[prog, "k_0.00000036"]
            < day_one[prog, "k_0.000005"]
            < day_one[prog, "k_0.00001"]
            < day_one[prog, "k_0.00002"]
        )
    save(dest / "soil.csv", summary)


if __name__ == "__main__":
    study(*(Path(k).resolve() for k in sys.argv[1:]))

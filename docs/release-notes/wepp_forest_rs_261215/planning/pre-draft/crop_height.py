"""Exercise the nonpositive crop-height rule of H036 on the release executables."""

import csv
import math
import shutil
import sys
from pathlib import Path

from basins import HASHES, checksum, execute
from routing import save


def run(panel, binaries, scratch):
    src = panel / "agriculture/barley-conventional-tillage-palouse"
    for name in ["beta_hill", "rust"]:
        assert checksum(binaries / name) == HASHES[name]
    scratch.mkdir()
    out = []
    for height in ["1.00000", "0.00000", "-1.00000"]:
        for program in ["beta", "rust"]:
            dest = scratch / height / program
            runs = dest / "runs"
            shutil.copytree(src / program / "runs", runs)
            (dest / "output").mkdir()
            man = runs / "p2.man"
            lines = man.read_text().splitlines()
            assert lines[23].split()[-2:] == ["0.42000", "1.00000"]
            lines[23] = lines[23].rsplit(" ", 1)[0] + " " + height
            man.write_text("\n".join(lines) + "\n")
            if program == "beta":
                code = execute(
                    binaries / "beta_hill", [], runs, dest / "log", runs / "p2.run"
                )
                complete = "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in (
                    dest / "log"
                ).read_text(errors="replace")
                report = dest / "output/H2.wat.dat"
                dated = (
                    [
                        l.split()
                        for l in report.read_text().splitlines()
                        if l.split() and l.split()[0].isdigit()
                    ]
                    if report.exists()
                    else []
                )
            else:
                code = execute(
                    binaries / "rust",
                    ["run", "p2.run.toml"],
                    runs,
                    dest / "log",
                    target=dest / "daily.csv",
                )
                with (dest / "daily.csv").open() as f:
                    dated = list(csv.DictReader(f))
                complete = code == 0 and len(dated) == 365
            if height == "1.00000":
                assert complete and len(dated) == 365
            elif program == "beta":
                assert (
                    not complete
                    and "INVALID PLANT PARAMETER" in (dest / "log").read_text()
                )
            elif height == "0.00000":
                assert complete
            else:
                assert (
                    code
                    and len(dated) == 346
                    and "negative_cover" in (dest / "log").read_text()
                )
            runoff = {}
            if complete:
                if program == "beta":
                    runoff = {int(row[1]): float(row[5]) for row in dated}
                else:
                    runoff = {
                        int(row["julian_day"]): float(row["runoff_mm"]) for row in dated
                    }
                assert list(runoff) == list(range(1, 366))
            out.append(
                {
                    "height_m": height,
                    "program": program,
                    "exit_code": code,
                    "days_written": len(dated),
                    "completed": complete,
                    "annual_runoff_mm": math.fsum(runoff.values()) if complete else "",
                    "day349_runoff_mm": runoff.get(349, ""),
                }
            )
    save(scratch / "crop_height.csv", out)


if __name__ == "__main__":
    run(*(Path(k).resolve() for k in sys.argv[1:]))

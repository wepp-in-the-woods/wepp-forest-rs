"""Replay the three Hill 106 cases with the two archived WEPPpy releases."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare import forest_fixture, write
from replay import ENV

RELEASES = {
    "wepp_260803": "4a5158e224c175ac06c760f1006cc19f7691a9bd28911d94788af2622ba178a5",
    "wepp_261010": "1dd1ca75cf53f9a0606cf5a598312d4e680e161df631156360d4a20dbcb6f17e",
}
CASES = ("baseline", "dense-canopy", "lower-ground-cover")
DAY = "1986-02-15"


def run(binary, source, root):
    runs = root / "runs"
    shutil.copytree(source, runs)
    (root / "output").mkdir()
    with (runs / "p106.run").open("rb") as deck:
        log = subprocess.check_output(
            [binary], cwd=runs, env=ENV, stdin=deck, stderr=subprocess.STDOUT
        )
    (root / "run.log").write_bytes(log)
    assert b"HILLSLOPE SIMULATION SUCCESSFULLY" in log
    daily = forest_fixture(root)
    return {
        "case": root.name,
        "release": binary.name,
        "date": DAY,
        **daily.loc[DAY].to_dict(),
        "days": len(daily),
        "total_runoff_mm": daily.runoff_mm.sum(),
        "total_sed_leave_kg_m": daily.sed_leave_kg_m.sum(),
        "max_peak_mm_h": daily.peak_mm_h.max(),
        "max_peak_date": daily.peak_mm_h.idxmax().date(),
    }


if __name__ == "__main__":
    bins, work = [Path(arg).resolve() for arg in sys.argv[1:]]
    for name, digest in RELEASES.items():
        assert hashlib.sha256((bins / name).read_bytes()).hexdigest() == digest
    with ThreadPoolExecutor(6) as pool:
        jobs = [
            pool.submit(
                run,
                bins / name,
                work / "fixtures" / case / "runs",
                work / "historical" / name / case,
            )
            for case in CASES
            for name in RELEASES
        ]
        write(work, "historical.csv", [job.result() for job in jobs])

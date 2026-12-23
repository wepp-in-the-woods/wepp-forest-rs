"""Exercise the production harvest view on the cut alfalfa history."""

import csv
import subprocess
import sys
from pathlib import Path

from bench import prepare
from convert_run import stage_control


def main():
    work = Path(sys.argv[1]).resolve()
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "mode",
            "ofe",
            "simulation_year",
            "julian_day",
            "crop_type",
            "operation",
            "harvested_kg_m2",
        ]
    )
    for mode in [
        "trial",
        "mesh-1",
        "mesh-2",
        "mesh-5",
        "mesh-10",
        "mesh-20",
        "sparse-20",
    ]:
        dest = work / "harvest" / mode
        cmd, path, env = prepare(work, dest, 1, mode, daily=True)
        cmd[-1] = stage_control(path, csv_view="harvest")
        with (dest / "log").open("w") as log:
            run = subprocess.run(
                cmd,
                env=env,
                cwd=path.parent,
                stdout=subprocess.PIPE,
                stderr=log,
                text=True,
                check=True,
            )
        events = list(csv.reader(run.stdout.splitlines()))[1:]
        assert events
        if mode == "trial":
            reference = events
        assert [r[:-1] for r in events] == [r[:-1] for r in reference]
        if mode == "mesh-20":
            coarse = events
        if mode == "sparse-20":
            assert events == coarse
        out.writerows([mode, *r] for r in events)


if __name__ == "__main__":
    main()

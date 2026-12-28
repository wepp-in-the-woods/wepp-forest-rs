"""Count first-hour D6 face eligibility on the original OFEs."""

import csv
import subprocess
import sys
from pathlib import Path

from build_speed import BIN, REFERENCE
from run_speed import archive, panel


def probe(root):
    rows = []
    for b, h in panel():
        src = archive(b, h)
        home = root / "probe" / b / str(h)
        home.mkdir(parents=True)
        (home / "runs").symlink_to(src / "runs")
        for key in ("sync", "trial", "study-arm", "inflow"):
            (home / key).write_bytes((src / key).read_bytes())
        (home / "probe").touch()
        with (home / "err").open("xb") as log:
            subprocess.run(
                [
                    REFERENCE / BIN,
                    "hillslopes",
                    home / "hills" / str(h),
                    home / "runs" / f"p{h}.run.toml",
                    "--threads",
                    "1",
                ],
                cwd=home,
                stdout=subprocess.DEVNULL,
                stderr=log,
                check=True,
            )
        rates = [
            s.split(",")
            for s in (home / "err").read_text().splitlines()
            if s.startswith("RATE,")
        ]
        assert rates and all(
            (s[5] == "true") == (float(s[3]) <= 0.5 and s[4] == "true") for s in rates
        )
        rows.append(
            [
                b,
                h,
                len({s[1] for s in rates}),
                len(rates),
                sum(s[5] == "true" for s in rates),
                max(float(s[3]) for s in rates),
            ]
        )
    with (root / "opening.csv").open("x") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["basin", "hill", "columns", "layer_positions", "eligible", "max_k_dt"]
        )
        writer.writerows(sorted(rows))


if __name__ == "__main__":
    probe(Path(sys.argv[1]).resolve())

"""Use the preceding matched-water sweep and native-clock comparison."""

import csv
import shutil
import subprocess
import sys
from pathlib import Path

from build_release import OLD

sys.path.insert(0, str(OLD))
import sweep

RULES = ["Passive", "Retain", "Instant", "Finite", "Class"]
EXTRA = [
    (1641, loss, seq, 128, 0.375, erosion, "plane")
    for loss in ("both", "pond")
    for seq in ("clear0", "clear", "clear8")
    for erosion in ("on", "off")
]
CONFIGS = [*sweep.matrix(), *EXTRA]
# Both modules take the old experiment design from the sweep module.
sweep.RULES = RULES
sweep.matrix = lambda: iter(CONFIGS)
import collect


def run(root):
    lab = root / "lab"
    subprocess.run(
        [
            lab / "target/release/waves",
            "1641",
            "pond",
            "short",
            "256",
            "0.375",
            "1",
            "on",
            "unit",
        ],
        cwd=lab,
        check=True,
    )
    sweep.run(root)


def gather(root):
    collect.collect(root)
    dst = root / "results"
    shutil.copy(root / "lab/controls.csv", dst)
    ref = next(
        r
        for r in sweep.read(OLD / "peaks.csv")
        if [r[k] for k in ["id", "loss", "n", "c", "erosion", "rule", "phase"]]
        == ["925", "deep", "128", "0.375", "on", "Rewet", "tail"]
    )
    with (dst / "restart.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        for er in ("on", "off"):
            rows = sweep.read(root / f"925-deep-short-128-0.375-{er}-plane/restart.csv")
            if er == "on":
                w.writerow(["erosion", *rows[0]])
            for r in rows:
                if r["time_s"] == ref["peak_s"]:
                    assert r["water_m3"] == ref["water_m3"]
                    w.writerow([er, *r.values()])

    # The previous harness compares export and settling. Apply the same
    # nested sampling to the cumulative release at every accepted step.
    def gross(case):
        with (root / "-".join(map(str, case)) / "gross.csv").open() as stream:
            next(stream)
            return [list(map(float, row)) for row in csv.reader(stream)]

    with (dst / "gross.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "axis",
                "erosion",
                "n",
                "c",
                "next_n",
                "next_c",
                "rule",
                "max_gap_kg",
                "at_s",
                "end_delta_kg",
            ]
        )
        for axis, a, b in collect.comparisons():
            coarse, fine = gross(a), gross(b)
            stride = len(fine) // len(coarse)
            assert len(coarse) * stride == len(fine)
            assert all(
                x[0] == y[0]
                for x, y in zip(coarse, fine[stride - 1 :: stride], strict=True)
            )
            for j, rule in enumerate(RULES[2:], 3):
                gap, when = max(
                    (
                        (
                            abs(
                                row[j]
                                - (coarse[i // stride - 1][j] if i >= stride else 0.0)
                            ),
                            row[0],
                        )
                        for i, row in enumerate(fine, 1)
                    ),
                    key=lambda z: z[0],
                )
                w.writerow(
                    [
                        axis,
                        a[5],
                        *a[3:5],
                        *b[3:5],
                        rule,
                        gap,
                        when,
                        fine[-1][j] - coarse[-1][j],
                    ]
                )


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    run(root)
    gather(root)

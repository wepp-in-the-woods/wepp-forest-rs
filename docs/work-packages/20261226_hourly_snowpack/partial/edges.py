"""Use uniform V7778 material at shallow, partial, exact and capped depths."""

import csv
import subprocess
import sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

here = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve()
dest = work / "edges"
dest.mkdir()
results = []
for row in csv.DictReader((here.parent / "storage/depth-cases.csv").open()):
    z = int(row["retained_mm"])
    home = dest / str(z)
    home.mkdir()
    (home / "study-arm").write_text("partial")
    for path in (work / "cedar/S-partial/runs").iterdir():
        if path.name in [
            "p1.man",
            "p1.slp",
            "p1.cli",
            "frost.txt",
            "gwcoeff.txt",
            "pmetpara.txt",
        ]:
            (home / path.name).symlink_to(path)
    cfg = (work / "cedar/S-partial/runs/p1.run.toml").read_text()
    (home / "p1.run.toml").write_text(cfg.replace("years = 24", "years = 1"))
    breaks = [200, z] if z > 200 else [z]
    (home / "p1.sol").write_text(
        "7778\nAny comments:\n1 1\n"
        + f"'Probe' 'L' {len(breaks)} .16 .75 400000 .002 3\n"
        + "".join(f"{bottom} 1.2 30 10 .25 .1 40 20 3 10 20\n" for bottom in breaks)
        + "1 10000 .01\n"
    )
    with (home / "log").open("x") as out, (home / "err").open("x") as err:
        run = subprocess.run(
            [
                work / "model/target/release/wepp-forest-rs",
                "hillslopes",
                home / "hill",
                home / "p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            check=False,
            stdout=out,
            stderr=err,
        )
    if run.returncode:
        print(z, (home / "err").read_text()[-345:], flush=True)
        continue
    cells = np.array(
        [
            [float(v) for v in line.split(",")[3:]]
            for line in (home / "err").read_text().splitlines()
            if line.startswith("CELL,")
        ]
    )
    depth = min(1800, z)
    observed = (
        pq.ParquetFile(home / "hill/interchange/H.wat.parquet")
        .read(columns=["ProfileDepth"])
        .column(0)
        .to_numpy()
    )
    assert len(observed) == 366
    np.testing.assert_allclose(observed, depth, atol=0.001, rtol=0)
    np.testing.assert_allclose(
        cells[:, 1:3] * 3.6e6, np.tile([30, 300], (len(cells), 1)), rtol=3e-6
    )
    assert np.isclose(
        cells[-1, 0] * 1000, depth / 2 if depth <= 200 else depth % 200 or 200
    )
    results.append(
        {
            **row,
            "partial_mm": round(observed[0]),
            "bottom_layer_mm": round(1000 * cells[-1, 0], 3),
        }
    )
assert len(results) == 19
with (work / "edges.csv").open("w") as f:
    w = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
    w.writeheader()
    w.writerows(results)

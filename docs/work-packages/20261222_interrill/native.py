"""Compare the active hill 45 rain steps with the pinned natural-rain PARAM lines."""

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq

forest, original, work = map(Path, sys.argv[1:])
revision = "b96bfced25b7388e930100693f5549df93375a99"
param = subprocess.check_output(
    ["git", "-C", forest, "show", f"{revision}:src/param.for"], text=True
).splitlines(keepends=True)
code = (
    """      program test
      implicit none
      integer iplane
      real ki(1),kiadjf(1),effint(1),intdr,rspace(1),width(1)
      real qi,runoff(1),effdrr(1),detinr
      iplane=1
      kiadjf=1.
      rspace=1.
      width=0.15
   10 read(*,*,end=20) ki,intdr,effint,runoff,effdrr
"""
    + "".join(param[468:473] + param[487:489])
    + """
      print *,detinr
      go to 10
   20 end
"""
)
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    (path / "test.for").write_text(code)
    subprocess.run(
        ["gfortran", "-std=legacy", "test.for", "-o", "test"], check=True, cwd=path
    )
    # Two-strip regression followed by real 2 m runoff steps. The rain
    # events have uniform supply and no runon. Verify this before using
    # one call per OFE instead of calling PARAM separately for every strip.
    inputs = [(0, 1e6, 1.0, 0.001 / 60, 0.0001, 60.0, 40)]
    steps = {}
    with (original / "2-1/log").open() as f:
        for line in f:
            if line.startswith("CELL "):
                day, end, dt, j, rain, spill, _, out, _, _, _, ki, ratio, area = map(
                    float, line.split()[1:]
                )
                steps.setdefault((int(day), end), []).append(
                    (j, dt, rain, spill, out, ki, ratio, area)
                )
    for (day, end), cells in steps.items():
        j, dt, rain, spill, out, ki, ratio, area = cells[-1]
        if not rain or not spill:
            assert all(not (c[2] and c[3]) for c in cells)
            continue
        assert len(cells) == j == 150
        runoff = out / j
        assert all(
            c[3] >= runoff and c[4] > 0 and c[5:] == (ki, ratio, area) for c in cells
        )
        inputs.append((day, ki, ratio, rain, runoff, dt, j * area))
    rows = "".join(" ".join(map(str, v[1:6])) + "\n" for v in inputs)
    rates = subprocess.check_output([path / "test"], input=rows, text=True).split()
    totals = {}
    for (day, _, _, _, _, dt, area), rate in zip(inputs, rates, strict=True):
        totals[day] = totals.get(day, 0.0) + float(rate) * 0.15 * area * dt
events = pq.read_table(work / "new/45/out/interchange/H.ebe.parquet").to_pylist()
rust = {0: 1.0 / 15.0, **{r["julian"]: r["IR-det"] * 102600 for r in events}}
assert totals.keys() == rust.keys()
for day, mass in totals.items():
    print(day, "PARAM kg", mass, "reference kg", rust[day])
    # Single precision inputs, division and products in PARAM.
    assert math.isclose(mass, rust[day], rel_tol=12 * 2**-23)

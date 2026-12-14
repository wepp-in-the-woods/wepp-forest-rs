"""Isolate the April MLTTP transfer for the Pullman residual in scratch."""

import csv
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from closure import ROOT, budget, geometry, keys, native_depths, one, read_trace, save
from study import run

CASE = 1414
DAY = (1998, 17)
HOUR = 10


def instrument(src, control):
    winter = src / "contin.for"
    marker = b"                 call winter(rain(iplane),snoflg)"

    # The two boundary holds are outside the daily WAT soil and snow stocks.
    def hold(unit):
        return f"""                 if(year.eq.1998.and.sdate.eq.17)
     1             write({unit},*) iplane,year,sdate,
     1             watpdg(iplane),watbtm(iplane)
""".encode()

    text = winter.read_bytes()
    if text.count(marker) != 1:
        raise ValueError(winter)
    winter.write_bytes(text.replace(marker, hold(891) + marker + b"\n" + hold(892)))

    thaw = src / "mlttp.for"
    text = thaw.read_bytes()
    marker = b"""                  slsw(wkflyn,wklyn,iplane)=slsw(wkflyn,wklyn,iplane)
     1                           + watpdg(iplane)/decr"""
    if text.count(marker) != 1:
        raise ValueError(thaw)
    before = b"""                  write(893,*) year,sdate,hour,watpdg(iplane),
     1              decr,flthck,slfsd(wkflyn,wklyn,iplane),
     1              slsw(wkflyn,wklyn,iplane)
"""
    after = b"\n                  write(894,*) slsw(wkflyn,wklyn,iplane)"
    update = marker
    if control:
        # One event only. Use the open-volume divisor from 79b8dd9cd.
        update = (
            b"""                  if (year.eq.1998.and.sdate.eq.17.and.
     1                hour.eq.10) then
                    slsw(wkflyn,wklyn,iplane)=slsw(wkflyn,wklyn,iplane)
     1               +watpdg(iplane)/(flthck-slfsd(wkflyn,wklyn,iplane))
                  else
"""
            + marker
            + b"\n                  endif"
        )
    thaw.write_bytes(text.replace(marker, before + update + after))


def main(work):
    with (ROOT / "inventory.csv").open() as f:
        row = dict(enumerate(csv.DictReader(f), 1))[CASE]
    index = list(keys(*(int(row[k]) for k in ("first_year", "years", "ofes"))))
    event = index.index((1, *DAY))
    results = []
    original = work / str(CASE) / "old"
    for name in ("observed", "control"):
        src = work / name / "src"
        shutil.copytree(work / "old/src", src)
        instrument(src, name == "control")
        with (work / name / "build.log").open("wb") as log:
            subprocess.run(
                ["make", "-C", src, "wepp_hill"], stdout=log, stderr=log, check=True
            )
        run(work, CASE, row, name)
        folder = work / str(CASE) / name
        if name == "observed":
            for k in ("wat", "element", "loss"):
                if one(folder, k).read_bytes() != one(original, k).read_bytes():
                    raise ValueError(k)
        runs = folder / "runs"
        before = np.loadtxt(runs / "fort.893", dtype=np.float32).astype(float)
        after = np.loadtxt(runs / "fort.894", dtype=np.float32).astype(float)
        (j,) = np.flatnonzero((before[:, :3] == (*DAY, HOUR)).all(axis=1))
        opening, closing = [
            read_trace(runs / f"fort.{unit}", [(1, *DAY)]).sum() * 1000
            for unit in (891, 892)
        ]
        # Verify all earlier daily stocks and the exact transfer input.
        data = read_trace(runs / "fort.888", index)
        if name == "observed":
            reference = before[: j + 1], data[:, :event], opening
        elif not all(
            np.array_equal(a, b)
            for a, b in zip(
                reference, (before[: j + 1], data[:, :event], opening), strict=True
            )
        ):
            raise ValueError("unmatched entering state")
        _, lengths = geometry(folder)
        _, _, res, _ = budget(native_depths(data), lengths)
        pond, retreat, cell, frozen, start = before[j, 3:]
        added = (after[j] - start) * (cell - frozen) * 1000
        results.append(
            {
                "model": name,
                "year": DAY[0],
                "julian": DAY[1],
                "hour": HOUR,
                "opening_hold_mm": opening,
                "closing_hold_mm": closing,
                "pond_return_mm": pond * 1000,
                "retreat_mm": retreat * 1000,
                "open_mm": (cell - frozen) * 1000,
                "theta_before": start,
                "theta_after": after[j],
                "added_mm": added,
                "excess_mm": added - pond * 1000,
                "residual_mm": res[event - 1],
                "with_holds_mm": res[event - 1] + opening - closing,
            }
        )
    save(work, "pullman.csv", results)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

"""Require the single-cell heat and mass tests before launching synthetic histories."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5_sensitivity"))
from exports import MANIFEST, hashes
from impact_runs import launch

CASES = [(1, 8, 40), (1, 16, 40), (0.5, 8, 80), (0.5, 8, 160)]
LATENT = 335e6  # J/m³ of liquid, same physical constant as FROSTN
SECONDS = 3600
DZ = 0.01


def check(work):
    rows = []
    with (work / "cell.csv").open() as stream:
        for r in csv.DictReader(stream):
            mode, test = r["mode"], r["test"]
            prec = int(r["bits"])
            eps = np.finfo(f"f{prec // 8}").eps

            def value(field, r=r):
                return float(r[field])

            active = test not in ("bare", "ice_below")
            assert active == (r["active"] == "true")
            warm = test not in ("unheated", "temp_below")
            start = value("opening")
            if test == "refreeze":
                frozen = 0.2 * 1.75 / DZ * SECONDS / LATENT
                assert (
                    abs(start - frozen) <= 8 * eps * 0.002
                    and abs(start + value("pond0") - 0.002) <= 8 * eps * 0.002
                )
            surface = value("temp") * 1.75 / (DZ / 2) if warm and active else 0.0
            expected = min(start, surface * SECONDS / LATENT)
            melt = start - value("ice")
            actual = (
                value("theta") * DZ + value("pond") + value("bottom") + value("ice")
            )
            original = value("theta0") * DZ + value("pond0") + start
            tol = 16 * eps * original
            assert abs(actual - original) <= tol and value("ice") >= 0
            assert abs(value("published_ice") - value("ice")) <= tol
            assert abs(value("published_liquid") - value("theta") * DZ) <= tol
            if mode == "surface":
                assert abs(melt - expected) <= tol
                excess = max(0, value("theta0") * DZ + expected - 0.5 * DZ)
                assert (
                    abs(value("pond") - value("pond0") - excess) <= tol
                    and value("bottom") == 0
                )
            elif mode == "parent":
                assert melt == 0
            elif test == "partial":
                assert (
                    abs((melt - expected) * LATENT - value("lower") * SECONDS)
                    <= tol * LATENT
                )
            rows.append(
                {
                    "bits": prec,
                    "mode": mode,
                    "test": test,
                    "opening_mm": start * 1000,
                    "expected_mm": expected * 1000,
                    "melt_mm": melt * 1000,
                    "heat_error_j_m2": (melt - expected) * LATENT,
                    "water_error_mm": (actual - original) * 1000,
                    "pond_gain_mm": (value("pond") - value("pond0")) * 1000,
                }
            )
    assert len(rows) == 84
    pd.DataFrame(rows).to_csv(work / "checks.csv", index=False, float_format="%.12g")


def path(case):
    t, k, n = case
    return f"integrated/{t}-{k}/cedar/D-room-{n}"


def run(work, archive, case):
    name = path(case)
    src = archive / name
    parent = hashes(src)
    assert parent == MANIFEST.loc[name, list(parent)].to_dict()
    dest = work / name
    dest.mkdir(parents=True)
    launch(work, dest, parent["spec"], src)


if __name__ == "__main__":
    w, v = map(Path, sys.argv[1:])
    check(w)
    with ThreadPoolExecutor(len(CASES)) as pool:
        list(pool.map(lambda case: run(w, v, case), CASES))

"""Compare the two Blackwood histories with the pinned native input calculations."""

import subprocess
import sys
from pathlib import Path

import numpy as np
from report import IDS, report

study, root = map(Path, sys.argv[1:])


def gradients(case):
    day = np.memmap(case / "reach.bin", mode="r", dtype="<f8", shape=(len(IDS), 101))
    np.testing.assert_array_equal(day[:, 2], IDS)
    return day[:, 3:5]


for profile, case in [("noop", "archived"), ("precision", "measured")]:
    deck = (study / f"{profile}.slp").read_bytes()
    assert deck == (root / case / "runs/pw0.slp").read_bytes()
    out = subprocess.check_output([study / "compare"], input=deck)
    native = np.fromstring(out.decode(), sep=" ", dtype="f").reshape(-1, 2)
    np.testing.assert_array_equal(gradients(study / profile), native)
    actual = gradients(root / case)
    np.testing.assert_array_equal(actual[:, 1], native[:, 1])
    changed = IDS[actual[:, 0] != native[:, 0]]
    assert changed.tolist() == ([910] if profile == "precision" else [])
    np.testing.assert_array_equal(
        actual[:, 0], np.maximum(native[:, 0], np.float32(1e-4))
    )

report(root, ["before", "minimum", "original"], minimum_cases={"minimum", "original"})

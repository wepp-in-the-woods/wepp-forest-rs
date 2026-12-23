"""Check what the compiled S12 column constructor actually assigns in each arm."""

import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import MODES


def mapped(case, probe):
    trace = subprocess.check_output(
        [
            probe,
            "distributed::soil::calibrated_layer_mapping",
            "--nocapture",
            "--test-threads=1",
        ],
        cwd=case,
        text=True,
    )
    lines = [s.split("DEPTH,D,")[1] for s in trace.splitlines() if "DEPTH,D," in s]
    table = pd.read_csv(
        io.StringIO("\n".join(lines)),
        names=["hill", "ofe", "layer", "depth", "kh", "unit", "kv"],
    )
    assert table.groupby(["hill", "ofe"]).ngroups == 2335
    return table.set_index(["hill", "ofe", "layer", "depth"])[["kv", "kh"]] * 3.6e6


base, out, dest, probe = [Path(s).resolve() for s in sys.argv[1:]]
ref = mapped(base / "P25/full/distributed", probe)
arms = {k: mapped(out / k, probe) for k in MODES}
for z in arms.values():
    assert z.index.equals(ref.index)
    assert z.query("layer <= 2").equals(ref.query("layer <= 2"))
assert arms["lateral"].kv.equals(ref.kv)
assert arms["both"].kv.equals(arms["vertical"].kv)
checks = []
for mode, target in [("vertical", ref), ("lateral", arms["both"])]:
    diff = (arms[mode].kh - target.kh).abs()
    np.testing.assert_allclose(arms[mode].kh, target.kh, rtol=5 * np.finfo("f4").eps)
    checks.append(
        {
            "mode": mode,
            "max_absolute_kh_mm_h": diff.max(),
            "max_relative_kh": (diff / target.kh).max(),
        }
    )
pd.DataFrame(checks).to_csv(dest / "precision.csv", index=False)
all_cases = pd.concat({"reference": ref, **arms}, names=["mode"]).reset_index()
all_cases.query("hill in [417,572]").to_csv(
    dest / "examples.csv", index=False, float_format="%.9g"
)
r = ref.reset_index()
z = r.pivot(index=["hill", "ofe"], columns="layer", values="kv")
# All calibrated .sol conductivities are printed to at most four decimals.
# Compare the direction of the source step at the same precision after mapping.
inputs = pd.read_csv(dest / "inputs.csv").set_index(["hill", "ofe"]).sort_index()
np.testing.assert_array_equal(z.index, inputs.index)
np.testing.assert_array_equal(
    z[3].round(4) > z[2].round(4), inputs.lower > inputs.upper
)

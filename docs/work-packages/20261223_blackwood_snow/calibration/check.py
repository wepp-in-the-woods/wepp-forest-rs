"""Independent checks of snow selection, f32 threshold intervals and production replay."""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from run import CONTROLS, MODES, SPRING, name

sys.path.insert(0, str(SPRING.parents[1] / "20261222_s8_blackwood/calibration"))
from score import flow
from station import END, PAIRS, START, fields, history, invoke, observations


def check(archive, root, hp, production):
    obs = observations(hp / "recheck")
    fits = pd.read_csv(root / "optima.csv", converters={"value_c": float})
    curves = pd.read_csv(root / "response.csv", converters={"value_c": float})
    for opt in fits.itertuples():
        rule = opt.rule
        t = curves[(curves.rule == rule) & (curves["mode"] == "D")].set_index("value_c")
        assert opt.value_c == t.joint.idxmax()
        assert t.index.is_unique and t.index.is_monotonic_increasing
        chosen = root / name(rule, opt.value_c)
        if opt.value_c == CONTROLS[rule]:
            chosen = archive / "P25" if rule == "RST" else hp
        for m, folder in MODES.items():
            curve = curves[(curves.rule == rule) & (curves["mode"] == m)].set_index(
                "value_c"
            )
            raw = archive / "P25/full" / folder
            samples = [opt.value_c, CONTROLS[rule]]
            if rule == "RST" and m == "D":
                # Independently sample the interiors of 17 intervals across
                # the domain, plus both sides of the winning threshold.
                for i in np.linspace(0, len(t) - 2, 17, dtype=int):
                    samples.append(
                        float(
                            np.nextafter(
                                np.float32(t.index[i + 1]), np.float32(-np.inf)
                            )
                        )
                    )
                for edge in [opt.value_c, opt.right_c]:
                    if pd.notna(edge) and edge > t.index[0]:
                        samples.append(
                            float(np.nextafter(np.float32(edge), np.float32(-np.inf)))
                        )
            if m == "S":
                samples.extend(curve.index.tolist())
            for hill, sites in PAIRS.items():
                proc, area = invoke(root / "station/probe", raw, hill, m, rule)
                with proc:
                    for x in sorted(set(samples)):
                        y, _ = history(proc, area, x)
                        if production and x == opt.value_c:
                            target = fields(chosen / "full" / folder, hill)[2]
                            np.testing.assert_array_equal(y, target.reshape(y.shape))
                        v = np.average(y[START:END], axis=1, weights=area)
                        ref = curve.iloc[curve.index.searchsorted(x, side="right") - 1]
                        for site in sites:
                            metrics = flow(v, obs[site])
                            for k in ["nse", "kge"]:
                                np.testing.assert_allclose(
                                    metrics[k],
                                    ref[f"{site}_{hill}_{k}"],
                                    rtol=0,
                                    atol=2e-12,
                                )
                    proc.stdin.close()
                assert proc.returncode == 0
            print(
                "Verified",
                rule,
                m,
                len(set(samples)),
                "settings per hill. Production check",
                production,
                flush=True,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ["archive", "root", "hp"]:
        p.add_argument(arg, type=Path)
    p.add_argument("--production", action="store_true")
    args = p.parse_args()
    check(args.archive, args.root, args.hp, args.production)

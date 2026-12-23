"""Check the two 1143 timing changes against the independent S0 mineral trace."""

import re
import sys
from math import fsum
from pathlib import Path

from consumers import gamma, read, save


def compare(root, old):
    days = read(root / "timing_fields.csv")
    assert [(r["id"], r["day"]) for r in days] == [("1143", "14"), ("1143", "1590")]
    for r in days:
        prefix = f"MGMT {r['year']} {r['julian']} "
        d = r["day"]
        weights = {}
        with (root / "probe/check/1143/log").open() as f:
            for line in f:
                if line.startswith(prefix):
                    data = {
                        k: float(v)
                        for k, v in re.findall(
                            r"(\w+): ([0-9.e+-]+)", line.partition("}")[0]
                        )
                    }
                    drag = (
                        4.5 * data["rill_cover"] ** 1.5544
                        + data["canopy_height_m"]
                        / data["max_height_m"]
                        * data["max_live_friction"]
                        + 1.11
                    )
                    weights[int(line.split()[3])] = drag * data["length_m"]
                if line.startswith(f"MASS span {d} 3 "):
                    raise AssertionError("Unexpected OFE 3 mineral activity")
        with old.open() as f:
            mass = [
                list(
                    map(float, line.translate(str.maketrans("[],", "   ")).split()[3:])
                )
                for line in f
                if line.startswith(f"MASS {d} ")
            ]
        assert len(mass) == 5
        # Six opening/closing blocks, then splash, rill, deposition and export.
        assert [any(x[30:50]) for x in mass] == [False, False, True, True, True]
        x = mass[2]
        assert sum(x[45:50]) == 0
        active = weights[4] + weights[5]
        ratio = (active / (active + weights[3])) ** (3 / 8)
        observed = float(r["tcs_h"]) / float(r["prior_tcs_h"])
        # Allow one binary32 rounding per operation along both reporting paths.
        assert abs(ratio - observed) <= ratio * gamma(2 * len(weights) * 8, 2**-24)
        yield {
            "day": d,
            "ofe": 3,
            "opening_mobile_kg": fsum(x[:5]),
            "rill_kg": fsum(x[35:40]),
            "deposited_kg": fsum(x[40:45]),
            "exported_kg": fsum(x[45:50]),
            "prior_friction_m": active + weights[3],
            "friction_m": active,
            "predicted_ratio": ratio,
            "observed_ratio": observed,
        }


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root, old = map(Path, sys.argv[1:])
    save(root / "friction.csv", list(compare(root, old)))

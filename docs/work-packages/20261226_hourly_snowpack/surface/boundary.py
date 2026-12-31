"""Bracket the receiving-layer conductivity switch in a two-layer column."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from clock import batches, step


def main(work):
    src = next(batches(work, "cedar", 40))[0][0]
    params = {
        key: src[key][:2].copy() for key in ("cap", "fc", "th", "hk", "k", "full")
    }
    # Closed base, no competing lateral fluxes or external water.
    params["k"][1] = 0.0
    for key in ("full", "input", "sink"):
        params[key] = np.zeros(2)
    donor = src["opening"][0]
    cap = params["cap"]
    threshold = 0.95 * cap[1]
    rows = []
    for label, lower in [
        ("below", np.nextafter(threshold, 0.0)),
        ("at", threshold),
        ("above", np.nextafter(threshold, np.inf)),
    ]:
        opening = np.array([donor, lower])
        for ticks in [1, 60, 120]:
            # Compare the integrated debit with the minimum of hydraulic
            # demand, donor supply above field capacity and receiver space.
            factor = (
                max(0.002, (donor / cap[0]) ** params["hk"][0])
                if label == "below"
                else 1.0
            )
            request = params["k"][0] * factor / ticks
            expected = min(request, donor - params["fc"][0], cap[1] - lower)
            out = step(opening, params, "room", ticks)
            delta = out["close"] - opening
            np.testing.assert_allclose(
                delta, [-expected, expected], atol=np.spacing(cap.max()), rtol=0
            )
            rows.append(
                {
                    "position": label,
                    "steps_per_hour": ticks,
                    "lower_m_hex": float(lower).hex(),
                    "donor_mm": donor * 1000,
                    "donor_fraction": donor / cap[0],
                    "k_mm_h": params["k"][0] * 1000,
                    "exponent": params["hk"][0],
                    "factor": factor,
                    "request_mm": 1000 * request,
                    "supply_mm": 1000 * (donor - params["fc"][0]),
                    "room_mm": 1000 * (cap[1] - lower),
                    "transfer_mm": 1000 * delta[1],
                }
            )
    pd.DataFrame(rows).to_csv(work / "boundary.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

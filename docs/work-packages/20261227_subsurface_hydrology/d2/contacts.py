"""One hourly step on supplied stocks, m and h. No model state is read back."""

import math
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d1"))
from observe import SNOW, SURFACE

sys.path.insert(0, str(SNOW / "drainage"))
from column import records

RULES = ("both", "donor", "receiver", "power", "series")


def resistance(a, b, ka, kb):
    return (a + b) / (a / ka + b / kb) if min(ka, kb) > 0 else 0.0


def flux(rule, r, s, lower, ice=0.0, lower_ice=0.0, gradient=1.0):
    cap = r["cap"]
    fraction = (s + ice) / cap[0]
    upper = rule in ("both", "donor") and fraction >= 0.95
    below = rule in ("both", "receiver") and lower + lower_ice >= 0.95 * cap[1]
    factor = 1 if upper or below else max(0.002, min(1.0, fraction) ** r["hk"][0])
    k = resistance(*r["dz"], *r["k"]) if rule == "series" else r["k"][0]
    available = max(0.0, s - max(0.0, r["fc"][0] - ice))
    mobile = max(0.0, s - r["th"][0])
    side = r["full"][0] * min(1.0, mobile / (cap[0] - r["th"][0]))
    request = k * factor * gradient
    down = min(request, max(0.0, cap[1] - lower_ice - lower))
    draw = min(available, side * min(1.0, mobile / (side + down))) if side else 0.0
    return request, min(available - draw, down), draw


def main(out):
    ref = next(records(SURFACE / "cedar/D-room-40", "cedar", 1, 40))
    r = {k: ref[k][:2].copy() for k in ("cap", "th", "hk", "fc", "dz", "k", "full")}
    s = ref["opening"][0]
    u, v = r["cap"]

    def span(t):
        return [math.nextafter(t, 0), t, math.nextafter(t, math.inf)]

    data = []
    for x, y, rule in product([s, *span(0.95 * u)], span(0.95 * v), RULES):
        req, down, side = flux(rule, r, x, y)
        data.append(
            [rule, x.hex(), y.hex(), x / u, y / v, req * 1000, down * 1000, side * 1000]
        )
    frame = pd.DataFrame(
        data,
        columns=[
            "rule",
            "donor_hex",
            "receiver_hex",
            "donor_ratio",
            "receiver_ratio",
            "request_mm",
            "down_mm",
            "lateral_mm",
        ],
    )
    frame.to_csv(out / "cross.csv", index=False)
    old = pd.read_csv(SNOW / "surface/boundary.csv").query("steps_per_hour==1")
    actual = frame.loc[(frame.donor_hex == s.hex()) & (frame.rule == "both"), "down_mm"]
    np.testing.assert_allclose(actual, old.transfer_mm, rtol=5e-12)
    print(actual.to_list())
    # Hand limits for a full 100 mm donor and a partial 50 mm receiver.
    r.update(k=[0.010, 0.001], dz=[0.1, 0.05], full=[0.0, 0.0])
    k = 0.0025  # 150 mm / (100/10 + 50/1) hours
    assert math.isclose(resistance(*r["dz"], *r["k"]), k)
    for ka, kb in [(0.0, 0.001), (0.01, 0.0)]:
        assert resistance(0.1, 0.05, ka, kb) == 0
    checks = []
    for bottom, ice, grad in product([0.0, 0.001, 0.01], [0.0, v / 2, v], [0.0, 1.0]):
        lower = v - ice
        # Independent basal debit on opening water only. Bedrock limit is daily.
        leak = min(bottom, max(0.0, lower - max(0.0, r["fc"][1] - ice)) / 24)
        req, q, side = flux("series", r, u, lower - leak, lower_ice=ice, gradient=grad)
        expect = min(k * grad, leak)
        assert abs(q - expect) <= math.ulp(v) and side == 0
        final = lower - leak + q
        assert final + ice <= v and abs(
            (u + lower) - (u - q + final + leak)
        ) <= math.ulp(u + lower)
        checks.append([bottom, ice, grad, leak, q, final - lower])
    pd.DataFrame(
        checks,
        columns=[
            "base_m_h",
            "ice_m",
            "gradient",
            "basal_m",
            "gross_down_m",
            "net_lower_m",
        ],
    ).to_csv(out / "limits.csv", index=False)
    assert math.isclose(flux("series", r, u, 0.0)[1], k)
    assert flux("series", r, 0.0, 0.0, ice=u)[1] == 0
    for ice in [v, v / 2, 0.0]:
        assert flux("series", r, u, v - ice, lower_ice=ice)[1] == 0


if __name__ == "__main__":
    main(Path(sys.argv[1]))

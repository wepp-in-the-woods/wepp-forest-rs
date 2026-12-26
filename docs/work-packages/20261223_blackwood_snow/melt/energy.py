"""Isolated dry one-layer sensitivity. Signed supply at 0 C plus linear feedback."""

from math import expm1, log1p

import numpy as np

# Ice heat capacity in kJ/(kg K) from compaction/thermal.rs.
# USACE HEC-HMS Snow Properties, latent heat of fusion in kJ/kg.
CP = 2.1
LF = 333.4


def slope(wind_ms, cover, dew_feedback=True):
    """mm melt equivalent per hour per K. Translate the dry MELT coefficients."""
    wind = wind_ms * 3600 / 1609
    base = 0.025 / 24
    air = np.where(wind > 0, 0.8 * cover, 1.0) * 0.045 / 24
    vapour = 0.0084 / 24 * wind * (1 - 0.8 * cover) * 1.57 * 10 ** (-1 / 6)
    return 25.4 * 1.8 * (base + air + vapour * (1.0 if dew_feedback else 0.22))


def hour(swe, temp, q0, k, dt=1.0):
    """Solve cp*S/Lf * dT/dt = q0 - k*T until melting, then drain excess."""
    if swe == 0.0:
        return 0.0, 0.0
    tau = CP / LF * swe / k
    if q0 > 0.0:
        crossing = tau * log1p(-k * temp / q0)
        if crossing <= dt:
            return 0.0, min(swe, q0 * (dt - crossing))
    return temp + (q0 / k - temp) * -expm1(-dt / tau), 0.0


def integrate(x):
    # Each experiment gets one independent restart at the modeled opening.
    # No subsequent temperatures or observations enter the state.
    bounds = x.groupby(["site", "event"], sort=False).indices.values()
    for name, full, field in [
        ("feedback", True, "signed"),
        ("air_only", False, "signed"),
        ("station_feedback", True, "station_signed"),
    ]:
        q = x[field].to_numpy()
        ks = slope(x.wind.to_numpy(), x.cover.to_numpy(), full)
        result = np.empty((len(x), 2))
        for indices in bounds:
            if not np.isfinite(q[indices]).all():
                result[indices] = np.nan
                continue
            start = indices[0]
            swe = x.opening.iat[start]
            temp = x.ice_c.iat[start]
            for i in indices:
                final, melt = hour(swe, temp, q[i], ks[i])
                assert min(q[i] / ks[i], temp) <= final + 64 * np.finfo(
                    float
                ).eps * max(abs(temp), abs(q[i] / ks[i]))
                assert final <= 0 and 0 <= melt <= swe
                result[i] = melt, final
                swe -= melt
                temp = final
        x[name], x[name + "_c"] = result.T

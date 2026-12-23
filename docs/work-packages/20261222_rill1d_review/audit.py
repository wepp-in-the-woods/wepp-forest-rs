"""Independent checks of the printed equations and tabulated rates. SI units."""

import json
import math
from itertools import pairwise
from statistics import mean

G = 9.81  # m/s², standard rounded value used for all hydraulic checks


def root(fn, a, b):
    """Bisect a bracket to adjacent floats, without a physical cutoff."""
    fa = fn(a)
    fb = fn(b)
    if fa == 0 or fb == 0:
        return a if fa == 0 else b
    assert fa * fb < 0, (a, b, fa, fb)
    while True:
        mid = (a + b) / 2
        if mid in (a, b):
            return min((a, b), key=lambda x: abs(fn(x)))
        fm = fn(mid)
        if fm == 0:
            return mid
        if fm * fa < 0:
            b = mid
        else:
            a, fa = mid, fm


def critical(q):
    return (q * q / G) ** (1 / 3)


def head(q, h):
    return h + q * q / (2 * G * h * h)


def froude(q, h):
    return q / (h * math.sqrt(G * h))


def branch(q, e, fast):
    h = critical(q)
    bracket = (q / math.sqrt(2 * G * e), h) if fast else (h, e)
    return root(lambda y: head(q, y) - e, *bracket)


def conjugate(q, h):
    return h / 2 * (math.sqrt(1 + 8 * froude(q, h) ** 2) - 1)


def hydraulics():
    # Table 1 and Fig. 5. Inlet Froude numbers only. Tailwater lies
    # downstream of a frictional reach and is not a conjugate-depth pair.
    jumps = []
    for Q, h, label in [
        (0.05460, 0.031, 7.0),
        (0.03594, 0.024, 6.65),
        (0.06584, 0.040, 5.74),
        (0.05414, 0.043, 4.23),
        (0.05376, 0.064, 2.30),
    ]:
        fr = froude(Q / 0.460, h)
        jumps.append(
            {
                "inlet_fr": fr,
                "label": label,
                "implied_h_m": (Q**2 / (0.460**2 * G * label**2)) ** (1 / 3),
            }
        )
    q = 4.42
    e = head(q, 2.0)
    crest = branch(q, e - 0.2, False)
    sub = {
        "head_m": e,
        "crest_depth_m": crest,
        "crest_surface_m": crest + 0.2,
        "crest_fr": froude(q, crest),
    }
    q = 20.0
    t = 4.75 + 1.5 * critical(q)
    trans = {
        "head_m": t,
        "crest_depth_m": critical(q),
        "upstream_m": branch(q, t, False),
        "downstream_m": branch(q, t, True),
        "given_tail_head_m": head(q, 1.56),
    }

    # Eq. 44 interpreted as x reflected about the 250 m throat, as Fig. 8.
    def width(x):
        return 5 - 0.7065 * (1 + math.cos(2 * math.pi * (x - 250) / 300))

    up = head(4, 2)
    throat = 1.5 * critical(20 / width(250))
    down = head(4, 1.87)

    def jump(x):
        q = 20 / width(x)
        h = branch(q, throat, True)
        return head(q, conjugate(q, h)) - down

    # Use critical control to set incident head. Avoid a double root
    # at the throat by starting just downstream in the expanding reach.
    at = root(jump, 251.0, 400.0)
    q = 20 / width(at)
    h1 = branch(q, throat, True)
    h2 = conjugate(q, h1)

    def force(h):
        return h * h / 2 + q * q / (G * h)

    assert math.isclose(force(h1), force(h2)) and head(q, h1) > head(q, h2)
    assert math.isclose(head(q, h2), down)
    constriction = {
        "throat_width_m": width(250),
        "head_in_m": up,
        "critical_head_m": throat,
        "head_difference_m": up - throat,
        "implied_inlet_m": branch(4, throat, False),
        "jump_m": at,
        "before_m": h1,
        "after_m": h2,
        "loss_m": throat - down,
    }
    # Literal predictor and area corrector at H = [1,1,0.9] m, Q = 0,
    # width 1 m, horizontal free surface, dx 1 m, dt 0.1 s.
    dx, dt = 1.0, 0.1

    def pred(left, right):
        return G * dt / dx * (left * (right - left) - (right**2 - left**2) / 2)

    qstar = pred(1, 0.9)
    lake = {
        "cfl": math.sqrt(G) * dt / dx,
        "star_Q_m3s": qstar,
        "area_drift_m2": -0.5 * dt / dx * (qstar - pred(1, 1)),
    }
    return {
        "jumps": jumps,
        "subcritical": sub,
        "transcritical": trans,
        "constriction": constriction,
        "lake": lake,
    }


def field():
    # Table 4, column units of 10^-7 m³/s. The two Q values for rill
    # 3 have different geometry. Never pool them into one rating curve.
    cases = [
        ("3 / 214", 1.96, {2: 7.31, 3: 4.68, 4: 3.18, 4.55: 1.93, 5: 2.74}),
        ("3 / 217", 1.37, {2: 7.54, 3: 4.82, 4: 3.38, 5: 1.40}),
        ("4 / 120", 1.61, {2: 2.09, 2.25: 1.38, 3: 0.02, 4: 0.0}),
        ("4 / 227", 3.78, {2: 11.80, 3: 7.72, 4: 5.54, 5: 3.86}),
    ]
    rows = []
    for name, measured, values in cases:
        errors = {stress: 100 * (v / measured - 1) for stress, v in values.items()}
        best = min(errors, key=lambda k: abs(errors[k]))
        rows.append(
            {
                "case": name,
                "error_pct": errors,
                "closest_Pa": best,
                "closest_error_pct": errors[best],
            }
        )
    common = sorted(set.intersection(*(set(m) for _, _, m in cases)))
    sensitivity = {k: mean(abs(r["error_pct"][k]) for r in rows) for k in common}
    rates = [1.806, 1.930, 1.926]  # Table 3
    return {
        "rows": rows,
        "common_mean_abs_pct": sensitivity,
        "closest_mean_abs_pct": mean(abs(r["closest_error_pct"]) for r in rows),
        "grid_error_pct": [100 * (v / 1.96 - 1) for v in rates],
        "mesh_change_pct": [100 * (b / a - 1) for a, b in pairwise(rates)],
        "max_scour_error_pct": 100 * (1.3 / 1.9 - 1),
        "first_case_rebound_pct": 100 * (2.74 / 1.93 - 1),
        "cross_section_span_m": (18 - 1) * 0.1,
    }


def exchange():
    # Positive amounts, arbitrary common volume unit. Eqs. 32, 35 and 37.
    def residual(scour, deposit):
        incoming = 10
        outgoing = incoming + scour - deposit
        printed = outgoing - incoming - deposit + scour
        corrected = outgoing - incoming + deposit - scour
        assert corrected == 0
        return printed

    porosity = 0.005  # Paragraph 78. A 1 mm solids-equivalent deposit.
    return {
        "eq37_scour": residual(2, 0),
        "eq37_deposition": residual(0, 2),
        "printed_bulk_mm": 1 / porosity,
        "solid_balance_mm": 1 / (1 - porosity),
        "factor": (1 - porosity) / porosity,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {"hydraulics": hydraulics(), "field": field(), "exchange": exchange()},
            indent=2,
            allow_nan=False,
        )
    )

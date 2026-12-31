"""Scratch-only numerical alternatives for Green-Ampt inversion and strip spacing."""

import sys
from pathlib import Path

root = Path(sys.argv[1])
arm = sys.argv[2]
if arm in ("mid", "bound", "rate"):
    f = root / "src/event/ponding.rs"
    s = f.read_text()
    step = """            let driving = integral(start, p.suction) + p.ks * (dt - onset);
            before + (solve(driving, start, p.suction) - start).max(0.)"""
    assert s.count(step) == 1
    f.write_text(
        s.replace(
            step,
            """            let g = (p.ks * (dt - onset)).max(0.);
            let b = 2. * start + g;
            let gs = g * p.suction.max(0.);
            let extra = if gs > 0. { 4. * gs / (b + (b*b + 8.*gs).sqrt()) } else { 0. };
            before + (g + extra)""",
        )
        .replace("solve: impl FnOnce", "_solve: impl FnOnce")
        .replace("use crate::infiltration::integral;", "")
    )
    if arm != "mid":
        func = Path(__file__).with_name("increment.rs").read_text()
        if arm == "rate":
            func = func.replace(
                "    // Optional explicit rate shortcut.",
                Path(__file__).with_name("rate.rs").read_text(),
            )
        body = f.read_text()
        f.write_text(
            body[: body.index("            let b = 2. * start")]
            + "            before + increment(start, p.suction, g, (room.min(supply)-before).max(0.))\n"
            + body[body.index("        };\n        let entry = capacity") :]
            + "\n"
            + func
        )
    sys.exit()
assert arm in ("fast", "coarse", "one", "bis6", "bis4", "new6", "new4", "new2")
f = root / "src/infiltration.rs"
s = f.read_text()
if arm.startswith("bis"):
    assert s.count("1.0e-12 * upper") == 1
    f.write_text(s.replace("1.0e-12 * upper", "1.0e-" + arm[-1] + " * upper"))
    sys.exit()
before = "    let residual = |depth| gravity_m - integral(depth, suction);"
assert s.count(before) == 1
f.write_text(
    s.replace(
        before,
        """    // For g = F - s ln(1+F/s), F <= g + sqrt(2sg).
    // Differentiate the integral and solve from above. Retain the original
    // bracketed calculation for stalled iterations and roundoff near zero.
    if gravity_m > 0. {
        let mut f = gravity_m + (2. * suction * gravity_m).sqrt();
        for _ in 0..8 {
            let correction = (integral(f, suction) - gravity_m) * ((f + suction) / f);
            let next = f - correction;
            if correction.abs() <= 1e-12 * f && next.is_finite() {
                return next;
            }
            if next <= 0. || !next.is_finite() { break; }
            f = next;
        }
    }
"""
        + before,
    )
)
if arm.startswith("new"):
    f.write_text(f.read_text().replace("1e-12 * f", "1e-" + arm[-1] + " * f"))
if arm in ("one", "coarse"):
    f = root / "src/continuous/wave.rs"
    s = f.read_text()
    a = "const DISTRIBUTED_SPACING_M: f64 = 2.0;"
    assert s.count(a) == 1
    f.write_text(
        s.replace(
            a,
            "const DISTRIBUTED_SPACING_M: f64 = "
            + ("30.0" if arm == "coarse" else "f64::MAX")
            + ";",
        )
    )

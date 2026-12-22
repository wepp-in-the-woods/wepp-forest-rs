"""Manual S6 projection starting from the reproducible S5 single candidate."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S5 = HERE.parent / "20261222_s5_coupled"
sys.path.insert(0, str(S5))
import couple
from couple import base, cut, sub


def compact(src, probe):
    wave = src / "wave.rs"
    body = (HERE / "compact.rs").read_text()
    if probe:
        marker = "pub fn push(&mut self, step: Step<'_>) {"
        body = body.replace(marker, marker + " crate::continuous::wave::bump(2);")
    cut(
        wave,
        "struct Interval {",
        "#[derive(Debug, Default, PartialEq)]\npub(super) struct Balance",
        body + "\n",
    )
    peak = src / "peakflow.rs"
    sub(peak, "s.strips.last().unwrap().out > 0.", "s.outlet > 0.")
    sub(
        peak,
        "*depths.get_mut(i)? +=\n                step.strips.iter().map(|s| s.spill).sum::<f64>() / step.strips.len() as f64;",
        "*depths.get_mut(i)? += step.spill;",
    )
    sub(
        src / "erosion/timed.rs",
        "let direct = step.outlet_depth() * p.area;",
        "let direct = step.outlet * p.area;",
    )
    wq = src / "wq/runon.rs"
    sub(wq, "wave::{Arrival, Step}", "wave::{Arrival, Replay}")
    sub(wq, "step: &Step,", "step: &Replay,")
    sub(
        wq, "let Some(mixing) = &step.mixing", "let Some((mixing,strips)) = step.mixing"
    )
    sub(wq, ".zip(step.strips)", ".zip(strips)")
    sub(wq, "step.outlet_depth() * history.area_m2", "step.outlet * history.area_m2")


def width(src, probe):
    op = src.parents[1] / "third_party/openwepp/erosion/erosion_operands.rs"
    s = op.read_text()
    start = s.index("    // Gilley rill-width growth")
    part = s[start : s.index("    if width_m.partial_cmp", start)]
    sub(op, part, "    let width_m = gilley_width(q, width_m, rspace_m, rwflag);\n")
    sub(op, "    mut width_m: f64,", "    width_m: f64,")
    with op.open("a") as out:
        out.write(
            "\npub(super) fn gilley_width(q: f64, mut width_m: f64, rspace_m: f64, rwflag: bool) -> f64 {\n"
            + part
            + "    width_m\n}\n"
        )
    t = src / "erosion/timed.rs"
    apply = """// Accepted crossing geometry needs only the updated upper width.
                    let q = a.volume / a.duration / p.width * p.spacing;
                    let width = super::operands::gilley_width(q.abs(), *top_width, p.spacing, p.temporary);
"""
    if probe:
        apply += """
                    p.accept(a, top_width)?;
                    assert_eq!(width.to_bits(),top_width.to_bits());
                    crate::continuous::wave::s6(2,1);
"""
    sub(
        t, "p.accept(a, top_width)?;", apply + "                    *top_width = width;"
    )


def stations(f, probe):
    marker = 'validate_finite("erosion.wave1.route_du", du)?;'
    body = (HERE / "empty.rs").read_text()
    if probe:
        sub(
            f,
            "#[derive(Debug, Clone)]\nstruct Wave1RouteGrid",
            "#[derive(Debug, Clone, PartialEq)]\nstruct Wave1RouteGrid",
        )
        body = body.replace(
            "    dl = 0.;",
            """
    let mut reference = grid.clone();
    let (mut rate, mut load) = (0., ldlast);
    let outcome = wave1_dispatch_detachment(
        &mut reference, seg, &classification, drivers.eta, drivers,
        seg.xu, &mut rate, &mut load,
    );
    assert!(!outcome.ndep);
    dl = 0.;""",
        ).replace(
            "    continue;",
            """
    assert_eq!(reference,grid);
    assert_eq!((rate,load),(dl,ldlast));
    crate::continuous::wave::s6(0,1);
    crate::continuous::wave::s6(1,grid.ilast+1-first);
    continue;""",
        )
    sub(f, marker, marker + "\n" + body)


def counts(src):
    wave = src / "wave.rs"
    sub(
        wave,
        "pub(super) fn finish() {",
        """
thread_local! {static SHORT: std::cell::Cell<[usize;3]> = const {std::cell::Cell::new([0;3])};}
pub(super) fn s6(k:usize,n:usize) {
    let mut counts=SHORT.get();
    counts[k]+=n;
    SHORT.set(counts);
}
pub(super) fn finish() {
    eprintln!("SHORT {:?}",SHORT.get());""",
    )


def patch(src, mode, probe):
    couple.project(src, probe)
    f = src.parents[1] / "third_party/openwepp/erosion/erosion_continuity.rs"
    if mode == "zero":
        for var, x in [("shr", "x"), ("mid_shear", "xmid")]:
            expr = f"wave1_march_shear(seg.a * {x} * {x} + seg.b * {x} + seg.c)"
            sub(
                f,
                f"let {var} = {expr};",
                f"let {var} = if eata == 0. {{0.}} else {{{expr}}};",
            )
        return
    stations(f, probe)
    if probe:
        counts(src)
    if mode == "width":
        width(src, probe)
    if mode == "compact":
        compact(src, probe)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    directory, mode, variant = sys.argv[1:]
    assert mode in ("zero", "block", "compact", "width") and variant in (
        "clean",
        "probe",
    )
    base.PIN = couple.PIN
    base.patch = lambda src: patch(src, mode, variant == "probe")
    base.build(Path(directory).resolve())

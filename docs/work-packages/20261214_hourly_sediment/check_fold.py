"""Extract the pinned openWEPP hourly fold for a scratch-only cross-check."""

import subprocess
import sys
from pathlib import Path

scratch, donor = map(Path, sys.argv[1:])
pin = "ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2"
source = "crates/openwepp-hillslope-orchestrator/src/direct_runtime/erosion.rs"
raw = subprocess.check_output(
    ["git", "-C", donor, "show", f"{pin}:{source}"], text=True
)
fold = "\n".join(raw.splitlines()[842:982])
# The standalone fold needs only the day volume basis and the ordered plan.
# Preserve the refusal count and assert zero. No donor audit singleton.
fold = fold.replace("&self,", "plan: &[(usize, DirectWave1ContinuityInputs)],")
fold = fold.replace("&self.wave1_hourly_plan", "plan")
fold = fold.replace("DIRECT_AUDIT.record_wave1_flux_refused_quantum();", "")
root = scratch / "src/continuous"
f = root / "erosion.rs"
s = f.read_text()
assert "pub plan_input" not in s
s = s.replace(
    "pub struct Boundary {",
    """pub struct Boundary {
    pub plan_input: DirectWave1ContinuityInputs,""",
)
s = (
    s.replace(
        "let result = compute_direct_wave1_continuity_quantum(\n        &DirectWave1ContinuityInputs {",
        "let plan_input = DirectWave1ContinuityInputs {",
    )
    .replace(
        "        },\n        true,\n    )?;\n    let friction",
        """        };
    let result = compute_direct_wave1_continuity_quantum(&plan_input,true)?;
    let friction""",
    )
    .replace(
        "*boundary = Some(Boundary {",
        "*boundary = Some(Boundary {\n        plan_input,",
    )
)
f.write_text(
    s
    + f"""
// Extracted for this replay from openWEPP {pin}, {source}:843-982.
// See third_party/openwepp for license and attribution.
pub(super) type Input = DirectWave1ContinuityInputs;
const DIRECT_EROSION_CLASS_LIMIT: usize = 5;
{fold}
pub(super) fn check(plan: &[(usize, Input)], depth: f64, length: f64, width: f64,
    mass: f64, det: f64, dep: f64, inter: f64, expected: [f64;24], classes: [f64;5], er: f64) {{
    let mut day = Input::zero();
    day.efflen_m = length;
    day.runoff_depth_m = depth;
    day.peakro_m_s = plan.iter().map(|(_,p)| p.peakro_m_s).fold(0.,f64::max);
    let (result,hourly) = solve_wave1_hourly_plan_with(plan,&day,width,
        |i| compute_direct_wave1_continuity_quantum(i,true)).unwrap();
    assert_eq!(result.flux_refused_quanta,0);
    assert_eq!(result.exported_sediment_kg_m,mass);
    assert_eq!(hourly,expected);
    // Roundoff in scale-before vs scale-after summation over up to 24 hours.
    let close = |a:f64,b:f64| assert!((a-b).abs() <=
        (2. * hourly.len() as f64) * f64::EPSILON * a.abs().max(b.abs()), "{{a}} vs {{b}}");
    close(result.total_detachment_kg,det*width);
    close(result.total_deposition_kg,dep*width);
    close(result.interrill_contribution_kg_m2*length,inter);
    if mass > 0. {{
        close(result.sediment_concentration_kg_m3,mass/(depth*length));
        close(result.enrichment_ratio.unwrap(),er/mass);
        let sum = classes.iter().sum::<f64>();
        for (frac,load) in result.exit_class_fractions.unwrap().into_iter().zip(classes) {{
            close(frac,load/sum);
        }}
    }}
}}
"""
)
f = root / "study.rs"
s = (
    f.read_text()
    .replace(
        "struct Flux {",
        """struct Flux {
    input: Option<erosion::Input>,
    fractions: [f64;5],
    enrichment: f64,""",
    )
    .replace(
        "Ok(Flux {",
        """Ok(Flux {
            input: Some(b.plan_input),
            fractions: b.fractions,
            enrichment: b.enrichment,""",
    )
    .replace(
        "let mut rows =",
        """let mut plan = Vec::new();
        let mut expected = [0.;24];
        let mut classes = [0.;5];
        let mut er = 0.;
        let mut rows =""",
    )
    .replace(
        "total.width = f.width;",
        """plan.push((h, f.input.unwrap()));
            expected[h] = f.mass*self.plane.fwidth;
            for (m,frac) in classes.iter_mut().zip(f.fractions) { *m += f.mass*frac; }
            er += f.mass*f.enrichment;
            total.width = f.width;""",
    )
    .replace(
        "Ok(total)",
        """erosion::check(&plan, depths.iter().sum(), self.plane.slplen, self.plane.fwidth,
            total.mass, total.det, total.dep, total.inter, expected, classes, er);
        Ok(total)""",
    )
)
f.write_text(s)

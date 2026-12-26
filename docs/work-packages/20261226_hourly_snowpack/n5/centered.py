"""Scratch precision experiment. Retry only a rejected distributed rate integral."""

import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
file = "third_party/openwepp/erosion/erosion_continuity.rs"
s = subprocess.check_output(["git", "show", "69ba651b:" + file], text=True)


def edit(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)


# The trial is synchronous. Only the private scratch executable has this switch.
token = "pub(super) fn distributed_quantum("
edit(
    token,
    """thread_local! { static CENTER: std::cell::Cell<bool> = const { std::cell::Cell::new(false) }; }
pub(super) fn distributed_quantum(
    inputs: &DirectWave1ContinuityInputs,
) -> Result<DirectWave1ContinuityState, DirectRuntimeError> {
    let r=sweep(inputs);
    if !matches!(r,Err(DirectRuntimeError::DirectClosureToleranceExceeded {field:"erosion.wave1.flux_closure"})) {return r}
    eprintln!("rejected {inputs:?}");
    CENTER.set(true);
    let result=sweep(inputs);
    CENTER.set(false);
    result
}
fn sweep(""",
)
# In the centered trial pass the actual DU instead of the integration constant.
# All wet evaluations in DEPOS and DEPEND use that same representation.
token = "    if qostar + xu != 0.0 {"
edit(
    token,
    """    if CENTER.get() && qostar+xu != 0. {
        eprintln!("anchor {xu} {a} {b} {phi} {theta} {du} {ktrato} {qostar}");
        return du;
    }
"""
    + token,
)
token = "    let mut ratio = (xu + qostar) / (x + qostar);"
edit(
    token,
    """    if CENTER.get() && xu+qostar != 0. {
        let slope=2.*a*ktrato;
        let step=x-xu;
        let u=xu+qostar;
        let p=phi/(1.+phi);
        let c=cdep-p*(slope*xu+b*ktrato-theta-slope*u/(2.+phi));
        let log=-(1.+phi)*(step/u).ln_1p();
        let change=if log.abs()>WAVE1_UNDFLO_POWER*std::f64::consts::LN_10 {-1.} else {log.exp_m1()};
        return cdep+(slope*phi/(2.+phi)*step+c*change);
    }
"""
    + token,
)
token = "        let ratio = (xu + qostar) / (x + qostar);"
edit(
    token,
    """        if CENTER.get() && xu+qostar != 0. {
            return wave1_depeqs(xu,cdep,a,b,phi,theta,x,ktrato,qostar);
        }
"""
    + token,
)
token = "    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {"
edit(
    token,
    """    if CENTER.get() {
        eprintln!("centered {} {} {} {} {}", grid.load.len()-1,flux_residual,flux_gate_scale,flux_residual/flux_gate_scale,grid.load.last().unwrap());
    }
"""
    + token,
)
(root / file).write_text(s)
subprocess.run(
    ["cargo", "build", "--release", "--locked", "-j", "6"], cwd=root, check=True
)

"""Isolate the held H180 branch after patch.py in a separate scratch tree."""

import sys
from pathlib import Path

root = Path(sys.argv[1])
src = root / "src/continuous/snapshot.rs"
s = (
    src.read_text()
    .replace(
        "for m in [1,10,20,60] {", "if year!=2005 {return Ok(());}\nfor m in [10] {"
    )
    .replace(
        "if year==2018 { std::process::exit(0); }\n    Ok(())",
        'std::process::exit(if std::path::Path::new("done_2006_10").exists(){0}else{1});',
    )
)
src.write_text(s)
src = root / "third_party/openwepp/erosion/erosion_continuity.rs"
s = src.read_text().replace(
    "    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {",
    """    if grid.load.len()>=25601 {
        eprintln!("CHECK points={} residual={flux_residual:e} scale={flux_gate_scale:e} ratio={:e} publication_kg_m={closure_residual:e} deposition_kg_m={total_depos_kg_m:e} detach_kg_m={total_detach_kg_m:e} export_kg_m={exported_kg_m:e}",grid.load.len(),flux_residual/flux_gate_scale);
    }
    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {""",
)
needle = "            Err(error) => return Err(error),"
a = s.index(needle, s.index("pub(super) fn distributed_quantum("))
s = (
    s[:a]
    + """            Err(error) => {
                eprintln!("INPUT {inputs:?}");
                for level in 0..=MAX_HALVINGS+3 {
                    match station_trial(inputs,true,true,1<<level) {
                        Ok(x)=>eprintln!("LEVEL {level} accepted residual={:e} scale={:e}",x.flux_closure_residual,x.flux_closure_scale),
                        Err(e)=>eprintln!("LEVEL {level} {e}"),
                    }
                }
                return Err(error)
            },"""
    + s[a + len(needle) :]
)
src.write_text(s)

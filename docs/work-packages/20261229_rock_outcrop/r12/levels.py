"""Repeat the three numerical probes on an isolated source tree."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[3]
work = Path(sys.argv[1]).resolve()
work.mkdir()
(work / "docs").symlink_to(root / "docs", target_is_directory=True)
for name in ("src", "third_party", "examples"):
    shutil.copytree(root / name, work / name)
for name in ("Cargo.toml", "Cargo.lock"):
    shutil.copyfile(root / name, work / name)
kernel = work / "third_party/openwepp/erosion/erosion_continuity.rs"
s = kernel.read_text().replace("fn station_trial(", "pub(super) fn station_trial(")
s = s.replace(
    "if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {",
    """if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {
        println!("flux,{flux_residual},{flux_gate_scale}");""",
)
kernel.write_text(s)
p = work / "src/continuous/erosion.rs"
with p.open("a") as stream:
    for key in ("741", "822", "822e"):
        raw = (here / f"cedar{key}.txt").read_text().split("FAILED ", 1)[1].split(
            "\n}\n", 1
        )[0] + "\n}"
        raw = raw.replace("enrichment: Some(", "enrichment: Some(Box::new(").replace(
            "\n    ),\n    segments: [", "\n    )),\n    segments: vec!["
        )
        stream.write(f"\n#[test]\nfn r12_probe_{key}() {{\nlet input={raw};\n")
        stream.write("""
    for level in 0..=13 {
        let n = 1 << level;
        let outcome=station_trial(&input,true,true,n);
        println!("trial,{},{}",100*n,match outcome {
            Ok(r)=>format!("ok,{},{},{},{},{}", r.flux_closure_residual, r.flux_closure_scale,r.exported_sediment_kg_m,r.total_detachment_kg,r.total_deposition_kg),
            Err(DirectRuntimeError::ClassSupplyDeficit{..})=>"class".into(),
            Err(DirectRuntimeError::DirectClosureToleranceExceeded{field:"erosion.wave1.flux_closure"})=>"flux".into(),
            Err(e)=>panic!("{e:?}"),
        });
    }
}
""")
env = dict(os.environ, CARGO_TARGET_DIR=str(work.parent / "r12-probe-target"))
log = subprocess.check_output(
    [
        "cargo",
        "test",
        "--locked",
        "--offline",
        "-j4",
        "--lib",
        "r12_probe_",
        "--",
        "--nocapture",
        "--test-threads=1",
    ],
    cwd=work,
    env=env,
    text=True,
)
(work / "raw").write_text(log)
records = []
for line in log.splitlines():
    if line.startswith("test ") and "r12_probe_" in line:
        name = line.split("r12_probe_", 1)[1].split()[0]
        line = line.split(" ... ", 1)[1]
    if line.startswith("flux,"):
        error = line[5:]
    if line.startswith("trial,"):
        row = name + "," + line[6:]
        if row.endswith(",flux"):
            row += "," + error + ",,,"
        elif row.endswith(",class"):
            row += ",,,,,"
        records.append(row)
assert len(records) == 42
print("case,intervals,status,residual,scale,export_kg_m,detachment_kg,deposition_kg")
print("\n".join(records))

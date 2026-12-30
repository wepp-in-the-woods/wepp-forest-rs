"""Trace failed R12 hillslope trials in a disposable copy only."""

import os
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[4]
work = Path(os.environ["X"]) / "limit"
work.mkdir()
for name in ["src", "third_party", "examples"]:
    shutil.copytree(root / name, work / name)
for name in ["Cargo.toml", "Cargo.lock"]:
    shutil.copy2(root / name, work / name)
(work / "docs").symlink_to(root / "docs")
p = work / "third_party/openwepp/erosion/erosion_continuity.rs"
s = p.read_text()
first = s.index("pub(super) fn distributed_quantum(")
pos = s.index("            Err(error) => return Err(error),", first)
s = (
    s[:pos]
    + """            Err(error @ DirectRuntimeError::ClassSupplyDeficit { .. }) => {
                eprintln!("FAILED {inputs:#?}");
                for scale in [1,3] {
                    for n in 0..=12 {
                        let grid=scale<<n;
                        if grid>4096 { break; }
                        let out=station_trial(inputs,true,true,grid);
                        eprintln!("grid {} {:?}",grid*100,out.map(|r|(r.exported_sediment_kg_m,r.total_detachment_kg,r.total_deposition_kg)));
                    }
                }
                return Err(error)
            }
"""
    + s[pos:]
)
p.write_text(s)
p = work / "third_party/openwepp/erosion/erosion_enrichment.rs"
p.write_text(
    p.read_text().replace(
        "self.frcflw = allocate_classes(ldbot, gend, supply)?;",
        """self.frcflw = allocate_classes(ldbot, gend, supply).inspect_err(|_|{
            eprintln!("dep {xtop} {xbot} {ldtop} {ldbot} {operands:?}");
        })?;""",
    )
)

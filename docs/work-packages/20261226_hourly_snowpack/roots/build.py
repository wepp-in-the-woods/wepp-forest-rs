"""Add a daily root and layer observer to an isolated copy of the same-layer study."""

import subprocess
import sys
from pathlib import Path
from shutil import copytree, ignore_patterns

prior, work = (Path(x).resolve() for x in sys.argv[1:])
model = work / "model"
copytree(prior / "model", model, ignore=ignore_patterns("target"))
driver = model / "src/continuous/driver.rs"
source = driver.read_text()
capture = "            let water = super::uptake::water_use("
report = "            annual_state.carry = water.carry.into();"
assert source.count(capture) == source.count(report) == 1
source = source.replace(
    capture,
    """            let before_draw: Vec<_> = column.layers.iter().map(|l|l.st).collect();
"""
    + capture,
)
source = source.replace(
    report,
    """            {
                use std::fmt::Write;
                let mut row = format!("ROOT,{},{},{},{},{},{},{},{},{},{},{},{}",d.year,julian,index+1,
                    area, crop.residue_line[5],plant.root,plant.lai,ep,plant_int,water.et,water.carry,water.stress);
                for (l,pre) in column.layers.iter().zip(before_draw) {
                    write!(row,",{},{},{},{},{},{},{}",l.dz,pre,l.st,l.ice,l.fc,l.threshold,l.ul).unwrap();
                }
                eprintln!("{row}");
            }
"""
    + report,
)
driver.write_text(source)
subprocess.run(
    ["cargo", "build", "--locked", "--release", "-j", "24"], cwd=model, check=True
)

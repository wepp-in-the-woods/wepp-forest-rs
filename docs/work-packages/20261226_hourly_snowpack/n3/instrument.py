"""Build a private copy of the current runner that records WINTER calls."""

import shutil
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True)
for name in ["Cargo.toml", "Cargo.lock"]:
    shutil.copy(name, root)
for name in ["src", "third_party", "examples"]:
    shutil.copytree(name, root / name)
winter = root / "src/continuous/winter.rs"
code = winter.read_text()
for before, insert in [
    (
        "            if let (Some(column), Some(heat))",
        """
            eprintln!("arrival,{},{j},{hour},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e}",
              day.year, water, frozen, rain, self.swe(),input.omitted_m);
""",
    ),
    (
        "                self.depth = column.depth_m();",
        """
                eprintln!("ledger,{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e},{:.17e}",
                 column.swe_m(),r.water_m,r.melt_m,r.refreeze_m,column.cold_content_m(),
                 forcing.rain_heat_m,r.atmospheric_heat_m,r.exported_heat_m,temp);
""",
    ),
]:
    assert code.count(before) == 1
    code = code.replace(before, insert + before)
winter.write_text(code)
subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)

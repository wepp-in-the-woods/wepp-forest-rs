"""Observe accepted snow and pack depth only in an archived scratch build."""

import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
root.mkdir(parents=True)
with subprocess.Popen(
    [
        "git",
        "archive",
        "69ba651b",
        "Cargo.lock",
        "Cargo.toml",
        "src",
        "examples",
        "third_party",
    ],
    stdout=subprocess.PIPE,
) as ar:
    subprocess.run(["tar", "-xf", "-"], cwd=root, stdin=ar.stdout, check=True)
    assert ar.wait() == 0


def before(module, token, code):
    path = root / "src/continuous" / module
    s = path.read_text()
    assert s.count(token) == 1, token
    path.write_text(s.replace(token, code + token))


before("winter.rs", "    pub bare_rain: bool,", "    pub snow_m:f64,\n")
before("winter.rs", "        let mut bare_rain =", "        let mut snow_m=0_f64;\n")
before(
    "winter.rs",
    "            if let (Some(column), Some(heat))",
    "            snow_m+=frozen as f64;\n",
)
before("winter.rs", "            bare_rain,", "            snow_m,\n")
before(
    "driver.rs",
    "            let mut winter_input = false;",
    "            let mut snow_m=0_f64;\n",
)
before(
    "driver.rs",
    "                hourly = release.hourly;",
    "                snow_m=release.snow_m;\n",
)
before(
    "driver.rs",
    "            let natural_m: Depth =",
    """            if snow_m!=0. || pack.depth!=0. || pack.pending_m()!=0. || winter_trace!=0. {
                println!("N,{},{julian},{},{snow_m},{},{},{}",d.year,index+1,pack.depth,pack.pending_m(),winter_trace);
            }
""",
)
if __name__ == "__main__":
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=root, check=True)

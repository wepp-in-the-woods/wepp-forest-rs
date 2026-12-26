"""Add daily overlap counters only to an archived scratch build of Forest."""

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
        "Cargo.toml",
        "Cargo.lock",
        "third_party",
        "examples",
        "src",
    ],
    stdout=subprocess.PIPE,
) as pipe:
    subprocess.run(["tar", "-x", "-C", root], stdin=pipe.stdout, check=True)
    assert pipe.wait() == 0


def before(module, marker, add):
    path = root / "src/continuous" / module
    text = path.read_text()
    assert text.count(marker) == 1
    path.write_text(text.replace(marker, add + marker))


before("winter.rs", "    pub bare_rain: bool,", "    pub audit: [f64; 15],\n")
before(
    "winter.rs",
    "        let mut bare_rain =",
    """        let mut audit = [0_f64; 15];
        let opening = self.swe() as f64;
        audit[0] = opening;
""",
)
before(
    "winter.rs",
    "                let r = column.step(",
    """                let prior = column.swe_m() as f64;
""",
)
before(
    "winter.rs",
    "                self.depth = column.depth_m();",
    """                let rain_mm = rain as f64 * 1000.;
                let has_snow = prior > 0.;
                audit[1] += frozen as f64;
                audit[2] += rain as f64;
                if has_snow {
                    audit[3] += rain_mm;
                    if opening > 0. { audit[4] += rain_mm; }
                    if column.swe_m() > 0. { audit[5] += rain_mm; }
                    if prior >= 0.001 { audit[6] += rain_mm; }
                    if prior >= 0.01 { audit[7] += rain_mm; }
                    if prior >= 0.05 { audit[8] += rain_mm; }
                    if prior >= 0.10 { audit[9] += rain_mm; }
                    if rain > 0. {
                        audit[10] += r.melt_m;
                        audit[11] += r.refreeze_m;
                    }
                    audit[12] += rain_mm * day.vwind;
                    audit[13] += rain_mm * day.tdpt;
                    if frozen == 0. { audit[14] += rain_mm; }
                }
""",
)
before("winter.rs", "            bare_rain,", "            audit,\n")
before(
    "driver.rs",
    "                hourly = release.hourly;",
    """                if d.year >= 1995 && (d.year < 2003 || (d.year == 2003 && julian <= 272)) {
                    let a = release.audit;
                    if a[2] > 0. || a[1] > 0. {
                        print!("{},{julian},{}",d.year,index+1);
                        for x in a { print!(",{x}"); }
                        println!(",{}",pack.swe());
                    }
                }
""",
)
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=root, check=True)

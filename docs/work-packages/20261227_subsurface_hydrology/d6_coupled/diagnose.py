"""Localize the HBP rejection without suppressing any parser check."""

import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
w = Path(sys.argv[1]).resolve()
m = w / "reader"
shutil.copytree(w / "candidate/model", m)
f = (
    m
    / "third_party/openwepp/crates/openwepp-input-contract/src/parsers/hbp/payload_validator.rs"
)
s = f.read_text()
s = s.replace(
    "        validate_intervals(\n",
    """        eprintln!("DATE,{},{}",header.calendar_year,header.julian_day);
        validate_intervals(
""",
)
s = s.replace(
    "        a.is_finite() && b.is_finite() && (a - b).abs() <= (144.",
    """        if (a-b).abs() > 864.*f64::EPSILON*a.max(b) {eprintln!("MISMATCH,{a:e},{b:e}");}
        a.is_finite() && b.is_finite() && (a - b).abs() <= (144.""",
)
s = s.replace(
    "            return Err(bad());\n        }\n    }\n    let v = water",
    """            eprintln!("HOUR,{h},{:?},{},{}",chunk,water[h],mass[h]);
            return Err(bad());
        }
    }
    let v = water""",
)
s = s.replace(
    "if !matches(rows.iter().map(|r| r[1 + k]).sum(), v * c) {",
    """if !matches(rows.iter().map(|r| r[1 + k]).sum(), v * c) {
            eprintln!("CLASS,{k},{v:e},{c:e}");""",
)
f.write_text(s)
subprocess.run(
    [
        "cargo",
        "build",
        "--locked",
        "--offline",
        "-p",
        "wepp-forest-input-contract",
        "--release",
    ],
    cwd=m,
    check=True,
)
deps = m / "target/release/deps"
lib = max(
    deps.glob("libwepp_forest_input_contract-*.rlib"), key=lambda f: f.stat().st_mtime
)
subprocess.run(
    [
        "rustc",
        "--edition=2024",
        "-O",
        here.parent / "d5_sensitivity/hours.rs",
        "-L",
        f"dependency={deps}",
        "--extern",
        f"openwepp_input_contract={lib}",
        "-o",
        w / "inspect",
    ],
    check=True,
)
path = w / "two_year/flux/blackwood/61/D/candidate/hills/61/H61.hbp"
with (w / "reject.log").open("w") as f:
    result = subprocess.run(
        [w / "inspect", path], check=False, stderr=f, stdout=subprocess.DEVNULL
    )
assert result.returncode and "HbpE015" in (w / "reject.log").read_text()
log = (w / "reject.log").read_text()
assert "DATE,1981,355\nMISMATCH,3.2320956e-314,3.23209564e-314\nHOUR,1," in log

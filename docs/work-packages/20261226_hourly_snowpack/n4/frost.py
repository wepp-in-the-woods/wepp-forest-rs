"""From a fresh instrument.py build, check soil stocks bracketing frost."""

import csv
import subprocess
import sys
from pathlib import Path

work, root = [Path(v).resolve() for v in sys.argv[1:3]]
path = root / "src/continuous/driver.rs"
code = path.read_text()
for token, extra in [
    (
        "            if let Some(input) = input {",
        """
            let before_frost=soil::stock(column)+frost.as_ref().map_or(0.,|f|f64::from(f.thaw_storage()));
""",
    ),
    (
        "                    f.finish(column);",
        """
                    f.finish(column);
                    let after_frost=soil::stock(column)+f64::from(f.thaw_storage());
                    let area=area as f64;
                    eprintln!("F,{},{julian},{area},{before_frost},{after_frost},{}",d.year,(after_frost-before_frost)*area);
""",
    ),
]:
    assert code.count(token) == 1
    code = code.replace(token, extra + (token if "if let" in token else ""))
path.write_text(code)
subprocess.run(["cargo", "build", "--locked", "--release"], cwd=root, check=True)
with (work / "runs.csv").open() as f:
    for row in csv.DictReader(f):
        folder = work / row["id"]
        key = row["key"]
        if (folder / key / "interchange/H.wat.parquet").exists():
            continue
        with (folder / (key + ".frost")).open("xb") as log:
            outcome = subprocess.run(
                [
                    root / "target/release/wepp-forest-rs",
                    "hillslopes",
                    "probe-" + key,
                    key + ".toml",
                    "--threads",
                    "1",
                ],
                cwd=folder,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
            assert outcome.returncode

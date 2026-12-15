"""Trace daily channel sources in an isolated Rust build, then compare every standard output."""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root, cal, work = map(lambda x: Path(x).resolve(), sys.argv[1:])
build = work / "build"
build.mkdir(parents=True)
for name in ["Cargo.toml", "Cargo.lock"]:
    shutil.copyfile(root / name, build / name)
for name in ["src", "third_party", "examples"]:
    shutil.copytree(root / name, build / name)
file = build / "src/channel.rs"
source = file.read_text()


def replace(a, b):
    global source
    assert source.count(a) == 1
    source = source.replace(a, b)


replace(
    "for (day_index,",
    'let mut record = BufWriter::new(fs::File::create(std::env::var("REACH_TRACE")?)?);\n    for (day_index,',
)
key = "let year = d.year;\n            if let (Some(log)"
replace(
    key,
    """let year = d.year;
            writeln!(record,"{year},{j},{element},{},{},{},{inlet_sediment},{},{},{},{},{volume},{peak}",
                state.geometry.length, state.geometry.slope, state.area,
                sediment.detached_kg,sediment.deposited_kg,sediment.export_kg,
                sediment.downstream_mass_kg.iter().sum::<f64>())?;
            if let (Some(log)""",
)
file.write_text(source)
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=build, check=True)
cases = {"uniform": cal / "widths/k1_s19", "gradient": cal / "armor/head19_end50_Kdiv1"}


def run(name):
    src = cases[name]
    out = work / name
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    env["REACH_TRACE"] = str(work / (name + ".csv"))
    subprocess.run(
        [
            build / "target/release/wepp-forest-rs",
            "watershed",
            src / "runs/pw0.run",
            out,
            "--threads",
            "4",
        ],
        env=env,
        check=True,
    )
    subprocess.run(["diff", "-rq", src / "routed", out], check=True)
    print(name, "matched", flush=True)


with ThreadPoolExecutor(2) as pool:
    list(pool.map(run, cases))

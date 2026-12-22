"""Observe inlet amounts and R3 provenance in a pinned scratch checkout."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import PAIRS, route

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
from build import change

PIN = "a07022444f60f83fd30004c7d3a468e2e2357c20"


def build(root, *, pin=PIN, check=HERE / "check.rs", count=3):
    tree = root / "src"
    tree.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            pin,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "examples",
            "docs",
            "tests",
        ],
        stdout=subprocess.PIPE,
    ) as git:
        subprocess.run(["tar", "-xC", tree], stdin=git.stdout, check=True)
        assert git.wait() == 0
    water = tree / "src/channel.rs"
    storage = tree / "src/channel_storage.rs"
    change(water, "struct RoutedDay {", "struct RoutedDay { observed: [f64; N],")
    change(
        water,
        "let flux = state.water.step_on_grid(",
        "let observed=sources.amounts; let flux = state.water.step_on_grid(",
    )
    change(water, "            RoutedDay {\n", "            RoutedDay { observed,\n")
    change(water, "let RoutedDay {", "let RoutedDay { observed: _,")
    change(
        water,
        "let mut delivery = if trace_hills",
        f"let mut previous=[(0_f32,0_f64);{count}]; let mut delivery = if trace_hills",
    )
    anchor = "        if let Some(router) = &mut pollutants {\n            router"
    change(
        water,
        anchor,
        "        interval::storage::check_join(d.year,julian,day_index,&passes,&channels,&results,&mut previous);\n"
        + anchor,
    )
    change(
        storage,
        "struct History {",
        "struct History { observed: Vec<([Load;5],[Load;5])>,",
    )
    change(
        storage,
        "            loads: Vec::new(),",
        "            observed: Vec::with_capacity(N), loads: Vec::new(),",
    )
    anchor = "Ok((step, rows.each_ref().map(|r| r.outgoing)))"
    change(
        storage,
        anchor,
        "self.observed.push((input,rows.each_ref().map(|r| r.outgoing))); " + anchor,
    )
    with storage.open("a") as f:
        f.write(check.read_text())
    if Path("target/release").is_dir():
        shutil.copytree("target/release", tree / "target/release")
    subprocess.run(
        ["cargo", "build", "--release", "--offline", "--locked"], cwd=tree, check=True
    )
    return tree / "target/release/wepp-forest-rs"


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    binary = build(root)
    with ThreadPoolExecutor(2) as pool:
        list(
            pool.map(lambda pair: route(root / str(pair[0]), binary, "probe", 8), PAIRS)
        )

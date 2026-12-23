"""Isolate the two measured timing differences on the existing three-reach fixture."""

import csv
import shutil
import subprocess
import sys
from pathlib import Path

root, fixture = (Path(x).resolve() for x in sys.argv[1:])
if not __debug__:
    raise SystemExit("Enable assertions")
site = root / "network"
site.mkdir()
for f in [*fixture.glob("w.*"), fixture / "chan.inp"]:
    shutil.copy(f, site)
shutil.copytree(fixture / "runs", site / "runs")
(site / "passes").mkdir()
shutil.copy(fixture / "passes/H2.hbp", site / "passes")
shutil.copy(root / "clean/check/1143/out/H1.hbp", site / "passes")
ws = site / "ws.toml"
ws.write_text(
    (fixture / "ws.toml")
    .read_text()
    .replace("[outputs]", "[outputs]\noutlet_timing = true")
)
tree = site / "tree"
shutil.copytree(root / "clean/tree", tree)
channel = tree / "src/channel.rs"
old = "hill_hours[slot] = passes.get(index, day_index).hours;"
assert channel.read_text().count(old) == 1
source = old + "\n"
with (root / "timing_fields.csv").open() as f:
    for row in csv.DictReader(f):
        assert row["id"] == "1143"
        source += f"""
            if id==1 && day_index+1=={row["day"]} {{
                assert_eq!(hill_hours[slot], {row["tcs_h"]}_f32);
                hill_hours[slot]={row["prior_tcs_h"]}_f32;
                eprintln!("RESTORED day={{}}",day_index+1);
            }}"""
channel.write_text(channel.read_text().replace(old, source))
subprocess.run(
    ["cargo", "build", "--release", "--locked", "--offline", "-j", "6"],
    cwd=tree,
    check=True,
)
for name, exe in [
    ("candidate", root / "clean/model"),
    ("restored", tree / "target/release/wepp-forest-rs"),
]:
    with (site / (name + ".log")).open("w") as log:
        subprocess.run(
            [exe, "watershed", ws, site / name, "--threads", "1"],
            check=True,
            stderr=log,
        )
assert [
    x
    for x in (site / "restored.log").read_text().splitlines()
    if x.startswith("RESTORED ")
] == ["RESTORED day=14", "RESTORED day=1590"]

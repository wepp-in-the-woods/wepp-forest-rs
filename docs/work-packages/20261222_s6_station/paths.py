"""Trace the winning reach for each of the two paired network reports."""

import subprocess
import sys
from pathlib import Path

from station import sub

# isort: split
from consumers import read, save, timing


def products_at(path):
    return {
        str(p.relative_to(path)): timing.digest(p)
        for p in path.rglob("*")
        if p.is_file()
    }


if not __debug__:
    raise SystemExit("Enable assertions")
root = Path(sys.argv[1]).resolve()
site = root / "network"
tree = site / "tree"
channel = tree / "src/channel.rs"
sub(
    tree / "src/channel_tc.rs",
    "    hill_hours: f32,",
    "    pub(super) hill_hours: f32,",
)
sub(tree / "src/channel_tc.rs", "    length_m: f32,", "    pub(super) length_m: f32,")
rows = []
days = [int(r["day"]) for r in read(root / "timing_fields.csv")]
sub(
    channel,
    "                    paths.push(path);",
    """
                    if DAYS.contains(&(day_index+1)) {
                        eprintln!("PATH {} {} {} {} {}",day_index+1,channel_id,path.hours,path.hill_hours,path.length_m);
                    }
                    paths.push(path);""".replace("DAYS", str(days)),
)
for name in ["restored", "candidate"]:
    if name == "candidate":
        for day in days:
            sub(channel, f"if id==1 && day_index+1=={day} {{", "if false {")
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline"], cwd=tree, check=True
    )
    dest = site / (name + "-trace")
    run = subprocess.run(
        [
            tree / "target/release/wepp-forest-rs",
            "watershed",
            site / "ws.toml",
            dest,
            "--threads",
            "1",
        ],
        check=True,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert products_at(site / name) == products_at(dest)
    for line in run.stderr.splitlines():
        if line.startswith("PATH "):
            tag, day, reach, hours, hill, length = line.split()
            rows.append(
                {
                    "mode": name,
                    "day": day,
                    "reach": reach,
                    "hours": hours,
                    "hill_hours": hill,
                    "length_m": length,
                }
            )
assert len(rows) == 12
save(root / "paths.csv", rows)

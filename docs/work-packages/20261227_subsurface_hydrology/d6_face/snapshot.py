"""Export the first synchronized opening. Never advance the field histories."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from geometry import stage
from panel import digest

ARCHIVE = Path("/workdir/scratch/forest-d5-thaw.eqITBd")
work = Path(sys.argv[1]).resolve()
model = work / "model"


def collect(r):
    b, h = r["basin"], r["hill"]
    base = work / "probe" / b / h
    base.mkdir(parents=True)
    (base / "runs").symlink_to(work / "decks" / b / h / "D")
    for key, value in {
        "trial": "room",
        "inflow": "same",
        "sync": "0.5 8 integrated",
    }.items():
        (base / key).write_text(value + "\n")
    (base / "study-arm").write_text("partial\n")
    with (base / "err").open("x") as f:
        subprocess.run(
            [
                model / "target/release/wepp-forest-rs",
                "hillslopes",
                base / "hills" / h,
                base / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=base,
            stderr=f,
            stdout=subprocess.DEVNULL,
            check=True,
        )
    return [
        b + "," + h + "," + line[5:]
        for line in (base / "err").read_text().splitlines()
        if line.startswith("FACE,")
    ]


for line in (HERE.parent / "d5_thaw/sources.sha256").read_text().splitlines():
    sha, file = line.split()
    assert digest(ARCHIVE / file) == sha
shutil.copytree(ARCHIVE / "model", model)
module = model / "src/continuous/coupled_soil.rs"
assert (
    digest(module) == "201f676a51737d49a24dfb3aa0d74e9dc92323cd95f824571b0d2599be7ff8b1"
)
key = '    assert!(!integrated || courant <= 0.5, "kh dt={courant}");'
s = module.read_text()
assert s.count(key) == 1
module.write_text(
    s.replace(
        key,
        """
    for (j,c) in line.iter().enumerate() {
        for i in 0..c.n {
            let [guard,limit,kv,kh,v,h]=c.rates[i];
            eprintln!("FACE,{j},{i},{},{},{},{},{guard},{limit},{kv},{kh},{v},{h},{}",
                c.area,c.dz[i],c.state[i],c.source[i],c.smooth[i] as u8);
        }
    }
    std::process::exit(0);""",
    )
)
with (work / "build.log").open("w") as f:
    subprocess.run(
        ["cargo", "build", "--offline", "--locked", "--release", "-j", "8"],
        cwd=model,
        stderr=f,
        stdout=f,
        check=True,
    )
stage(work)
with (HERE.parent / "d6/panel.csv").open() as f, ThreadPoolExecutor(8) as pool:
    rows = [line for hill in pool.map(collect, csv.DictReader(f)) for line in hill]
assert len(rows) == 71485
(work / "snapshot.csv").write_text(
    "basin,hill,x,i,area,dz,state,source,guard,limit,kv,kh,v,h,same\n"
    + "\n".join(rows)
    + "\n"
)
print(digest(work / "snapshot.csv"))

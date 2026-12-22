"""Manual connected routing check. Only the archived copy emits diagnostics."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
from bench import CASES, prepare
from build import change

sys.path.insert(0, str(HERE.parent / "20261216_mr10_mr12_channel"))
import grand_lake

PIN = "2ce77b2a67d0bf8756894b8697d23cadee357512"
CASES_TO_RUN = (1143, 485, 459, 1641, "late", 1, 925, 1617, 1660)


def build(root):
    tree = root / "src"
    tree.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            PIN,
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
    src = tree / "src"
    change(
        src / "continuous/driver.rs",
        "for (bins, &volume) in",
        """
        for (i,row) in rows.iter().enumerate() {
            if row.iter().any(|&x| x!=0.) {
                eprintln!("RAW {} {} {} {:?}",d.year,julian,i+1,row);
            }
        }
        for (bins, &volume) in""",
    )
    change(
        src / "continuous/hbp.rs",
        "let padding = slot != r.day;",
        """let padding = slot != r.day;
        if !padding {
            eprintln!("HILL {} {} {} {} {} {}",r.year,r.day,f64::from(r.flux.surface),f64::from(r.flux.lateral),f64::from(r.tile_volume),f64::from(r.flux.base));
        }""",
    )
    change(
        src / "channel.rs",
        "let (local, loss) = (flux.local_m3, flux.loss_m3);\n        let mut manning = Manning::default();",
        """
        assert!(upstream_rates.is_empty() && state.hills == [0,0,1]);
        let hill = &h[2];
        eprintln!("DAY {} {} {} {} {} {}",d.year,j,f64::from(state.area),f64::from(hill.surface),f64::from(hill.lateral),f64::from(hill.base));
        if let Some(rows) = hill.intervals {
            for (i,row) in rows.iter().enumerate() {
                if row.iter().any(|&x| x!=0.) {
                    eprintln!("PASS {} {:?}",i+1,row);
                }
            }
        }
        for i in 0..N {
            if sources.amounts[i]!=0. || flux.exchange_m3[i]!=0. {
                eprintln!("IN {} {} {}",i+1,sources.amounts[i],flux.exchange_m3[i]);
            }
        }
        let (local, loss) = (flux.local_m3, flux.loss_m3);
        let mut manning = Manning::default();""",
    )
    change(
        src / "channel_interval.rs",
        "let (step, origins) = history",
        """
                if total_local.iter().any(|&x|x!=0.) {
                    eprintln!("R3 {} {:?}",i+1,total_local);
                }
                let (step, origins) = history""",
    )
    if Path("target/release").is_dir():
        shutil.copytree("target/release", tree / "target/release")
    subprocess.run(
        ["cargo", "build", "--release", "--offline", "--locked"], cwd=tree, check=True
    )
    return tree / "target/release/wepp-forest-rs"


def stage(root, idx):
    dest = root / str(idx)
    if idx == "late":
        dest.mkdir()
        grand_lake.stage(dest, "midnight")
        hill = dest / "p1.run.toml"
        hill.write_text("distributed_hydrology = true\n" + hill.read_text())
        return hill, dest / "pw0.run.toml"
    cmd, path, _ = prepare(root, dest, idx, "plain")
    hill = path.parent / "hill.toml"
    text = cmd[3].read_text()
    old = next(l for l in text.splitlines() if l.startswith("hillslope_id = "))
    number = old.split()[-1]
    hill.write_text(
        "distributed_hydrology = true\n"
        + text.replace(old, "hillslope_id = 1").replace(f'"H{number}.hbp"', '"H1.hbp"')
    )
    ws = dest / "pw0.run.toml"
    example = Path("examples/run-files").resolve()
    control = (example / "pw0.run.toml").read_text()
    for line in control.splitlines():
        if line.startswith(
            (
                "structure =",
                "channel =",
                "management =",
                "slope =",
                "soil =",
                "chaninp =",
                "pmetpara =",
            )
        ):
            name = line.split('"')[1]
            control = control.replace(
                '"' + name + '"', '"' + str((example / name).resolve()) + '"'
            )
    control = control.replace("[inputs]", '[inputs]\ngwcoeff = "runs/gwcoeff.txt"')
    (climate,) = path.parent.glob("*.cli")
    control = control.replace('"p1.cli"', '"' + str(climate) + '"')
    ws.write_text(control.replace("years = 1", "years = " + CASES[idx]["years"]))
    return hill, ws


def execute(binary, args, log):
    with log.open("xb") as stream:
        subprocess.run([binary, *args, "--threads", "1"], stderr=stream, check=True)


def run(root, probe, idx):
    hill, ws = stage(root, idx)
    dest = root / str(idx)
    output = dest / "output"
    execute(probe, ["hillslopes", output, hill], dest / "hill.log")
    print(idx, "hill", flush=True)
    execute(probe, ["watershed", ws, output], dest / "reach.log")
    print(idx, "routed", flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    binary = build(root)
    print("probe", hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)
    with ThreadPoolExecutor(7) as pool:
        list(pool.map(lambda i: run(root, binary, i), CASES_TO_RUN))

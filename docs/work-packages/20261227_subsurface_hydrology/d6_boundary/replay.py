"""Install the producer repair and a passive surface ledger in an isolated D6 build."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from build import sub
from panel import digest

ARC = Path("/workdir/scratch/forest-coupled.JQmX9iGq")
DIA = Path("/workdir/scratch/forest-d6-diagnostic.iQ0mPSZC")


def build(w):
    m = w / "model"
    shutil.copytree(ARC / "candidate/model", m, ignore=shutil.ignore_patterns("target"))
    src = m / "src/continuous"
    assert (
        digest(src / "scheduled.rs")
        == "56fafb7a7de3e56cf10aee852ee0579814a9067c29378ddc8db1c8516b736e07"
    )
    assert (
        digest(src / "coupled_soil.rs")
        == "13c64a510cc0fdb5d9094728308bde37dc74b99913010e19ba1e7d1bcc4780ff"
    )
    rel = "src/continuous/erosion/timed/distributed.rs"
    assert (m / rel).read_bytes() == subprocess.check_output(
        ["git", "show", "6f09ce43:" + rel]
    )
    (m / rel).write_bytes(subprocess.check_output(["git", "show", "59eea6c3:" + rel]))
    p = src / "scheduled.rs"
    p.write_text(
        sub(
            p.read_text(),
            "&station.arrivals, outlet, hourly::Recording::Sparse,post",
            "&station.arrivals, outlet, hourly::Recording::Sparse,day,post",
        )
    )
    p = src / "hourly.rs"
    pre, s = p.read_text().split("pub async fn synchronized(")
    s = sub(
        s,
        "        mut post: impl",
        "        trace: Option<(i32,i32,usize)>,\n        mut post: impl",
    )
    s = sub(
        s,
        "        surface.accept(accepted_m3, area);",
        """        let mut initial=surface.mean();
        let mut received=[opening.direct_m3,opening.return_m3];
        let mut last_reinf=0.;
        let mut last_capture=0.;
        surface.accept(accepted_m3, area);""",
    )
    s = sub(
        s,
        "                        accepted_m3 += a.volume();",
        """                        received[0]+=a.direct_m3;
                        received[1]+=a.return_m3;
                        accepted_m3 += a.volume();""",
    )
    s = sub(
        s,
        "                    work.room.fill(post(h,soil[h]+bypass).await);",
        """                    if let Some((1997,j @ 1..=3,i))=trace {
                        let close=surface.mean();
                        let room=work.room.iter().sum::<f64>()/(work.room.len() as f64);
                        eprintln!("TOE,{j},{i},{h},{area},{},{},{},{},{},{},{},{},{},{},{},{},{room}",
                        initial.retained_m,initial.mobile_m,received[0],received[1],partition.rain[h],soil[h],partition.direct[h],close.retained_m,close.mobile_m,reinfiltration-last_reinf,capture-last_capture,bypass);
                        initial=close;
                        last_reinf=reinfiltration;
                        last_capture=capture;
                        received=[0.;2];
                    }
                    work.room.fill(post(h,soil[h]+bypass).await);""",
    )
    p.write_text(pre + "pub async fn synchronized(" + s)
    with (w / "build.log").open("w") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--offline", "--release", "-j", "12"],
            cwd=m,
            stdout=log,
            stderr=log,
            check=True,
        )
    print(digest(m / "target/release/wepp-forest-rs"), flush=True)


def run(w, g, h):
    rel = Path(g) / "blackwood" / str(h) / "D/candidate"
    old = (DIA if h == 101 else ARC / "two_year") / rel
    base = w / rel
    base.mkdir(parents=True)
    (base / "runs").symlink_to(old / "runs")
    for k in ["study-arm", "trial", "inflow", "discharge", "layers", "sync", "stocks"]:
        if (old / k).exists():
            shutil.copyfile(old / k, base / k)
    with (base / "err").open("xb") as err:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                w / "model/target/release/wepp-forest-rs",
                "hillslopes",
                base / "hills" / str(h),
                base / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=base,
            stdout=subprocess.DEVNULL,
            stderr=err,
            check=False,
        ).returncode
    (base / "exit").write_text(str(rc) + "\n")
    print(h, g, rc, flush=True)
    assert rc == 0


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    build(w)
    with ThreadPoolExecutor(6) as pool:
        list(
            pool.map(
                lambda z: run(w, *z),
                [
                    ("flux", 61),
                    ("equal", 61),
                    ("flux", 101),
                    ("half", 101),
                    ("half_cross", 101),
                    ("flux_cross", 101),
                ],
            )
        )

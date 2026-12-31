"""Reflect only the signed discharge used for prediction at an empty divide."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import ARC, digest, sub

TRIALS = ["flux", "half", "strip", "halfstrip", "quarter"]


def install(w):
    model = w / "edge"
    shutil.copytree(
        ARC / "candidate/model", model, ignore=shutil.ignore_patterns("target")
    )
    p = model / "src/continuous/coupled_soil.rs"
    assert (
        digest(p) == "13c64a510cc0fdb5d9094728308bde37dc74b99913010e19ba1e7d1bcc4780ff"
    )
    s = sub(
        p.read_text(),
        "x>0 && x+1<count && ok(left[x-1]) && ok(right[0])",
        "x+1<count && (if x==0 {flux} else {ok(left[x-1])}) && ok(right[0])",
    )
    s = sub(
        s,
        "let stencil=[left[x-1].point(i,upstream[i]),c.point(i,opening[i]),right[0].point(i,right[0].state[i])];",
        """let center=c.point(i,opening[i]);
                    let before=if x==0 { Point{w:-center.q()/(center.area*center.k),..center} } else {left[x-1].point(i,upstream[i])};
                    let stencil=[before,center,right[0].point(i,right[0].state[i])];""",
    )
    p.write_text(s)
    with (w / "edge.log").open("w") as log:
        subprocess.run(
            [
                "cargo",
                "build",
                "--offline",
                "--release",
                "--locked",
                "-j",
                "12",
                "--target-dir",
                w / "edge-target",
            ],
            cwd=model,
            stdout=log,
            stderr=log,
            check=True,
        )
    binary = model / "replay"
    shutil.copyfile(w / "edge-target/release/wepp-forest-rs", binary)
    binary.chmod(0o755)
    assert digest(binary) != digest(
        ARC / "candidate/model/target/release/wepp-forest-rs"
    )
    print(digest(binary), flush=True)
    return binary


def run(w, binary, g, h):
    rel = Path(g) / "cedar" / str(h) / "D/candidate"
    ref = ARC / rel
    p = w / rel
    p.mkdir(parents=True)
    (p / "runs").symlink_to(ref / "runs")
    for k in ["study-arm", "trial", "inflow", "discharge", "sync"]:
        shutil.copyfile(ref / k, p / k)
    with (p / "err").open("xb") as err:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                p / "hills" / str(h),
                p / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            check=False,
            cwd=p,
            stdout=subprocess.DEVNULL,
            stderr=err,
        ).returncode
    (p / "exit").write_text(str(rc) + "\n")
    print(g, h, rc, flush=True)
    assert rc == 0


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    binary = install(w)
    with ThreadPoolExecutor(10) as pool:
        list(
            pool.map(
                lambda gh: run(w, binary, *gh),
                [(g, h) for g in TRIALS for h in [381, 681]],
            )
        )

"""Paired runtime experiment. Skip only a provably stationary whole-plane hour."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from sync_build import ARCHIVE, replace
from sync_histories import launch


def build(root):
    folder = root / "quiet"
    folder.mkdir()
    model = folder / "model"
    shutil.copytree(root / "model", model)
    module = model / "src/continuous/coupled_soil.rs"
    s = replace(
        module.read_text(),
        "steps: usize, integrated: bool) -> f64",
        "steps: usize, integrated: bool, skip:bool, quiet:&mut usize) -> f64",
    )
    marker = "    for _ in 0..steps {\n        let mut upstream"
    module.write_text(
        replace(
            s,
            marker,
            """    if skip && line.iter().all(|c|
        (0..c.n).all(|i|c.state[i]<=c.rates[i][0] && c.source[i]==0.)) {
        *quiet+=1;
        return courant;
    }
"""
            + marker,
        )
    )
    module = model / "src/continuous/scheduled.rs"
    s = replace(
        module.read_text(),
        "let mut max_courant=0_f64;",
        """let mut max_courant=0_f64;
    let skip=std::path::Path::new("shortcut").exists();
    let mut quiet=0usize;""",
    )
    s = replace(
        s,
        "soil::sweep(&mut line,steps,integrated)",
        "soil::sweep(&mut line,steps,integrated,skip,&mut quiet)",
    )
    module.write_text(
        replace(
            s,
            'if final_day {eprintln!("SYNC,',
            'if final_day {eprintln!("QUIET,{skip},{quiet}"); eprintln!("SYNC,',
        )
    )
    with (folder / "build.log").open("w") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--release", "-j", "6"],
            cwd=model,
            check=True,
            stdout=log,
            stderr=log,
        )
        print(
            hashlib.sha256(
                (model / "target/release/wepp-forest-rs").read_bytes()
            ).hexdigest(),
            file=log,
        )


def history(pair):
    root, b, skip = pair
    dst = root / "quiet" / b / str(skip)
    dst.mkdir(parents=True)
    if skip:
        (dst / "shortcut").touch()
    launch(root / "quiet", dst, "1 32 integrated", ARCHIVE / f"1-8/{b}/D-room-40")


def result(root):
    rows = []
    for b in ("blackwood", "cedar"):
        base = root / f"integrated/1-32/{b}/D-room-40"

        def trace(r):
            digest = hashlib.sha256()
            with (r / "1.err").open("rb") as f:
                for x in f:
                    if x.startswith((b"ROOT,", b"W,", b"K,", b"P,", b"G,", b"F,")):
                        digest.update(x)
            return digest.hexdigest()

        ref = trace(base)
        for skip in (False, True):
            dst = root / "quiet" / b / str(skip)
            key = trace(dst)
            assert ref == key
            for p in [
                "H1.hbp",
                "interchange/H.wat.parquet",
                "interchange/H.pass.parquet",
            ]:
                assert (base / "hills/1" / p).read_bytes() == (
                    dst / "hills/1" / p
                ).read_bytes()
            with (dst / "1.err").open("rb") as f:
                f.seek(-1024 * 1024, 2)
                lines = f.read().splitlines()
            (q,) = [l.split(b",") for l in lines if l.startswith(b"QUIET,")]
            assert (q[1] == b"true") == skip
            wall, user, system, rss = map(float, lines[-1].split()[1:])
            hours = 24 * (16802 if b == "blackwood" else 8766)
            rows.append(
                {
                    "basin": b,
                    "shortcut": skip,
                    "hours": hours,
                    "skipped": int(q[2]),
                    "cpu_s": user + system,
                    "wall_s": wall,
                    "rss_kib": rss,
                    "trace_sha256": key,
                }
            )
    pd.DataFrame(rows).to_csv(root / "quiet.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    if len(sys.argv) > 2:
        result(root)
    else:
        build(root)
        with ThreadPoolExecutor(4) as pool:
            list(
                pool.map(
                    history,
                    [
                        (root, b, s)
                        for b in ("blackwood", "cedar")
                        for s in (False, True)
                    ],
                )
            )

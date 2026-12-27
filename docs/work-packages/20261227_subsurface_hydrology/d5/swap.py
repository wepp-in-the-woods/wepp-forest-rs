"""Blackwood January diagnosis. Replace only December closing liquid."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
from build_column import replace
from planes_run import launch

COUNTS = (40, 80, 160)


def opening(root, n):
    with (root / f"D-room-{n}/1.err").open("rb") as f:
        a = np.array(
            [
                np.fromstring(x[5:], sep=",")
                for x in f
                if x.startswith(b"ROOT,1996,366,")
            ]
        )
    assert (a[:, 2] == np.arange(1, n + 1)).all()
    z = a[:, 12:].reshape(n, -1, 7)
    assert not z[:, :, 3].any()
    return z[:, :, 2]


def main(work):
    source = work / "0.5-8"
    root = source / "blackwood"
    dest = work / "mapped"
    model = dest / "model"
    shutil.copytree(source / "model", model)
    driver = model / "src/continuous/driver.rs"
    marker = "        let opening = distributed.then(|| {"
    driver.write_text(
        replace(
            driver.read_text(),
            marker,
            """        if day_index==DAY {
            let rows=std::fs::read_to_string("stocks")?;
            let mut lines=rows.lines();
            for p in &mut planes {
                let state=&mut p.state;
                let mut delta=0.;
                for l in &mut state.column.layers {
                    let mut pair=lines.next().unwrap().split_whitespace();
                    let expected:f64=pair.next().unwrap().parse()?;
                    let next:f64=pair.next().unwrap().parse()?;
                    assert_eq!(f64::from(l.st),expected);
                    assert_eq!(l.ice,0.);
                    delta+=next-expected;
                    l.st=next as Depth;
                }
                state.stored_m+=delta;
                eprintln!("SWAP,{delta}");
            }
            assert!(lines.next().is_none());
        }
""".replace("DAY", str((date(1997, 1, 1) - date(1980, 1, 1)).days))
            + marker,
        )
    )
    with (dest / "build.log").open("w") as f:
        subprocess.run(
            ["cargo", "build", "--release", "--locked", "-j", "8"],
            cwd=model,
            check=True,
            stdout=f,
            stderr=f,
        )
    binary = model / "target/release/wepp-forest-rs"
    print(hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)
    stocks = {n: opening(root, n) for n in COUNTS}
    tasks = []
    for n in COUNTS:
        for h, old in stocks.items():
            case = dest / f"{n}-{h}"
            case.mkdir()
            for name in ["trial", "inflow", "study-arm", "runs"]:
                (case / name).symlink_to(root / f"D-room-{n}" / name)
            finer = np.repeat(old, max(1, n // h), axis=0)
            mapped = finer.reshape(n, -1, old.shape[1]).mean(axis=1)
            np.testing.assert_allclose(
                mapped.mean(axis=0), old.mean(axis=0), rtol=4 * n * np.finfo(float).eps
            )
            np.savetxt(
                case / "stocks", np.c_[stocks[n].ravel(), mapped.ravel()], fmt="%.17g"
            )
            ref = root / f"D-room-{n}/hills/1/H1.hbp" if h == n else None
            tasks.append((0, binary, case, 1, ref))
    with ThreadPoolExecutor(9) as pool:
        list(pool.map(launch, tasks))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

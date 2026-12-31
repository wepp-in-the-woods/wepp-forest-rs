"""Open-loop January 1 surface room interventions in full Blackwood histories."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
from instrument import BASE, PANEL, edit, sha

TASKS = list(product([80, 160], ["coarse", "fine", "mean"]))


def build(work):
    root = work / "room"
    root.mkdir()
    model = root / "model"
    shutil.copytree(PANEL / "model", model)
    src = model / "src/continuous"
    edit(
        src / "driver.rs",
        "let (day, rows, storm, q) = hourly::Timed::coupled(",
        """let (day, rows, storm, q) = hourly::Timed::coupled(
                        (d.year==1997 && julian==1).then_some(index),""",
    )
    hourly = src / "hourly.rs"
    edit(
        hourly, "pub fn coupled(", "pub fn coupled(\n        prescribed:Option<usize>,"
    )
    edit(
        hourly,
        "let mut work = Workspace::new(vec![f64::from(storage); surface.len()]);",
        """let mut work = Workspace::new(vec![f64::from(storage); surface.len()]);
        let force = |h:usize, dst:&mut [f64]| {
            if let Some(i)=prescribed {
                static ROOM:std::sync::OnceLock<Vec<f64>>=std::sync::OnceLock::new();
                let room=ROOM.get_or_init(||std::fs::read_to_string("rooms").unwrap()
                    .split_whitespace().map(|x|x.parse().unwrap()).collect());
                let m=dst.len();
                for (j,v) in dst.iter_mut().enumerate(){
                    let q=room[160*h+i*m+j];
                    eprintln!("LIMIT,{i},{j},{h},{v},{q}");
                    *v=q;
                }
            }
        };
        force(0,&mut work.room);""",
    )
    edit(
        hourly,
        "work.room.fill(post(h, soil[h] + bypass)?);",
        """work.room.fill(post(h, soil[h] + bypass)?);
                    if h+1<N {force(h+1,&mut work.room);}""",
    )
    with (root / "build.log").open("w") as log:
        subprocess.run(
            ["cargo", "build", "--release", "--locked", "-j", "10"],
            cwd=model,
            stdout=log,
            stderr=log,
            check=True,
        )
    binary = model / "target/release/wepp-forest-rs"
    print(sha(binary), binary, flush=True)

    def room(n):
        data = np.load(work / f"event{n}.npz")
        return np.maximum(
            data["cap"][:, :, :2] - data["ice"][:, :, :2] - data["stock"][:, :, :2], 0
        ).sum(2)

    fine = room(160)
    choices = {
        "coarse": room(80).repeat(2, axis=1),
        "fine": fine,
        "mean": fine.reshape(24, 80, 2).mean(2).repeat(2, axis=1),
    }

    def run(task):
        n, key = task
        dest = root / f"{n}-{key}"
        dest.mkdir()
        old = PANEL / "blackwood" / f"D-room-{n}"
        shutil.copytree(old / "runs", dest / "runs")
        for name in ["trial", "inflow", "study-arm"]:
            shutil.copyfile(old / name, dest / name)
        np.savetxt(dest / "rooms", choices[key], fmt="%.17g")
        with (dest / "1.err").open("xb") as err, (dest / "1.log").open("xb") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    binary,
                    "hillslopes",
                    dest / "hills/1",
                    dest / "runs/p1.run.toml",
                    "--threads",
                    "1",
                ],
                cwd=dest,
                stderr=err,
                stdout=log,
                check=True,
            )
        print(task, "finished", flush=True)

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(run, TASKS))


def reduce(work):
    import pandas as pd

    sys.path.insert(0, str(BASE / "d5"))
    from trace import read

    from inspect_planes import audit, load

    rows = []
    for n, key in TASKS:
        dest = work / "room" / f"{n}-{key}"
        old = PANEL / "blackwood" / f"D-room-{n}"
        base = pd.read_parquet(old / "summary.parquet")
        x, e, _, meta = load(
            dest,
            {"basin": "blackwood", "hill": 1, "mode": "D", "soil_cells": n},
            work / "room",
        )
        check = audit(dest, n, 8, 0.5, "D")
        pd.testing.assert_frame_equal(
            base.loc[:"1996"], x.loc[:"1996"], check_freq=False, check_exact=True
        )
        with (dest / "1.err").open("rb") as f:
            q = np.array(
                [
                    np.fromstring(line[6:], sep=",")
                    for line in f
                    if line.startswith(b"LIMIT,")
                ]
            )
        assert len(q) == 24 * 160
        idx = (q[:, 2] * 160 + q[:, 0] * (160 // n) + q[:, 1]).astype(int)
        assert np.array_equal(np.sort(idx), np.arange(3840))
        assert np.array_equal(q[:, 4], np.loadtxt(dest / "rooms").ravel()[idx])
        raw = read(dest / "1.err", n, True)
        intake = raw["K"][:, :, 0] * 1000
        returned = raw["F"][:, :, 1] * 1000
        gap = q[:, 4] - q[:, 3]
        if (n, key) in [(80, "coarse"), (160, "fine")]:
            assert not gap.any(), (dest, abs(gap).max())
            for path in [
                "H1.hbp",
                "interchange/H.wat.parquet",
                "interchange/H.pass.parquet",
            ]:
                assert sha(old / "hills/1" / path) == sha(dest / "hills/1" / path)
        event = e["1997-01-01"]
        t = x.loc["1997-01-01"]
        np.testing.assert_allclose(
            event.sum(0),
            t[["surface", "lateral"]],
            rtol=5 * np.finfo("f").eps,
            atol=24e-6 / 12800,
        )
        rows.append(
            dict(
                n=n,
                room=key,
                limit_change=gap.sum() * 1000 / 160,
                max_abs_limit=abs(gap).max() * 1000,
                intake=intake.sum() / n,
                band20=intake[:, n // 4 : n // 2].sum() / n,
                band40=intake[:, n // 2 : 3 * n // 4].sum() / n,
                returned=returned.sum() / n,
                centroid=np.average(np.arange(24) + 0.5, weights=event[:, 0]),
                day=event[:, 0].sum(),
                peak=event[:, 0].max(),
                lateral=event[:, 1].sum(),
                week=x.loc["1997-01-01":"1997-01-07", "surface"].sum(),
                soil=t.soil,
                sha=sha(dest / "rooms"),
                **meta,
                **check,
            )
        )
    pd.DataFrame(rows).to_csv(work / "rooms.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    (build if sys.argv[2] == "run" else reduce)(Path(sys.argv[1]).resolve())

"""Scratch diagnostics for January 1997. Parent files are read only."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
from flood_replay import ARCHIVE, BIN, BINS, HILLS, digest, path, run, verify

DAY = (date(1997, 1, 1) - date(1980, 1, 1)).days


def build(w, a):
    model = w / a / "model"
    shutil.copytree(ARCHIVE / a / "model", model)
    src = model / "src/continuous"
    driver = src / ("driver.rs" if a == "legacy" else "scheduled.rs")
    text = driver.read_text()
    parent = (ARCHIVE / "candidate/model/src/continuous/scheduled.rs").read_text()
    i = parent.index("        if day_index==6210")
    assert DAY == 6210
    j = parent.index("        let opening = distributed.then", i)
    if a == "legacy":
        anchor = "        let opening = distributed.then"
        assert text.count(anchor) == 1
        flag = """        soil::CHECK_95.with(|c|c.set(day_index==6210 && std::path::Path::new("bypass95").exists()));
"""
        text = text.replace(anchor, parent[i:j] + flag + anchor)
        soil = src / "soil.rs"
        s = soil.read_text()
        key = "            self.down[i]=f64::from(sep);"
        assert s.count(key) == 1
        s = s.replace(
            key,
            """            // Diagnostic only. Compare the continuous unsaturated branch
            // at the unchanged state, including its available-water cap.
            let sep = if hourly && !bottom && fx == 1. && CHECK_95.with(|c|c.get()) {
                let alt=(f64::from(sat).powf(f64::from(l.hk)) as Depth).clamp(0.002,1.);
                (3600. * alt * k).min(vv)
            } else { sep };
"""
            + key,
        )
        soil.write_text(
            s
            + "\nthread_local!{pub(super) static CHECK_95:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}\n"
        )
    key = "                transfer.direct_m2 = partition.direct.map"
    assert text.count(key) == 1
    text = text.replace(
        key,
        """                if log_layers && matches!((d.year,julian),(1996,336..=366)|(1997,1..=7)) {
                    for h in 0..24 {
                        eprintln!("ACCEPT,{},{},{},{},{},{},{},{},{},{}",d.year,julian,h+1,
                            partition.rain[h],partition.direct[h],return_depths[h],
                            partition.soil[h],capacity,ks,suction);
                    }
                }
"""
        + key,
    )
    driver.write_text(text)
    with (w / a / "build.log").open("xb") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--offline", "--release", "-j", "8"],
            cwd=model,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    (w / a / "binary").write_text(digest(w / a / BIN) + "\n")


def profile(w, h, a):
    home = path(w, "source", h, a)
    rows = [
        np.fromstring(line[5:], sep=",")[12:].reshape(-1, 7)
        for line in (home / "err").read_text().splitlines()
        if line.startswith("ROOT,1996,366,1,")
    ]
    [x] = rows
    assert (x[:, 3] == 0).all()
    return x


def cases(w):
    for h in HILLS:
        for a in BINS:
            p = profile(w, h, a)
            q = profile(w, h, "candidate" if a == "legacy" else "legacy")
            np.testing.assert_array_equal(p[:, [0, 4, 5, 6]], q[:, [0, 4, 5, 6]])
            layers = len(p)
            assert layers == (6 if h == 101 else 3)
            choices = {
                "self": [],
                "all": list(range(layers)),
                "top": [0, 1],
                "deep": list(range(2, layers)),
            }
            if h == 101:
                choices.update(mid=[2], below400=[3, 4, 5])
            if a == "legacy":
                choices["bypass"] = []
            for name, indices in choices.items():
                end = p[:, 2].copy()
                end[indices] = q[indices, 2]
                assert (end >= 0).all() and (
                    end <= p[:, 6].astype("f").astype(float)
                ).all()
                yield (
                    name,
                    h,
                    a,
                    "".join(f"{x} {y}\n" for x, y in zip(p[:, 2], end, strict=True)),
                )


def main(w, stage):
    verify()
    if stage == "build":
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda a: build(w, a), BINS))
        return
    with ThreadPoolExecutor(12) as pool:
        jobs = []
        for name, h, a, stocks in cases(w):
            assert digest(w / a / BIN) == (w / a / "binary").read_text().strip()
            jobs.append(pool.submit(run, w, name, h, a, w / a / BIN, stocks))
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2])

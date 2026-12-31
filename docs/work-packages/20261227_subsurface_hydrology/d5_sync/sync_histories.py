"""Single-worker synthetic histories only. All writes stay in a new scratch tree."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from sync_build import ARCHIVE, BASE

sys.path.insert(0, str(BASE / "d5"))
from half import tasks
from planes_run import home, jobs
from swap import COUNTS, opening


def extra():
    for b in ("blackwood", "cedar"):
        yield b, 1, 32, "D", 40, False
        for k in (16, 32, 60):
            yield b, 0.5, k, "D", 160, False


def interaction():
    for b in ("blackwood", "cedar"):
        for k in (16, 32):
            for n in (80, 40):
                yield b, 0.5, k, "D", n, False


def controls():
    for b in ("blackwood", "cedar"):
        yield b, 1, 8, "D", 40, False
        yield b, 0.5, 8, "D", 160, False


def launch(work, dst, spec, src):
    binary = work / "model/target/release/wepp-forest-rs"
    assert "Finished" in (work / "build.log").read_text()
    assert (work / "build.log").read_text().splitlines()[-1] == hashlib.sha256(
        binary.read_bytes()
    ).hexdigest()
    shutil.copytree(src / "runs", dst / "runs")
    for key, val in [("trial", "room"), ("study-arm", "partial"), ("inflow", "same")]:
        assert (src / key).read_text().strip() == val
        shutil.copyfile(src / key, dst / key)
    (dst / "sync").write_text(spec + "\n")
    with (dst / "1.err").open("xb") as err, (dst / "1.log").open("xb") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                dst / "hills/1",
                dst / "runs/p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=dst,
            stderr=err,
            stdout=log,
            check=True,
        )
    print("finished", dst, flush=True)


def history(work, j, arm):
    b, t, k, m, count, repeat = j
    src = home(ARCHIVE, (b, t, 8, m, count, repeat))
    dst = home(work / arm, j)
    dst.mkdir(parents=True)
    launch(work, dst, f"{t} {k} {arm}", src)


def crossed(work):
    folder = work / "integrated"
    source = folder / "0.5-8/blackwood"
    prior = {n: opening(source, n) for n in COUNTS}

    def replay(pair):
        n, h = pair
        old = prior[h]
        finer = np.repeat(old, max(1, n // h), axis=0)
        mapped = finer.reshape(n, -1, old.shape[1]).mean(axis=1)
        np.testing.assert_allclose(
            mapped.mean(axis=0),
            old.mean(axis=0),
            rtol=4 * n * np.finfo(float).eps,
            atol=0,
        )
        case = folder / "mapped" / f"{n}-{h}"
        case.mkdir(parents=True)
        np.savetxt(
            case / "stocks", np.c_[prior[n].ravel(), mapped.ravel()], fmt="%.17g"
        )
        ref = source / f"D-room-{n}"
        launch(work, case, "0.5 8 integrated", ref)
        if h == n:
            assert (ref / "hills/1/H1.hbp").read_bytes() == (
                case / "hills/1/H1.hbp"
            ).read_bytes()

    with ThreadPoolExecutor(9) as pool:
        list(pool.map(replay, [(n, h) for n in reversed(COUNTS) for h in COUNTS]))


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    mode = sys.argv[2]
    if mode == "cross":
        crossed(work)
    else:
        arm = "cascade" if mode == "controls" else "integrated"
        cases = {
            "interaction": list(interaction()),
            "controls": list(controls()),
            "planes": list(jobs()) + tasks() + list(extra()),
        }[mode]
        with ThreadPoolExecutor(38) as pool:
            list(pool.map(lambda j: history(work, j, arm), cases))

"""Full uninterrupted plane histories. No substitutions or retries in place."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d1"))
from observe import FINE, PLANES, SNOW

sys.path.insert(0, str(SNOW / "invariance"))
from expand import expand, launch


def jobs():
    for basin in ("blackwood", "cedar"):
        for t, n, m, count in [
            (1, 120, "D", 40),
            (1, 60, "D", 40),
            (1, 8, "D", 80),
            (1, 16, "D", 40),
            (1, 4, "D", 40),
            (1, 8, "D", 40),
            (1, 8, "D", 20),
            (2, 8, "D", 20),
            (2, 8, "D", 40),
            (2, 8, "S", 40),
        ]:
            yield basin, t, n, m, count, False
            if count == 40 and t == 2:
                yield basin, t, n, m, count, True


def home(work, j):
    b, t, n, m, count, repeat = j
    return work / f"{t}-{n}" / b / (f"{m}-room-{count}" + ("-repeat" if repeat else ""))


def launch_one(work, j):
    b, _t, _n, m, count, repeat = j
    dst = home(work, j)
    binary = dst.parents[1] / "model/target/release/wepp-forest-rs"
    assert "Finished" in (dst.parents[1] / "build.log").read_text()
    if repeat:
        expand(PLANES / b / f"{m}-room-4", dst, 2)
    else:
        src = (FINE if count == 80 else PLANES) / b / dst.name
        dst.mkdir(parents=True)
        for name in ("inflow", "trial", "study-arm", "runs"):
            (dst / name).symlink_to(src / name)
    try:
        launch((0, binary, dst, 1, None))
    except subprocess.CalledProcessError:
        print("FAILED", j, flush=True)
        return False
    return True


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(24) as pool:
        ok = list(pool.map(lambda job: launch_one(work, job), jobs()))
    print(sum(ok), len(ok))

"""Build isolated diagnostic copies and replay the bounded histories only."""

import hashlib
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_spatial_convergence"))
from study import CASES

# isort: split
# The spatial study installs the W06 and A05 import paths.
from bench import prepare
from build_water import change, instrument
from observe import extra

PIN = "5f22b46fe2ec157f0e53c503d37643a1630f8e8c"


def build(root, divisor, *, pin=PIN):
    dest = root / str(divisor)
    dest.mkdir()
    paths = [
        "Cargo.toml",
        "Cargo.lock",
        "src",
        "third_party",
        "docs",
        "examples",
        "tests",
    ]
    with subprocess.Popen(
        ["git", "archive", pin, *paths], stdout=subprocess.PIPE
    ) as git:
        subprocess.run(["tar", "-xC", dest], stdin=git.stdout, check=True)
        assert git.wait() == 0
    src = dest / "src/continuous"
    instrument(src)
    extra(src)
    if divisor != 1:
        change(
            src / "wave.rs",
            "left.min(dx / speed)\n            } else {\n                left",
            f"left.min(dx / speed / {divisor}.)\n            }} else {{\n                left",
        )
        change(
            src / "wave.rs",
            "assert!(elapsed + step > elapsed,",
            f"let step = step.min(60. / {divisor}.);\n            assert!(elapsed + step > elapsed,",
        )
    change(
        src / "hourly.rs",
        "pub elapsed_s: f64,",
        "pub elapsed_s: f64, pub longest_s: f64,",
    )
    change(
        src / "hourly.rs",
        "history.elapsed_s += step;",
        "history.elapsed_s += step; history.longest_s = history.longest_s.max(step);",
    )
    change(
        src / "driver.rs",
        "transfer.audit.plane(",
        'eprintln!("CLOCK {} {} {} {} {} {}",d.year,julian,index+1,h.water_steps,h.elapsed_s,h.longest_s); transfer.audit.plane(',
    )
    if Path("target/release").is_dir():
        shutil.copytree("target/release", dest / "target/release")
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline", "-j", "10"],
        cwd=dest,
        check=True,
    )
    binary = dest / "target/release/wepp-forest-rs"
    print("built", divisor, hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)
    return binary


def run(root, binary, divisor, idx):
    dest = root / "runs" / str(idx) / str(divisor)
    cmd, path, env = prepare(root, dest, idx, "plain")
    cmd[0] = binary
    trial = path.parent / "distributed.toml"
    trial.write_text("distributed_hydrology = true\n" + cmd[3].read_text())
    cmd[3] = trial
    start = time.monotonic()
    with (dest / "log").open("wb") as log:
        result = subprocess.run(cmd, cwd=path.parent, env=env, stderr=log, check=False)
    print(
        idx, divisor, result.returncode, round(time.monotonic() - start, 3), flush=True
    )
    result.check_returncode()


def series(root, divisor):
    binary = build(root, divisor)
    with ThreadPoolExecutor(5) as pool:
        jobs = [
            pool.submit(run, root, binary, divisor, idx)
            for idx in sorted(CASES, key=lambda i: i not in (485, 1143))
        ]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda d: series(Path(sys.argv[1]).resolve(), d), (4, 2, 1)))

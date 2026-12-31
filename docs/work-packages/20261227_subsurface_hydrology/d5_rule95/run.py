"""D5 diagnostic. Run from repo root with project Python, fresh scratch only."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path("/workdir/scratch")
DECK = ROOT / "forest-drainage.OxzfJB/extra"
D1 = ROOT / "forest-subsurface.pMVG3G/stock"
HILLS = {"blackwood": [421, 501, 581], "cedar": [341, 421, 601]}
CASES = ["stock", "low", "high", "power", "donor", "receiver"]
OLD = """let fx = if sat >= 0.95
                || (hourly
                    && (bottom
                        || self.layers[i + 1].st + self.layers[i + 1].ice
                            >= 0.95 * self.layers[i + 1].ul as Depth))"""


def digest(p):
    with p.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def build(case):
    root = work / case
    root.mkdir()
    for item in [
        "Cargo.toml",
        "Cargo.lock",
        "src",
        "third_party",
        "examples",
        "target",
    ]:
        p = D1 / item
        if p.is_dir():
            shutil.copytree(p, root / item)
        else:
            shutil.copy2(p, root / item)
    code = root / "src/continuous/soil.rs"
    src = code.read_text()
    assert src == subprocess.check_output(
        ["git", "show", "6a39076a:src/continuous/soil.rs"], text=True
    )
    assert src.count(OLD) == 1
    if case != "stock":
        if case in ("low", "high"):
            method = "next_down" if case == "low" else "next_up"
            new = OLD.replace(
                "sat >= 0.95", f"sat >= (0.95 as Depth).{method}()"
            ).replace(
                ">= 0.95 * self.layers[i + 1].ul as Depth",
                f">= (0.95 * self.layers[i + 1].ul as Depth).{method}()",
            )
        else:
            new = {
                "donor": "let fx = if sat >= 0.95 || (hourly && bottom)",
                "receiver": OLD.replace("sat >= 0.95", "sat >= 1.0"),
                "power": "let fx = if sat >= 1.0 || (hourly && bottom)",
            }[case]
        code.write_text(src.replace(OLD, new))
        with (root / "build.log").open("w") as log:
            subprocess.run(
                ["cargo", "build", "--release", "--locked", "--offline", "-j", "5"],
                cwd=root,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
    exe = root / "target/release/wepp-forest-rs"
    print(case, "built", digest(exe), flush=True)
    return exe


def solve(case, exe, b, h, m):
    run = DECK / b / (m + "-room") / "runs" / f"p{h}.run.toml"
    path = work / case / b / m / str(h)
    path.mkdir(parents=True)
    with (path / "log").open("x") as log, (path / "err").open("x") as err:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                exe,
                "hillslopes",
                path / "output",
                run,
                "--threads",
                "1",
            ],
            cwd=path,
            stdout=log,
            stderr=err,
            check=True,
        )
    print(case, b, h, m, "done", flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    futures = []
    with ThreadPoolExecutor(6) as builders, ThreadPoolExecutor(30) as runners:
        tasks = {builders.submit(build, c): c for c in CASES}
        for t in as_completed(tasks):
            case = tasks[t]
            exe = t.result()
            for m in ["D", "S"]:
                for b, hills in HILLS.items():
                    for h in hills:
                        futures.append(runners.submit(solve, case, exe, b, h, m))
        for t in as_completed(futures):
            t.result()

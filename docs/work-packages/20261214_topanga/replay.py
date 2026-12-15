"""Run both Topanga scenarios from the raw WEPPcloud inputs in fresh folders."""

import argparse
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "20261214_cedar_calibration")
)
from forest import execute
from run import ENV, RUST

HILLS = range(1, 141)
SCENARIOS = {"burned": ".", "undisturbed": "_pups/omni/scenarios/undisturbed"}


def stage(source, root):
    runs = root / "runs"
    runs.mkdir(parents=True)
    manifest = []
    for path in sorted(source.iterdir()):
        if path.suffix == ".err":
            continue
        data = path.read_bytes()
        manifest.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
        if path.suffix == ".run":
            data = data.replace(b".pass.dat", b".hbp")
            if path.name == "pw0.run":
                data = (
                    data.replace(b"../output/pass_pw0.txt\n", b"")
                    .replace(b"../output/initcond_pw0.txt\n", b"")
                    .replace(b"pw0.str\npw0.chn\n", b"No\npw0.str\npw0.chn\npw0.imp\n")
                )
                assert data.count(b".hbp") == len(HILLS)
                assert data.splitlines()[4] == b"140" and b"pw0.imp" in data
        (runs / path.name).write_bytes(data)
    (root / "inputs.sha256").write_text("".join(manifest))
    assert set(runs.glob("p[0-9]*.run")) == {runs / f"p{i}.run" for i in HILLS}
    assert (runs / "pw0.imp").read_text().split()[1] == "0"
    print(root.name, hashlib.sha256("".join(manifest).encode()).hexdigest(), flush=True)


def hill(root, i):
    if root.name == "forest":
        if execute(root, root.parents[1] / "bin", i):
            return i
    else:
        with (
            (root / f"output/H{i}.hbp").open("wb") as out,
            (root / f"p{i}.log").open("wb") as log,
        ):
            result = subprocess.run(
                [RUST, "write-pass", f"p{i}.run", str(i), "--forest-sources"],
                cwd=root / "runs",
                env=ENV,
                check=False,
                stdout=out,
                stderr=log,
            )
        if result.returncode:
            return i
    if not (root / f"output/H{i}.hbp").stat().st_size:
        return i


def route(root, out):
    if root.name == "forest" and out == "native":
        return execute(root, root.parents[1] / "bin") is None
    with (root / f"{out}.log").open("wb") as log:
        result = subprocess.run(
            [
                RUST,
                "watershed",
                root / "runs/pw0.run",
                root / out,
                "--threads",
                "8",
                "--forest-sources",
            ],
            env=ENV,
            check=False,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    return result.returncode == 0


def run(project, workspace, jobs):
    roots = []
    for name, folder in SCENARIOS.items():
        root = workspace / name
        stage(project / folder / "wepp/runs", root)
        for engine in ["rust", "forest"]:
            target = root / engine
            shutil.copytree(root / "runs", target / "runs")
            (target / "output").mkdir()
            roots.append(target)

    failures = []
    routes = []
    with ThreadPoolExecutor(jobs) as pool, ThreadPoolExecutor(3) as routing:
        for root in roots:
            bad = [i for i in pool.map(lambda i, root=root: hill(root, i), HILLS) if i]
            print(root, "failed hills", bad, flush=True)
            if bad:
                failures.append(root)
                continue
            for out in ["native", "shared"] if root.name == "forest" else ["routed"]:
                routes.append((root, out, routing.submit(route, root, out)))
        for root, out, job in routes:
            ok = job.result()
            print(root, out, "completed", ok, flush=True)
            if not ok:
                failures.append(root / out)
    if failures:
        raise RuntimeError(failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--jobs", type=int, default=16)
    args = parser.parse_args()
    run(args.project.resolve(), args.workspace.resolve(), args.jobs)

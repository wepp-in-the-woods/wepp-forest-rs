"""Regenerate and cross-route archived 1.0.0 study inputs in fresh directories."""

import argparse
import concurrent.futures as cf
import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path

HASHES = {
    "beta_hill": "cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda",
    "beta": "9ff0f7b24adc62894299a27f892680a4d26b8e45ef8010f01f91461393626dab",
    "rust": "d96050ce4f91fd5269df6bbd4e10a5ca8a4812ab3eef06d1e8f253b7980d49a6",
}
INPUTS = {
    "black": "a007441071559087ab9b3feceabd52277271dd37738ce61041ab6d2240ea870f",
    "cedar": "c3e1d55fecfb347a5637db01e5d336213983d95680411bdc463a17fefef19f98",
}
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}


def checksum(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def execute(exe, args, cwd, log, ctrl=None, target=None):
    with (
        log.open("wb") as messages,
        (ctrl or Path(os.devnull)).open("rb") as inp,
        (target or Path(os.devnull)).open("wb") as out,
    ):
        return subprocess.run(
            [exe, *args],
            cwd=cwd,
            env=env,
            stdin=inp,
            check=False,
            stdout=out if args else messages,
            stderr=messages,
        ).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("binaries", "archive", "scratch"):
        ap.add_argument(arg, type=Path)
    ap.add_argument("--jobs", type=int, default=20)
    a = ap.parse_args()
    binary = a.binaries.resolve()
    for name, sha in HASHES.items():
        assert checksum(binary / name) == sha
    scratch = a.scratch.resolve()
    scratch.mkdir(parents=True)

    def study(site, producer):
        count = 586 if site == "black" else 864
        extra = ["--forest-sources"] if site == "cedar" else []
        ref = a.archive.resolve() / site / "old-ref"
        root = scratch / site / producer
        runs = root / "runs"
        out = root / "output"
        out.mkdir(parents=True)
        shutil.copytree(ref / "runs", runs)
        digest = hashlib.sha256()
        for p in sorted(runs.iterdir()):
            digest.update(p.name.encode() + b"\0" + bytes.fromhex(checksum(p)))
        assert digest.hexdigest() == INPUTS[site], (site, digest.hexdigest())
        print(site, producer, digest.hexdigest(), flush=True)

        def hill(i):
            log = root / f"{i}.log"
            target = out / f"H{i}.hbp"
            if producer == "rust":
                code = execute(
                    binary / "rust",
                    ["write-pass", f"p{i}.run.toml", str(i), *extra],
                    runs,
                    log,
                    target=target,
                )
            else:
                code = execute(binary / "beta_hill", [], runs, log, runs / f"p{i}.run")
                if (
                    b"COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
                    not in log.read_bytes()
                ):
                    return (i, "beta incomplete")
            if code or not target.is_file() or target.stat().st_size == 0:
                return (i, f"failed {code}")
            if producer == "rust" and checksum(target) != checksum(
                ref / "output" / target.name
            ):
                return (i, "changed pass vs archive")
            return (i, "complete")

        def route(router):
            dest = root / router
            dest.mkdir()
            rr = dest / "runs"
            rr.mkdir()
            oo = dest / "output"
            oo.mkdir()
            for p in runs.iterdir():
                if not re.match("p[0-9]", p.name):
                    shutil.copyfile(p, rr / p.name)
            for p in out.glob("H*.hbp"):
                shutil.copyfile(p, oo / p.name)
            log = dest / "route.log"
            if router == "rust":
                code = execute(
                    binary / "rust",
                    [
                        "watershed",
                        "pw0.run.toml",
                        dest / "routed",
                        "--threads",
                        "5",
                        *extra,
                    ],
                    rr,
                    log,
                )
            else:
                code = execute(binary / "beta", [], rr, log, rr / "pw0.run")
            print(site, producer, router, code, log.read_bytes()[-225:], flush=True)

        results = list(hills.map(hill, range(1, count + 1)))
        (root / "status.csv").write_text(
            "hill,result\n" + "".join(f"{i},{status}\n" for i, status in results)
        )
        bad = [x for x in results if x[1] != "complete"]
        print(site, producer, "issues", len(bad), bad[:8], flush=True)
        if all(st in {"complete", "changed pass vs archive"} for _, st in results):
            with cf.ThreadPoolExecutor(2) as pool:
                list(pool.map(route, ["beta", "rust"]))

    with cf.ThreadPoolExecutor(a.jobs) as hills, cf.ThreadPoolExecutor(4) as sites:
        futures = [sites.submit(study, s, p) for s in INPUTS for p in ("beta", "rust")]
        for f in cf.as_completed(futures):
            f.result()


if __name__ == "__main__":
    main()

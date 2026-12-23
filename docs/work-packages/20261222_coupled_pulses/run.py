"""Run a bounded, deterministic set of independent laboratory experiments."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def matrix():
    for n in [32, 64, 128, 256, 16]:
        for site in [1641, 925]:
            for path in [
                "sealed",
                "storage",
                "intake",
                "both",
                "deep",
                "pond",
                "profile",
            ]:
                if path == "profile" and site == 1641:
                    continue
                for kind in ["short", "late", "patch"]:
                    if path in ("sealed", "storage") and kind != "short":
                        continue
                    yield site, path, kind, n, 0.375, 1
                    if n in (32, 128) and path not in ("sealed", "storage"):
                        for c in [0.1875, 0.09375]:
                            yield site, path, kind, n, c, 1
                        for p in [4, 16, 64]:
                            yield site, path, kind, n, 0.375, p
                    if n == 32 and path not in ("sealed", "storage"):
                        for c in [0.046875, 0.0234375]:
                            yield site, path, kind, n, c, 1

    # Follow the short-gap change in connectivity. Keep extra diagnostics
    # on the selected single plane, without scoring a candidate.
    for n in [32, 64, 128, 256]:
        for kind in ["forget", "erase", "one", "two", "four"]:
            yield 1641, "pond", kind, n, 0.375, 1
        for site in [1641, 925]:
            for c in [0.1875, 0.3, 0.5]:
                yield site, "storage", "short", n, c, 1
        if n in (32, 128, 256):
            for c in [0.1875, 0.09375]:
                if n == 256:
                    yield 1641, "pond", "short", n, c, 1
                for kind in ["forget", "erase"]:
                    yield 1641, "pond", kind, n, c, 1
    for n in [32, 128, 256]:
        for site in [1641, 925]:
            for loss in ["storage", "intake", "both", "deep", "pond"]:
                yield site, loss, "donor", n, 0.375, 1
    for n in [512]:
        for kind in ["short", "forget", "erase"]:
            yield 1641, "pond", kind, n, 0.375, 1
        for site in [1641, 925]:
            yield site, "storage", "short", n, 0.375, 1


def references():
    for row in matrix():
        _, _loss, seq, _, c, k = row
        if seq in ("short", "late") and k == 1 and c == 0.375:
            yield (*row, "upwind")


def run(lab, dest, group="all"):
    def one(args):
        key = "-".join(map(str, args))
        work = lab / key
        work.mkdir()
        shutil.copy(lab / "inputs.csv", work)
        with (work / "log").open("w") as log:
            result = subprocess.run(
                [lab / "target/release/waves", *map(str, args)],
                cwd=work,
                stdout=log,
                stderr=log,
                check=False,
            )
        if result.returncode:
            print(key, (work / "log").read_text()[:500], flush=True)
            return None
        return work

    configs = list(matrix()) if group == "all" else list(references())
    print(len(configs), "runs", flush=True)
    with ThreadPoolExecutor(12) as pool:
        paths = list(pool.map(one, configs))
    assert all(paths), paths.count(None)
    dest.mkdir(exist_ok=True)
    if group == "all":
        key = (1641, "pond", "short", 256, 0.375, 1)
        profile = one((*key, "trace"))
        for table in (
            "events",
            "zones",
            "timing",
            "origins",
            "classes",
            "exposure",
            "solids",
        ):
            file = table + ".csv"
            assert (profile / file).read_bytes() == (
                paths[configs.index(key)] / file
            ).read_bytes()
        shutil.copy(profile / "trace.csv", dest)
    for table in (
        ["upwind"]
        if group != "all"
        else [
            "events",
            "zones",
            "timing",
            "origins",
            "classes",
            "exposure",
            "solids",
        ]
    ):
        file = table + ".csv"
        with (dest / file).open("w") as f:
            for i, path in enumerate(paths):
                with (path / file).open() as src:
                    header = next(src)
                    if i == 0:
                        f.write(header)
                    shutil.copyfileobj(src, f)


if __name__ == "__main__":
    run(*[Path(p).resolve() for p in sys.argv[1:3]], *sys.argv[3:])

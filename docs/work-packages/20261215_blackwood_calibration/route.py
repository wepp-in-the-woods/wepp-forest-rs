"""Run independent watershed histories on existing hourly rock25 passes."""

import argparse
import os
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BINARY = HERE.parents[2] / "target/release/wepp-forest-rs"


def grid():
    for pa in (19, 10, 30, 40, 50):
        for k in (1, 0.1, 0.25, 0.5, 2):
            yield k, pa
    yield 0, 19


def name(k, pa):
    return f"k{k:g}_s{pa:g}"


def stage(source, folder, k, pa):
    runs = folder / "runs"
    runs.mkdir(parents=True)
    (folder / "output").symlink_to(source / "output", target_is_directory=True)
    for path in (source / "runs").iterdir():
        if re.match(r"p[0-9]", path.name):
            continue
        dest = runs / path.name
        if path.name not in ("pw0.chn", "pw0.sol"):
            dest.symlink_to(path)
            continue
        lines = path.read_bytes().splitlines(keepends=True)
        first, step, col = (12, 10, 1) if path.suffix == ".chn" else (3, 3, 6)
        indices = [i for i in range(first, len(lines), step) if lines[i].strip()]
        assert len(indices) == 306
        for i in indices:
            tokens = list(re.finditer(rb"\S+", lines[i]))
            a, b = tokens[col : col + 2]
            assert float(a[0]) == 1e-6 and float(b[0]) == 19
            if (k, pa) != (1, 19):
                values = f"{k:g}e-6 {pa:g}".encode()
                lines[i] = lines[i][: a.start()] + values + lines[i][b.end() :]
        dest.write_bytes(b"".join(lines))
    return runs / "pw0.run"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("mode", choices=["daily", "hourly"])
    parser.add_argument("pairs", nargs="*", help="K in units of 1e-6,Pa")
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    source = args.source.resolve()
    assert len(list((source / "output").glob("H*.hbp"))) == 586
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}

    def run(pair):
        k, pa = pair
        folder = args.dest.resolve() / args.mode / name(k, pa)
        start = time.monotonic()
        deck = stage(source, folder, k, pa)
        with (folder / "log").open("wb") as out:
            result = subprocess.run(
                [
                    args.binary,
                    "watershed",
                    deck,
                    folder / "routed",
                    "--sediment",
                    args.mode,
                    "--threads",
                    str(args.threads),
                ],
                env=env,
                stdout=out,
                stderr=subprocess.STDOUT,
                check=False,
            )
        print(
            args.mode,
            folder.name,
            result.returncode,
            round(time.monotonic() - start, 1),
            flush=True,
        )
        return result.returncode

    pairs = [tuple(map(float, pair.split(","))) for pair in args.pairs] or list(grid())
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        status = list(executor.map(run, pairs))
    assert not any(status)


if __name__ == "__main__":
    main()

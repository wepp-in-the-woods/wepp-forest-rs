"""Manual two-headwater replay using the verified one-reach passes."""

import hashlib
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PAIRS = ((485, 459), (1143, 925))
BINARY = Path("target/release/wepp-forest-rs").resolve()


def prepare(pair, prior, root):
    first, second = (prior / "control" / str(i) for i in pair)
    dest = root / str(pair[0])
    dest.mkdir()
    assert (first / "runs/gwcoeff.txt").read_bytes() == (
        second / "runs/gwcoeff.txt"
    ).read_bytes()
    # HBP requires a unique hill number. Regenerate the second pass, then
    # compare everything after the header ID except the file CRC.
    runs = shutil.copytree(second / "runs", dest / "runs")
    hill = runs / "hill.toml"
    hill.write_text(
        hill.read_text()
        .replace("hillslope_id = 1", "hillslope_id = 2")
        .replace("H1.hbp", "H2.hbp")
    )
    passes = dest / "passes"
    with (dest / "hill.log").open("wb") as log:
        subprocess.run(
            [BINARY, "hillslopes", passes, hill, "--threads", "1"],
            check=True,
            stderr=log,
        )

    def body(path, idx):
        data = path.read_bytes()
        n = struct.unpack_from("<I", data, 13)[0]
        assert struct.unpack_from("<I", data, n)[0] == idx
        return data[n + 4 : -20] + data[-16:]

    assert body(passes / "H2.hbp", 2) == body(second / "output/H1.hbp", 1)
    shutil.copy(first / "output/H1.hbp", passes)
    example = Path("examples/run-files")
    fixture = Path("tests/fixtures/channel-runon")
    (dest / "w.str").write_text(
        "99.1\n2 0 0 1 0 0 0 0 0 0\n2 0 0 2 0 0 0 0 0 0\n2 0 0 0 3 4 0 0 0 0\n"
    )
    (dest / "chan.inp").write_text("1 600\n0\n3\n3 4 5\n")
    # Same three-profile expansion as tests/parquet.rs::headwaters.
    soil = (fixture / "channel.sol").read_text().split("1 1\n", 1)[1]
    (dest / "w.sol").write_text("7778.0\ncomments: Grand Lake\n3 1\n" + soil * 3)
    man = (fixture / "channel.man").read_text().split("description 3")[0]
    (dest / "w.man").write_text(
        man.replace("98.4\n1\n", "98.4\n3\n", 1) + "description 3\n3\n" + "1\n" * 11
    )
    for suffix, skip in [("slp", 2), ("chn", 4)]:
        lines = (example / f"pw0.{suffix}").read_text().splitlines(keepends=True)
        lines[1] = "3\n"
        (dest / f"w.{suffix}").write_text("".join(lines[:skip] + lines[skip:] * 3))
    (climate,) = (first / "runs").glob("*.cli")
    shutil.copy(climate, dest / "w.cli")
    text = (first / "pw0.run.toml").read_text()
    for key, name in [
        ("channel", "w.chn"),
        ("management", "w.man"),
        ("soil", "w.sol"),
        ("slope", "w.slp"),
        ("structure", "w.str"),
        ("chaninp", "chan.inp"),
        ("climate", "w.cli"),
    ]:
        old = next(line for line in text.splitlines() if line.startswith(key + " ="))
        text = text.replace(old, f'{key} = "{name}"')
    text = text.replace(
        'pass_file = "output/H1.hbp"',
        '''pass_file = "passes/H1.hbp"
[[inputs.hillslopes_block]]
hillslope_id = 2
pass_file = "passes/H2.hbp"''',
    )
    (dest / "ws.toml").write_text(text)
    with (dest / "boundary.csv").open("wb") as stream:
        subprocess.run(
            [BINARY, "pass-boundary", dest / "ws.toml"], check=True, stdout=stream
        )
    print(pair, "ready", flush=True)


def route(dest, binary, name, threads):
    with (dest / (name + ".log")).open("wb") as log:
        subprocess.run(
            [
                binary,
                "watershed",
                dest / "ws.toml",
                dest / name,
                "--threads",
                str(threads),
            ],
            stderr=log,
            check=True,
        )
    print(dest.name, name, "routed", flush=True)


def products(folder):
    result = {}
    for file in sorted(folder.rglob("*")):
        if file.is_file():
            with file.open("rb") as stream:
                result[str(file.relative_to(folder))] = hashlib.file_digest(
                    stream, "sha256"
                ).hexdigest()
    return result


if __name__ == "__main__":
    prior, root = (Path(x).resolve() for x in sys.argv[1:])
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda pair: prepare(pair, prior, root), PAIRS))
        jobs = [
            pool.submit(route, root / str(i), BINARY, str(n), n)
            for i, _ in PAIRS
            for n in (1, 8)
        ]
        for job in jobs:
            job.result()

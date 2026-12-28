"""Manual paired elapsed-time comparison. Run with one model worker per deck."""

import csv
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Empty, SimpleQueue

from build_speed import BIN, BINARY_HASH, D6, HERE, REFERENCE, U4, digest

PILOT = [("blackwood", 581), ("cedar", 741), ("blackwood", 101)]
TABLE = HERE.parent / "d6"


def archive(b, h):
    return D6 / "source" / b / str(h) / "D/candidate"


def panel():
    with (TABLE / "records.csv").open() as s:
        rows = sorted(
            [
                r
                for r in csv.DictReader(s)
                if r["mode"] == "D" and r["arm"] == "candidate"
            ],
            key=lambda r: -float(r["cpu_s"]),
        )
    assert len(rows) == 75
    return [(r["basin"], int(r["hill"])) for r in rows]


def output(home):
    return {
        str(f.relative_to(home)): digest(f)
        for f in (home / "hills").rglob("*")
        if f.is_file()
    }


def run(root, stage, b, h, kind, cpu, short):
    home = root / stage / b / str(h) / "D" / kind
    home.mkdir(parents=True)
    src = archive(b, h)
    deck = src / "runs"
    name = f"p{h}.run.toml"
    runs = home / "runs"
    if short:
        runs.mkdir()
        raw = (deck / name).read_text()
        spec = tomllib.loads(raw)
        y = spec["years"]
        assert raw.count(f"years = {y}") == 1 and y > 1
        (runs / name).write_text(raw.replace(f"years = {y}", "years = 1"))
        for path in spec["inputs"].values():
            if isinstance(path, str):
                (runs / path).symlink_to(deck / path)
    else:
        runs.symlink_to(deck)
    for marker in ["trial", "study-arm", "sync", "inflow", "layers"]:
        if (src / marker).exists():
            (home / marker).write_bytes((src / marker).read_bytes())
    assert (home / "sync").read_text().strip() == "2 8 integrated"
    if stage == "discharge":
        assert kind == "resume"
        (home / "discharge").touch()
    exe = {"base": REFERENCE, "u4": U4 / "model"}.get(kind, root / kind / "model") / BIN
    if kind == "base":
        assert digest(exe) == BINARY_HASH
    expected = (
        (root / kind / "binary").read_text().strip()
        if kind not in ("base", "u4")
        else digest(exe)
    )
    assert digest(exe) == expected
    (home / "binary").write_text(expected + "\n")
    (home / "core").write_text(str(cpu) + "\n")
    with (home / "err").open("xb") as log:
        rc = subprocess.run(
            [
                "taskset",
                "-c",
                str(cpu),
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                "prlimit",
                "--as=4294967296",
                "--cpu=900",
                "--core=0",
                "--",
                exe,
                "hillslopes",
                home / "hills" / str(h),
                runs / name,
                "--threads",
                "1",
            ],
            stdout=subprocess.DEVNULL,
            stderr=log,
            cwd=home,
            check=False,
        ).returncode
    (home / "exit").write_text(f"{rc}\n")
    with (home / "err").open("rb") as log:
        log.seek(max(log.seek(0, 2) - 1200, 0))
        print(stage, b, h, kind, rc, log.read().splitlines()[-1].decode(), flush=True)
    assert rc == 0 and digest(exe) == expected, home
    return home


def paired(root, stage, bh, kinds, first, short, offset):
    b, h = bh
    with ThreadPoolExecutor(len(kinds)) as pool:
        jobs = [
            pool.submit(
                run, root, stage, b, h, kind, first + (i + offset) % len(kinds), short
            )
            for i, kind in enumerate(kinds)
        ]
        homes = [j.result() for j in jobs]
    ref = output(homes[0] if short else archive(b, h))
    assert len(ref) == 11
    for home in homes:
        files = output(home)
        assert ref == files, (home, [f for f in ref if ref[f] != files.get(f)])


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    stage = sys.argv[2]
    kinds = sys.argv[3:]
    assert kinds[0] == "base"
    short = stage.startswith("wet")
    cases = PILOT if short else panel()
    workers = min(len(cases), 24 // len(kinds))
    if short:
        # Give each of the three pilots its own fixed pool of physical cores.
        with ThreadPoolExecutor(workers) as pool:
            list(
                pool.map(
                    lambda i: paired(
                        root,
                        stage,
                        cases[i],
                        kinds,
                        i * len(kinds),
                        True,
                        int(stage[-1]),
                    ),
                    range(workers),
                )
            )
        sys.exit()
    work = SimpleQueue()
    for j, bh in enumerate(cases):
        work.put((j, bh))

    def block(i):
        while True:
            try:
                j, bh = work.get_nowait()
            except Empty:
                break
            paired(
                root,
                stage,
                bh,
                kinds,
                i * len(kinds),
                short,
                j + int(stage[-1]),
            )

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(block, range(workers)))

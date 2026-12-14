"""Stage a private copy and run the complete Cedar network from January 1980."""

import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RUST = REPO / "target/release/wepp-forest-rs"
ENV = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
HILLS = range(1, 865)


def stage(src, root, ratio, recession, seepage, kcb=None, rock=1.0):
    runs = root / "runs"
    runs.mkdir(parents=True)
    with ThreadPoolExecutor(16) as pool:
        list(
            pool.map(
                lambda p: shutil.copyfile(p, runs / p.name),
                [p for p in src.iterdir() if p.suffix != ".err"],
            )
        )
    (root / "output").mkdir()
    for path in runs.glob("*.run"):
        deck = path.read_text().replace(".pass.dat", ".hbp")
        if path.name == "pw0.run":
            deck = deck.replace("../output/pass_pw0.txt\n", "")
            deck = deck.replace("../output/initcond_pw0.txt\n", "").replace(
                "pw0.str\npw0.chn\n", "No\npw0.str\npw0.chn\npw0.imp\n"
            )
            assert deck.splitlines()[4] == "864"
        path.write_text(deck)
    gw = runs / "gwcoeff.txt"
    lines = gw.read_text().splitlines(keepends=True)
    assert [float(l.split()[0]) for l in lines[:4]] == [0, 0.04, 0, 1]
    for i, value in [(1, recession), (2, seepage)]:
        lines[i] = re.sub(r"^\S+", str(value), lines[i])
    gw.write_text("".join(lines))
    if kcb is not None:
        path = runs / "pmetpara.txt"
        entries = path.read_text().splitlines()
        assert entries[0] == "5"
        for i in range(1, 6):
            fields = entries[i].split(",")
            assert fields[1] == "1.2000000476837158"
            fields[1] = str(kcb)
            entries[i] = ",".join(fields)
        path.write_text("\n".join(entries) + "\n")
    if ratio != 1 or rock != 1:
        for i in HILLS:
            path = runs / f"p{i}.sol"
            lines = path.read_bytes().splitlines(keepends=True)
            assert lines[0].strip() == b"7778"
            changed = 0
            for j, line in enumerate(lines):
                fields = list(re.finditer(rb"\S+", line.split(b"#")[0]))
                if (
                    rock != 1
                    and len(fields) == 3
                    and fields[0][0] == b"1"
                    and fields[1][0] == b"10000.0"
                ):
                    m = fields[2]
                    lines[j] = (
                        line[: m.start()]
                        + str(float(m[0]) * rock).encode()
                        + line[m.end() :]
                    )
                    changed += 1
                if ratio != 1 and len(fields) == 11 and fields[0][0][:1].isdigit():
                    m = fields[3]
                    lines[j] = (
                        line[: m.start()]
                        + str(float(m[0]) * ratio).encode()
                        + line[m.end() :]
                    )
                    changed += 1
            assert changed, path
            path.write_bytes(b"".join(lines))


def hills(root, n):
    def hill(i):
        with (root / f"output/H{i}.hbp").open("wb") as f:
            p = subprocess.run(
                [RUST, "write-pass", f"p{i}.run", str(i), "--forest-sources"],
                cwd=root / "runs",
                env=ENV,
                stdout=f,
                stderr=subprocess.PIPE,
                check=False,
            )
        if p.stderr:
            (root / f"p{i}.log").write_bytes(p.stderr)
        if p.returncode:
            print("STOP", i, p.stderr.decode(), flush=True)
            return i
        return None

    with ThreadPoolExecutor(n) as pool:
        failures = []
        for i, failed in enumerate(pool.map(hill, HILLS), 1):
            if failed:
                failures.append(failed)
            if i % 100 == 0:
                print(root.name, i, flush=True)

    if failures:
        raise ValueError(failures)


def route(root, threads):
    subprocess.run(
        [
            RUST,
            "watershed",
            root / "runs/pw0.run",
            root / "routed",
            "--threads",
            str(threads),
            "--forest-sources",
        ],
        env=ENV,
        check=True,
    )


if __name__ == "__main__":
    _, src, root, r, k, d, n, t, *settings = sys.argv
    root = Path(root).resolve()
    stage(
        Path(src),
        root,
        float(r),
        float(k),
        float(d),
        *[None if v == "default" else float(v) for v in settings],
    )
    hills(root, int(n))
    route(root, int(t))

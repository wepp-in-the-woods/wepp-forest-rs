"""Run independent Blackwood histories. All input mutations live in scratch."""

import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "20261214_cedar_calibration")
)
import run

run.HILLS = range(1, 587)
MANIFEST = "98ae5f32d683083a570da746051842c8dee78b32e0cc2cbd4d4d18c669f540bc"


def trial(base, root, kcb, snow, rock, gw, years, workers):
    src = base / "runs"
    assert hashlib.sha256((base / "checksums").read_bytes()).hexdigest() == MANIFEST
    dst = root / "runs"
    dst.mkdir(parents=True)
    (root / "output").mkdir()
    for p in src.iterdir():
        target = dst / p.name
        if p.name == "pmetpara.txt":
            lines = p.read_text().splitlines(keepends=True)
            assert len(lines) == 587 and all(
                l.split(",")[1] == "0.95" for l in lines[1:]
            )
            text = "".join(l.replace(",0.95,", f",{kcb},", 1) for l in lines)
        elif p.name in ["gwcoeff.txt", "snow.txt"]:
            lines = p.read_text().splitlines(keepends=True)
            i, value = (1, gw) if p.name == "gwcoeff.txt" else (0, snow)
            assert float(lines[i].split()[0]) == [0.0, 0.04][i]
            lines[i] = re.sub(r"^\S+", str(value), lines[i])
            text = "".join(lines)
        elif rock != 1 and re.fullmatch(r"p\d+\.sol", p.name):
            lines = p.read_text().splitlines(keepends=True)
            (i,) = [i for i, l in enumerate(lines) if l.split()[:2] == ["1", "10000.0"]]
            m = list(re.finditer(r"\S+", lines[i]))[2]
            lines[i] = (
                lines[i][: m.start()] + str(float(m[0]) * rock) + lines[i][m.end() :]
            )
            text = "".join(lines)
        elif years != 13 and p.suffix == ".run":
            lines = p.read_text().splitlines()
            i = -1 if p.name == "pw0.run" else -2
            assert lines[i] == "13"
            lines[i] = str(years)
            text = "\n".join(lines) + "\n"
        else:
            target.symlink_to(p)
            continue
        target.write_text(text)
    run.hills(root, workers)
    run.route(root, workers)
    print(root.name, "complete", flush=True)


if __name__ == "__main__":
    base, root, *values = sys.argv[1:]
    trial(
        Path(base).resolve(),
        Path(root).resolve(),
        *map(float, values[:4]),
        *map(int, values[4:]),
    )

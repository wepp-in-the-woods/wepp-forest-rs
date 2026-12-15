"""Replay a staged watershed in scratch with one set of parameter overrides."""

import re
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "20261214_cedar_calibration"))
import run

# (hill count, default Kcb, default shear, number of channels, training end)
sites = {"10336660": (586, 0.95, 19, 306, 1985), "14139800": (783, 1.0, 160, 378, 1984)}


def replace_token(line, field, value):
    token = list(re.finditer(r"\S+", line))[field]
    return line[: token.start()] + str(value) + line[token.end() :]


def simulate(src, dst, site, kcb, rock, shear, workers):
    n, original, stress, count, _ = sites[site]
    runs = dst / "runs"
    runs.mkdir(parents=True)
    for p in (src / "runs").iterdir():
        new = runs / p.name
        if p.name == "pmetpara.txt" and kcb != original:
            lines = p.read_text().splitlines()
            assert len(lines) - 1 == int(lines[0])
            for j in range(1, len(lines)):
                f = lines[j].split(",")
                assert float(f[1]) == original
                f[1] = str(kcb)
                lines[j] = ",".join(f)
            new.write_text("\n".join(lines) + "\n")
        elif rock != 1 and re.fullmatch(r"p\d+\.sol", p.name):
            lines = p.read_text().splitlines(keepends=True)
            (ix,) = [
                j for j, l in enumerate(lines) if l.split()[:2] == ["1", "10000.0"]
            ]
            lines[ix] = replace_token(lines[ix], 2, float(lines[ix].split()[2]) * rock)
            new.write_text("".join(lines))
        elif p.name in ("pw0.chn", "pw0.sol") and shear != stress:
            lines = p.read_text().splitlines(keepends=True)
            field = 2 if p.name == "pw0.chn" else 7
            indices = (
                range(12, len(lines), 10) if field == 2 else range(3, len(lines), 3)
            )
            indices = [j for j in indices if lines[j].strip()]
            assert len(indices) == count
            for j in indices:
                assert float(lines[j].split()[field]) == stress
                lines[j] = replace_token(lines[j], field, shear)
            new.write_text("".join(lines))
        else:
            new.symlink_to(p)
    run.HILLS = range(1, n + 1)
    if shear == stress and (rock != 1 or original != kcb):
        (dst / "output").mkdir()
        run.hills(dst, workers)
    else:
        (dst / "output").symlink_to(src / "output", target_is_directory=True)
    run.route(dst, workers)
    print(dst.name, "complete", flush=True)


if __name__ == "__main__":
    v, work, site, name, kcb, rock, shear, workers = sys.argv[1:]
    v = Path(v).resolve()
    work = Path(work).resolve()
    run.RUST = v / "current"
    src = v / f"{site}_current"
    dst = work / site / name
    if name.startswith("tau"):
        src = work / site / "chosen"
    simulate(src, dst, site, float(kcb), float(rock), float(shear), int(workers))

"""Route Blackwood with paired channel shear edits and intact hillslope passes."""

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "20261214_cedar_calibration"))
import run

flows = ("rock25", "k65", "k65M1")
shears = (10, 15, 19, 25, 35, 50)


def route(inputs, work, name, shear):
    src = inputs / name
    dst = work / f"{name}_{shear}"
    folder = dst / "runs"
    folder.mkdir(parents=True)
    assert len(list((src / "output").glob("H*.hbp"))) == 586
    (dst / "output").symlink_to(src / "output", target_is_directory=True)
    for path in (src / "runs").iterdir():
        target = folder / path.name
        if path.name not in ("pw0.chn", "pw0.sol"):
            target.symlink_to(path)
            continue
        lines = path.read_bytes().splitlines(keepends=True)
        start, step, field = (12, 10, 2) if path.suffix == ".chn" else (3, 3, 7)
        indices = [i for i in range(start, len(lines), step) if lines[i].strip()]
        assert len(indices) == 306
        for i in indices:
            token = list(re.finditer(rb"\S+", lines[i]))[field]
            assert float(token[0]) == 19
            lines[i] = (
                lines[i][: token.start()]
                + str(shear).encode()
                + lines[i][token.end() :]
            )
        target.write_bytes(b"".join(lines))
    run.route(dst, 5)
    print(dst.name, "complete", flush=True)


if __name__ == "__main__":
    inputs, work = (Path(p).resolve() for p in sys.argv[1:])
    jobs = [(name, tau) for name in flows for tau in shears if tau != 19] + [
        ("k75", 10)
    ]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda pair: route(inputs, work, *pair), jobs))

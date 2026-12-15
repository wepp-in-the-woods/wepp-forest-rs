"""Cross settling exposure and release priority, then profile K and shear."""

import itertools
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools"))
from convert_run import render

base, work = [Path(x).resolve() for x in sys.argv[1:3]]
p = int((work / "selected").read_text())
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
grid = [
    (p, d, r, 1, 19)
    for d, r in itertools.product([1, 0.1, 0.01, 0.001, 0.0001], [1, 0.5, 0.1])
]
grid += [(100, d, r, 1, 19) for d, r in [(1, 1), (0.01, 0.5), (0.001, 1), (0.1, 0.5)]]

if "joint" in sys.argv:
    grid = [
        (p, d, r, k, t)
        for d, r, (k, t) in itertools.product(
            [0.01, 0.1, 1], [0.1, 1], [(0.05, 19), (0.25, 19), (1, 50)]
        )
    ]
    grid += [(p, 0.1, r, k, t) for r in (0.1, 1) for k, t in [(0.1, 10), (4, 75)]]


def run(row):
    pct, d, r, k, t = row
    case = f"q{pct}_d{d:g}_r{r:g}_k{k:g}_t{t:g}"
    root = work / case
    src = base if pct == 100 else work / f"p{pct}"
    if (root / "done").exists():
        return
    dest = root / "runs"
    dest.mkdir(parents=True, exist_ok=True)
    if not (root / "output").exists():
        (root / "output").symlink_to(src / "output")
    for path in (src / "runs").iterdir():
        if path.suffix == ".toml" or path.name == "channel_sediment.txt":
            continue
        if (
            not path.name.startswith("pw0.")
            and path.suffix != ".txt"
            and path.name != "chan.inp"
        ):
            continue
        dst = dest / path.name
        if path.name in ("pw0.sol", "pw0.chn"):
            txt = path.read_text()
            assert txt.count("1e-06 19.0") == 306
            dst.write_text(txt.replace("1e-06 19.0", f"{k * 1e-6:.12g} {t:g}"))
        elif not dst.exists():
            dst.symlink_to(path)
    control = dest / "pw0.run.toml"
    control.write_text(
        render(dest / "pw0.run", text_output=True, reports=True)
        + f"\n[inputs.channel_sediment]\nsettling_factor = {d}\nremobilization_share = {r}\n"
    )
    with (root / "log").open("w") as log:
        subprocess.run(
            [
                work / "model",
                "watershed",
                control,
                root / "out",
                "--threads",
                "4",
            ],
            env=env,
            check=True,
            stdout=log,
            stderr=log,
        )
    for name in ["chanwb.out", "chan.out"]:
        assert (root / "out" / name).read_bytes() == (
            src / "routed" / name
        ).read_bytes()
    (root / "done").touch()
    print(case, "done", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, grid))

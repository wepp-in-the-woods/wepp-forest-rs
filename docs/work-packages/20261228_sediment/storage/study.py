"""Manual coupled Blackwood GW7 routes. Keep the original passes read-only."""

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUTLET = HERE.parent / "outlet"
sys.path.insert(0, str(OUTLET))
from routes import GW, sha

BASE = "local0"
GRID = {
    f"L{d}T{t}": (d, t, 0.0, "local") for t in (10, 3, 30) for d in (10, 25, 50, 100)
}
EXTRA = {
    "base3": (None, 3, 0.0, "foot"),
    "base30": (None, 30, 0.0, "foot"),
    "up50": (50, 10, 0.0, "up"),
    "foot50": (50, 10, 0.0, "foot"),
    "spring50": (50, 10, 0.5, "local"),
    "spring100": (50, 10, 1.0, "local"),
}
CASES = {**GRID, **EXTRA}
PRIOR = {
    name: (None, 10, f, "foot")
    for name, f in [("local0", 0.0), ("local50", 0.5), ("local100", 1.0)]
}


def geometry(source):
    root = source / BASE / "runs"
    a = (
        pd.read_csv(
            HERE.parents[1] / "20261227_subsurface_hydrology/d7b/blackwood/hills.csv"
        )
        .set_index("hill")
        .area
    )
    s = np.loadtxt(root / "pw0.str", skiprows=1, dtype=int)
    assert sorted(s[:, 1:4][s[:, 1:4] > 0]) == list(range(1, 602))
    assert sorted(s[:, 4:7][s[:, 4:7] > 0]) == list(range(602, 916))
    direct = np.array([sum(a.loc[k] for k in row[1:4] if k) for row in s])
    up = direct.copy()
    for i, row in enumerate(s):
        assert all(k < 602 + i for k in row[4:7])
        up[i] += sum(up[k - 602] for k in row[4:7] if k)
    np.testing.assert_allclose(up[-1], a.sum(), rtol=1e-13)
    slp = (root / "width.slp").read_text().splitlines()
    lengths = np.array([float(l.split()[1]) for l in slp[3::3]])
    widths = np.array([float(l.split()[1]) for l in slp[2::3]])
    return pd.DataFrame(
        {
            "element": range(602, 917),
            "local": direct,
            "up": up,
            "length": lengths,
            "width": widths,
            "foot": lengths * widths,
        }
    )


def capacity(x, d, weight):
    base = x.foot * 0.6
    if d is None:
        return base
    total = d * x.local.sum() / 1000
    assert total > base.sum()
    return base + (total - base.sum()) * x[weight] / x[weight].sum()


def run(source, exe, out, jobs, threads, names):
    assert sha(exe) == json.loads((GW / "gw7/evidence.json").read_text())["executable"]
    receipt = json.loads((source / "output/H.recharge.json").read_text())
    assert (
        receipt["receipt"]["sha256"]
        == json.loads((OUTLET / "results/generation.json").read_text())["receipt"]
    )
    origin = source / BASE / "runs"
    audit = pd.read_csv(OUTLET / "results/audit.csv").set_index("run").loc[BASE]
    for file, field in [
        ("width.toml", "run"),
        ("pw0.sol", "channel_soil"),
        ("pw0.chn", "channel"),
        ("gw.channel.toml", "gw"),
    ]:
        assert sha(origin / file) == audit[field + "_sha256"]
    out.mkdir(exist_ok=True)
    if not (out / "output").exists():
        (out / "output").symlink_to(source / "output", target_is_directory=True)
    assert (out / "output").samefile(source / "output")
    x = geometry(source)

    def route(name):
        d, t, f, w = CASES[name]
        target = out / name
        shutil.copytree(origin, target / "runs")
        path = target / "runs/gw.channel.toml"
        header, *sections = path.read_text().split("[[reaches]]")
        depths = capacity(x, d, w) / x.foot
        text = header
        for section, depth in zip(sections, depths, strict=True):
            text += "[[reaches]]" + section.replace(
                "drainable_depth_m = 0.6", f"drainable_depth_m = {depth}"
            ).replace(
                "shallow_turnover_days = 10.0", f"shallow_turnover_days = {float(t)}"
            ).replace("local_return_fraction = 0.0", f"local_return_fraction = {f}")
        path.write_text(text)
        with (target / "route.log").open("w") as log:
            result = subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    exe,
                    "watershed",
                    "runs/width.toml",
                    "out",
                    "--threads",
                    threads,
                    "--pass-memory-mib",
                    "4096",
                ],
                check=False,
                cwd=target,
                stdout=log,
                stderr=log,
            )
        print(name, result.returncode, flush=True)
        return result.returncode

    with ThreadPoolExecutor(max_workers=int(jobs)) as pool:
        failed = [key for key, r in zip(names, pool.map(route, names)) if r]
        if failed:
            raise RuntimeError(failed)


if __name__ == "__main__":
    run(
        *(Path(p).resolve() for p in sys.argv[1:4]),
        *sys.argv[4:6],
        sys.argv[6:] or list(CASES),
    )

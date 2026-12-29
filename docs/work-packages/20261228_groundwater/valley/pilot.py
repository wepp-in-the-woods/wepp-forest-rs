"""Manual private groundwater experiment. Reuse GW7a passes and R3 decks."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SED = HERE.parents[1] / "20261228_sediment"
CASES = {
    # GW7a deck, mobility (m/day), opening-stock substeps/day, interface slope
    "foot0": ("D100T30", 0, 0, "local"),
    "foot100": ("D100T30", 100, 24, "center"),
    "foot1000": ("D100T30", 1000, 24, "center"),
    "reference": ("D100T30", 0, 0, "local"),
    "zero": ("D100T30", 0, 1, "local"),
    "slow": ("D100T30", 10, 24, "center"),
    "middle": ("D100T30", 100, 24, "center"),
    "fast": ("D100T30", 1000, 24, "center"),
    "refined": ("D100T30", 1000, 96, "center"),
    "local": ("D100T30", 1000, 24, "local"),
    "summer": ("D60T60", 100, 24, "center"),
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def terrain(runs):
    s = np.loadtxt(runs / "pw0.str", skiprows=1, dtype=int)
    assert sorted(s[:, 4:7][s[:, 4:7] > 0]) == list(range(602, 916))
    slp = (runs / "width.slp").read_text().splitlines()
    L = np.array([float(x.split()[1]) for x in slp[3::3]])
    n = len(L)
    assert len(s) == n == 315
    downstream = np.full(n, -1)
    d = np.zeros(n)
    z = np.zeros(n)
    links = np.zeros(n, int)
    halves = []
    for line in slp[4::3]:
        x, y = np.array(line.replace(",", " ").split(), float).reshape(-1, 2).T
        assert x[0] == 0 and x[-1] == 1 and np.all(np.diff(x) >= 0) and min(y) >= 0
        parts = [np.r_[a, x[(x > a) & (x < b)], b] for a, b in ((0, 0.5), (0.5, 1))]
        halves.append([np.trapezoid(np.interp(u, x, y), u) for u in parts])
    top, bottom = np.array(halves).T * L
    local = (top + bottom) / L
    center = local.copy()
    center[-1] = 2 * bottom[-1] / L[-1]
    for i in reversed(range(n)):
        for k in s[i, 4:7]:
            if k:
                j = k - 602
                assert j < i
                downstream[j] = i
                d[j] = L[i] + d[i]
                z[j] = top[i] + bottom[i] + z[i]
                links[j] = 1 + links[i]
                center[j] = 2 * (bottom[j] + top[i]) / (L[j] + L[i])
    return pd.DataFrame(
        {
            "reach": np.arange(1, n + 1),
            "downstream": downstream + 1,
            "length_m": L,
            "width_m": [float(s.split()[1]) for s in slp[2::3]],
            "local": local,
            "center": center,
            "remaining_m": d,
            "drop_m": z,
            "links": links,
        }
    )


def main(p, v, w, batch):
    x = terrain(v / "D100T30/runs")
    assert (
        json.loads((p / "output/H.recharge.json").read_text())["receipt"]["sha256"]
        == json.loads((SED / "outlet/results/generation.json").read_text())["receipt"]
    )

    def route(name):
        base, m, n, g = CASES[name]
        dest = p / name
        shutil.copytree(v / base / "runs", dest / "runs")
        f = dest / "runs/gw.channel.toml"
        if name.startswith("foot"):
            area = x.length_m * x.width_m
            depth = np.average(
                [
                    r["drainable_depth_m"]
                    for r in tomllib.loads(f.read_text())["reaches"]
                ],
                weights=area,
            )
            f.write_text(
                re.sub(
                    r"drainable_depth_m = .*",
                    f"drainable_depth_m = {depth}",
                    f.read_text(),
                )
            )
        if n:
            head, *parts = f.read_text().split("[[reaches]]")
            head = head.replace(
                "wepp-forest-channel-groundwater-v2", "research-valley-channel-v1"
            )
            f.write_text(
                head
                + f"steps = {n}\nmobility_m_day = {m}.0\n"
                + "".join(
                    f"[[reaches]]\ngradient = {s!s}\n" + part
                    for s, part in zip(x[g], parts, strict=True)
                )
            )
        exe = (p if n else w) / "code/target/release/wepp-forest-rs"
        with (dest / "cost.log").open("w") as log:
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
                    "6",
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=dest,
                check=False,
                stdout=log,
                stderr=log,
            )
        print(name, result.returncode, flush=True)
        return result.returncode

    with ThreadPoolExecutor(max_workers=8) as pool:
        status = list(
            pool.map(
                route, [k for k in CASES if k.startswith("foot") == (batch == "foot")]
            )
        )
        if any(status):
            raise RuntimeError(status)


if __name__ == "__main__":
    assert sys.argv[4] in ("pilot", "foot")
    main(*(Path(x).resolve() for x in sys.argv[1:4]), sys.argv[4])

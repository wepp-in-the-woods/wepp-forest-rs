"""Manual area sensitivity and instrumented control repeats after L50T10."""

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from study import GW, geometry, sha

ANCHOR = "L50T10"
TRIALS = ("K_up", "K_down", "C_up", "C_down", "K2settle", "K2power4")


def parameters(x, name):
    k = np.full(len(x), 1.0e-6)
    c = np.full(len(x), 19.0)
    if name in TRIALS[:4]:
        beta = np.log(2) / np.log(x.up.max() / x.up.min())
        ratio = (x.up / x.up.min()) ** (beta if name.endswith("up") else -beta)
        target = k if name.startswith("K") else c
        target *= ratio / np.average(ratio, weights=x.foot)
    elif name in TRIALS[4:]:
        k *= 2
    return k, c


def stage(source, out, name):
    dest = out / name
    shutil.copytree(out / ANCHOR / "runs", dest / "runs")
    cfg = dest / "runs/width.toml"
    if name == "K2power4":
        cfg.write_text(
            cfg.read_text().replace(
                "settling_exponent = 0.0", "settling_exponent = 4.0"
            )
        )
    if name == "K2settle":
        cfg.write_text(
            cfg.read_text().replace("settling_factor = 1.0", "settling_factor = 0.1")
        )
    k, c = parameters(geometry(source), name)
    for fname, offset, stride in [("pw0.sol", 3, 4), ("pw0.chn", 12, 10)]:
        path = dest / "runs" / fname
        lines = path.read_bytes().splitlines(keepends=True)
        for i, (a, b) in enumerate(zip(k, c, strict=True)):
            j = offset + stride * i
            assert b"1e-06 19.0" in lines[j]
            lines[j] = lines[j].replace(b"1e-06 19.0", f"{a} {b}".encode())
        path.write_bytes(b"".join(lines))
    return dest


def main(source, exe, out, mode):
    if mode == "trace":
        names = ["local0", ANCHOR]
    else:
        assert (
            mode == "area"
            and sha(exe)
            == json.loads((GW / "gw7/evidence.json").read_text())["executable"]
        )
        names = TRIALS

    def reroute(name):
        if mode == "trace":
            path = out / ("trace_" + name)
            origin = (source if name == "local0" else out) / name
            shutil.copytree(origin / "runs", path / "runs")
        else:
            path = stage(source, out, name)
        with (path / "route.log").open("w") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    exe,
                    "watershed",
                    "runs/width.toml",
                    "out",
                    "--threads",
                    "5",
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=path,
                stdout=log,
                stderr=log,
                check=True,
            )
        print(name, "OK", flush=True)

    with ThreadPoolExecutor(max_workers=len(names)) as pool:
        list(pool.map(reroute, names))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:4]), sys.argv[4])

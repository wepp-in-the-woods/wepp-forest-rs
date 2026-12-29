"""Run selected staged Blackwood watershed histories in an empty scratch root."""

import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "storage"))
from study import capacity, geometry, sha

FIRST = {f"D{d}T{t}": (d, t, 1.0) for d in (25, 50, 100, 200) for t in (30, 60, 120)}
SECOND = {
    "D75T30": (75, 30, 1.0),
    "D125T30": (125, 30, 1.0),
    "D100T15": (100, 15, 1.0),
    "D100T45": (100, 45, 1.0),
    "D75T45": (75, 45, 1.0),
    "D60T60": (60, 60, 1.0),
    "D100T30F98": (100, 30, 0.98),
    "D100T30F95": (100, 30, 0.95),
}
BATCH = {"grid": FIRST, "water_refine": SECOND}


def stage(z, w, v, name, params):
    d, t, f = params
    dest = v / name
    shutil.copytree(w / "spring100/runs", dest / "runs")
    x = geometry(z)
    path = dest / "runs/gw.channel.toml"
    text, *sections = path.read_text().split("[[reaches]]")
    for section, depth in zip(sections, capacity(x, d, "local") / x.foot, strict=True):
        keys = {
            "drainable_depth_m": depth,
            "shallow_turnover_days": t,
            "local_return_fraction": f,
        }
        text += "[[reaches]]"
        for line in section.splitlines(keepends=True):
            key = line.split(" = ")[0]
            text += f"{key} = {float(keys[key])}\n" if key in keys else line
    path.write_text(text)
    return dest


def main(z, w, v, batch, jobs, threads):
    exe = w / "code/target/release/wepp-forest-rs"
    assert (
        sha(exe) == "f882b779d88ec32b09056aaa257b3fd626e9df4dfbd8a4c24e121cfe7967f010"
    )
    assert (
        json.loads((z / "output/H.recharge.json").read_text())["receipt"]["sha256"]
        == json.loads((HERE.parent / "outlet/results/generation.json").read_text())[
            "receipt"
        ]
    )
    if not (v / "output").exists():
        (v / "output").symlink_to(z / "output", target_is_directory=True)
    assert (v / "output").samefile(z / "output")
    if batch in ("screen", "refine"):
        from sediment import GRID, stage_sediment

        BATCH[batch] = {k: v for k, v in GRID.items() if v[0] == batch}

    def route(name):
        dest = (
            stage_sediment(w, v, name)
            if batch in ("screen", "refine")
            else stage(z, w, v, name, BATCH[batch][name])
        )
        with (dest / "route.log").open("w") as log:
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
                cwd=dest,
                stdout=log,
                stderr=log,
                check=False,
            )
        print(name, result.returncode, flush=True)
        return result.returncode

    with ThreadPoolExecutor(max_workers=int(jobs)) as pool:
        codes = list(pool.map(route, BATCH[batch]))
        if any(codes):
            raise RuntimeError(dict(zip(BATCH[batch], codes, strict=True)))


if __name__ == "__main__":
    main(*(Path(p).resolve() for p in sys.argv[1:4]), *sys.argv[4:])

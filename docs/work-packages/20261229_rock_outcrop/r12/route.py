"""Check the R4 network inputs, run the isolated release pair and test restart."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from hills import HERE, R4, sha

sys.path.insert(0, str(HERE.parents[1] / "20261228_groundwater/gw8"))
from bench import fingerprint

x = Path(os.environ["X"]).resolve()
archive = Path(os.environ["D"]).resolve()
base = Path(os.environ["G"]).resolve() / "Map/runs"
exe = Path(os.environ["E"]).resolve()


def route(a, resume):
    folder = x / "network" / a
    runs = folder / "runs"
    runs.mkdir(exist_ok=True)
    for line in (R4 / "router.sha256").read_text().splitlines():
        name = line[66:]
        if name in ("experimental_hill", "router"):
            continue
        if not (runs / name).exists():
            shutil.copyfile(base / name, runs / name)
        assert sha(runs / name) == line[:64]
    trial = folder / ("restart" if resume else "main")
    trial.mkdir()
    control = runs / "pw0.run.toml"
    out = trial / "output"
    orig = folder / "main/output"
    cmd = ["/usr/bin/time", "-o", trial / "time", "-f", "%e,%U,%S,%M", exe]
    if resume:
        cmd += [
            "watershed-resume",
            control,
            orig / "interchange/1994-01-01.groundwater.restart.json",
        ]
    else:
        cmd += ["watershed", control]
    cmd += [out, "--threads", "10", "--pass-memory-mib", "4096"]
    if resume:
        cmd += ["--pass-read-ahead"]
    with (trial / "stderr").open("x") as log:
        subprocess.run(cmd, check=True, stderr=log)
    result = {
        "model": a,
        "run": trial.name,
        "digest": fingerprint(out),
        "receipt": sha(folder / "output/H.recharge.json"),
        "cost": (trial / "time").read_text().strip(),
    }
    if resume:
        assert result["digest"] == fingerprint(orig)
    elif a in {"A", "B", "M", "D0"}:

        def physical(directory):
            return {
                str(p.relative_to(directory)): sha(p)
                for p in directory.rglob("*")
                if p.is_file() and p.suffix != ".json"
            }

        previous = archive / "network" / a / "main/output"
        files = physical(out)
        refs = physical(previous)
        assert files == refs, set(files.items()) - set(refs.items())
        result["same_files"] = len(files)
    (trial / "verified.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result, flush=True)


if __name__ == "__main__":
    assert __debug__
    if sys.argv[1] in ("C", "E", "F", "Z"):
        exe = x / "retry"
        assert sha(exe) == (x / "retry.sha").read_text().strip()
    else:
        assert (
            sha(exe)
            == json.loads((HERE.parent / "r11/inventory.json").read_bytes())[
                "inventory"
            ]["forest"]["sha256"]
        )
    route(sys.argv[1], sys.argv[2:] == ["restart"])

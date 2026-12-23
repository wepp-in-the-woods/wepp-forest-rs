"""Route 260430 on the calibrated ratio-25 soils, preserving archived deck conventions."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

cal = Path(sys.argv[2])
sys.path.insert(0, str(cal / "native"))
import hydro

root = Path.cwd() / "F25"
hydro.root = root
from audit import audit

base = cal / "native/p120_t15"
rust = cal / "lateral/K25/base/runs"
key = "p120_t15"
out = root / key
(out / "output").mkdir(parents=True)


def stage(key, i=None):
    sub = Path("hills") / str(i) if i else Path(".")
    dest = out / sub
    src = base / sub
    run = dest / "runs"
    run.mkdir(parents=True)
    if i:
        (dest / "output").mkdir()
    for row in (src / "inputs.sha256").read_text().splitlines():
        sha, name = row.split()
        assert hydro.digest(src / name) == sha
        if i and name == f"runs/p{i}.sol":
            assert (src / name).read_bytes() == (
                cal / "final/p120_t15" / name
            ).read_bytes()
            shutil.copyfile(rust / Path(name).name, dest / name)
        else:
            shutil.copyfile(src / name, dest / name)
    assert (run / "snow.txt").read_text() == "-1.5\n100.0\n250.0\n"
    assert (run / "pmetpara.txt").read_bytes() == (
        cal / "final/p120_t15/runs/pmetpara.txt"
    ).read_bytes()
    if i:
        for ext in ["cli", "man", "slp"]:
            name = f"p{i}.{ext}"
            assert (run / name).read_bytes() == (
                cal / "final/p120_t15/runs" / name
            ).read_bytes(), (i, name)
    (dest / "inputs.sha256").write_text(
        "".join(
            hydro.digest(p) + "  runs/" + p.name + "\n" for p in sorted(run.iterdir())
        )
    )
    return dest, (f"p{i}.run" if i else "pw0.run")


hydro.stage = stage
times = {
    int(h): float(sec)
    for h, sec, _ in (
        s.split() for s in (cal / "final/p120_t15/status").read_text().splitlines()
    )
}
assert set(times) == set(range(1, 602))
with ThreadPoolExecutor(18) as pool:
    jobs = [
        pool.submit(hydro.run, key, i)
        for i in sorted(times, key=times.get, reverse=True)
    ]
    hydro.watershed(key, jobs)
audit(key)

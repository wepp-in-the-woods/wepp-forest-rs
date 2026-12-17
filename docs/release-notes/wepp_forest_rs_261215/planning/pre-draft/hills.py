"""Run an extended matched panel from the complete 1.0.0 source archive."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from basins import HASHES, checksum, env


def cases(source):
    with (source / "diagnostics/hillslopes/inventory.csv").open() as f:
        for row in csv.DictReader(f):
            name = row["run"]
            if name.split("/")[0] in {
                "wq",
                "tile",
                "agriculture",
                "roads",
                "management",
                "m4",
                "forest2006",
                "disturbed",
                "forest",
                "palouse",
                "cook",
            }:
                yield name.rsplit("/", 1)[0], row
            if name == "tile/hourly/p2.run":
                for case in (
                    "bed-open",
                    "bed-low",
                    "bed-high",
                    "bed-daily",
                    "depth-shallow",
                ):
                    yield "variant/" + case, row
            if name == "cloud/am/amateurish-regimentation/wepp/runs/p25.run":
                for density in [50, 100, 200]:
                    yield f"snow/{density}", row


def drive(name, row, src, exe, work):
    from convert_run import render
    from stage_hillslope import stage

    base = work / name
    p = stage(row, base / "beta")
    if name.startswith("snow/"):
        (p.parent / "snow.txt").write_text("0.0\n" + name.split("/")[1] + ".0\n250.0\n")
    if name.startswith("variant/"):
        sol = p.with_suffix(".sol")
        text = sol.read_text()
        assert text.strip().endswith("1 1 0.01")
        if name.endswith("depth-shallow"):
            man = p.with_suffix(".man")
            reference = src / "diagnostics/hillslopes/tile/0.9-10.0/hourly/p2.man"
            man.write_text(
                reference.read_text().replace(
                    "0.9 0.02 0.10 10.0", "0.99 0.02 0.10 10.0"
                )
            )
        else:
            val = {
                "bed-open": "0 1 0.01",
                "bed-low": "1 1 0.001",
                "bed-high": "1 1 10",
                "bed-daily": "1 1 10",
            }[name.split("/")[1]]
            sol.write_text(text.replace("1 1 0.01", val))
            if name.endswith("bed-daily"):
                (p.parent / "wepp_ui.txt").unlink()
    shutil.copytree(base / "beta", base / "rust")
    for model in ["beta", "rust"]:
        dest = base / model
        runs = dest / "runs"
        args = [exe / "beta_hill"]
        cfg = env.copy()
        if row["wq_config"]:
            cfg.update(
                WEPP_WQ_CONFIG=str(runs / row["wq_config"]),
                WEPP_WQ_BUDGET_FILE=str(dest / "ledger.csv"),
            )
        try:
            if model == "rust":
                toml = runs / (p.name + ".toml")
                toml.write_text(render(runs / p.name))
                args = [exe / "rust", "run", toml.name]
            with (
                (dest / "log").open("wb") as log,
                (dest / "daily.csv").open("wb") as daily,
            ):
                code = subprocess.run(
                    args,
                    cwd=runs,
                    input=p.read_bytes() if model == "beta" else None,
                    stdout=log if model == "beta" else daily,
                    stderr=log,
                    env=cfg,
                    timeout=180,
                    check=False,
                ).returncode
            ok = code == 0 and (
                model == "rust"
                or "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
                in (dest / "log").read_text(errors="replace")
            )
            (dest / "status").write_text("complete" if ok else "incomplete")
            if not ok:
                print(
                    name,
                    model,
                    "incomplete",
                    (dest / "log").read_bytes()[-160:],
                    flush=True,
                )
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            print(name, model, str(exc), flush=True)
            (dest / "status").write_text(type(exc).__name__)


if __name__ == "__main__":
    src, exe, work = [Path(p).resolve() for p in sys.argv[1:4]]
    sys.path.insert(0, str(src / "tools"))
    for prog in ["beta_hill", "rust"]:
        assert checksum(exe / prog) == HASHES[prog]
    work.mkdir(parents=True)
    with ThreadPoolExecutor(int(sys.argv[4])) as pool:
        tasks = [
            pool.submit(drive, n, r, src, exe, work)
            for n, r in sorted(cases(src), reverse=True)
        ]
        for t in tasks:
            t.result()
    print("finished", len(tasks))

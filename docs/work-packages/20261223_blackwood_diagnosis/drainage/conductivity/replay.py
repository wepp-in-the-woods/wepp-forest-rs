"""Manual S12 conductivity separation. Inputs and outputs stay in scratch."""

import csv
import hashlib
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ("vertical", "lateral", "both")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def edit(text, mode):
    """Lower the selected directional conductivities using the 200 mm row as reference."""
    upper = None
    count = 0
    rows = []
    for line in text.splitlines(keepends=True):
        fields = list(re.finditer(r"\S+", line))
        if len(fields) == 11 and fields[0].group()[0].isdigit():
            z, _, k, a = [float(x.group()) for x in fields[:4]]
            if z == 200:
                upper = k
            if z > 200 and k > upper:
                v = upper if mode in ("vertical", "both") else k
                h = upper if mode in ("lateral", "both") else k
                line = (
                    line[: fields[2].start()]
                    + f"{v:.15g}\t{a * h / v:.15g}"
                    + line[fields[3].end() :]
                )
                count += 1
        if line.startswith("1 ") and len(fields) == 3:
            upper = None
        rows.append(line)
    return "".join(rows), count


def run(h, mode):
    case = out / mode
    deck = case / f"runs/p{h}.run.toml"
    folder = case / f"hills/{h}"
    with (case / f"{h}.log").open("wb") as log:
        subprocess.run(
            [model, "hillslopes", folder, deck, "--threads", "1"],
            cwd=case,
            stdout=log,
            stderr=log,
            check=True,
        )
    path = folder / f"H{h}.hbp"
    return h, mode, digest(deck.with_name(f"p{h}.sol")), digest(path)


if __name__ == "__main__":
    base = Path(sys.argv[1]).resolve() / "P25/full/distributed"
    out = Path(sys.argv[2]).resolve()
    out.mkdir()
    model = base.parent / "model"
    assert digest(model) == (base / "model.sha256").read_text().strip()
    with (HERE.parent / "hills.csv").open() as f:
        hills = {
            int(r["hill"])
            for r in csv.DictReader(f)
            if r["model"] == "D"
            and r["period"] == "outside"
            and r["input_depth_mm"] == "400"
            and float(r["bed_mm_h"]) == 0
        }
    assert len(hills) == 181
    hills.add(572)
    with (base / "passes.csv").open() as f:
        times = {int(r["hill"]): float(r["seconds"]) for r in csv.DictReader(f)}
    jobs = []
    for mode in MODES:
        case = out / mode
        (case / "hills").mkdir(parents=True)
        shutil.copytree(base / "runs", case / "runs")
        for h in sorted(hills):
            soil = case / f"runs/p{h}.sol"
            new, changes = edit(soil.read_text(), mode)
            if changes:
                soil.write_text(new)
                jobs.append((h, mode))
    jobs.sort(key=lambda job: -times[job[0]])
    print("starting", len(jobs), flush=True)
    with (
        (out / "passes.csv").open("w") as f,
        ThreadPoolExecutor(int(sys.argv[3])) as pool,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["hill", "mode", "soil_sha256", "hbp_sha256"])
        tasks = [pool.submit(run, *j) for j in jobs]
        for future in as_completed(tasks):
            writer.writerow(future.result())
            f.flush()

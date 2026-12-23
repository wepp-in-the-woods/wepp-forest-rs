"""Serial, fresh, end-to-end measurements on the Stage 2A manifest only."""

import argparse
import csv
import hashlib
import os
import subprocess
import time
from pathlib import Path

from plan import CHALLENGE, DEVELOPMENT, HERE

# isort: split
# plan installs the repository tools path.
from convert_run import stage_control
from stage_hillslope import stage

with (HERE / "cases.csv").open() as stream:
    CASES = {int(r["id"]): r for r in csv.DictReader(stream)}


def prepare(work, dest, idx, mode, quality=True, daily=False):
    row = CASES[idx]
    path = stage(row, dest)
    name, _, spacing = mode.partition("-")
    binary = work / name
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    env.update(OMP_NUM_THREADS="1", RAYON_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    if name == "native":
        return [binary], path, env
    if name not in ("control", "plain"):
        env["WEPP_DISTRIBUTED"] = "1"
    if spacing:
        # Only the scratch diagnostic build reads this selector.
        env["WEPP_TEST_DX"] = spacing
    wq = None
    if row["wq_config"] and quality:
        wq = {"config": row["wq_config"], "budget": dest / "budget.csv"}
    deck = stage_control(path, water_quality=wq)
    cmd = (
        [binary, "run", deck]
        if daily
        else [binary, "hillslopes", dest / "reports", deck, "--threads", "1"]
    )
    return cmd, path, env


def execute(work, dest, idx, mode, quality=True, daily=False):
    cmd, path, env = prepare(work, dest, idx, mode, quality, daily)
    with cmd[0].open("rb") as binary:
        digest = hashlib.file_digest(binary, "sha256").hexdigest()
    with (
        path.open() as inp,
        (dest / "out").open("wb") as out,
        (dest / "log").open("wb") as log,
    ):
        start = time.monotonic()
        with subprocess.Popen(
            cmd, cwd=path.parent, env=env, stdin=inp, stdout=out, stderr=log
        ) as child:
            _, status, usage = os.wait4(child.pid, 0)
            elapsed = time.monotonic() - start
            child.returncode = os.waitstatus_to_exitcode(status)
    ok = child.returncode == 0
    if mode == "native":
        ok &= (
            b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
            in (dest / "out").read_bytes()
        )
    else:
        log = (dest / "log").read_text()
        if "WEPP_DISTRIBUTED" in env:
            ok &= "balance=hill " in log
        if "-" in mode:
            ok &= f"target_m={env['WEPP_TEST_DX']} " in log
        if not daily:
            ok &= any((dest / "reports").glob("*.hbp"))
        if quality and CASES[idx]["wq_config"]:
            ok &= (dest / "budget.csv").is_file()
    return [
        digest,
        round(elapsed, 6),
        round(usage.ru_utime + usage.ru_stime, 6),
        usage.ru_maxrss,
        child.returncode,
        ok,
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("series")
    p.add_argument("modes", nargs="+")
    p.add_argument("--common", action="store_true")
    p.add_argument("--challenge", action="store_true")
    p.add_argument("--daily", action="store_true")
    p.add_argument("--once", action="store_true")
    args = p.parse_args()
    work = args.work.resolve()
    root = work / args.series
    root.mkdir()
    ids = CHALLENGE if args.challenge else DEVELOPMENT
    with (root / "raw.csv").open("x") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "series",
                "id",
                "rep",
                "order",
                "mode",
                "sha256",
                "wall_s",
                "cpu_s",
                "rss_kib",
                "exit",
                "complete",
            ]
        )
        for idx in ids:
            if args.common and not CASES[idx]["wq_config"]:
                continue
            reps = [1] if args.once or args.daily or args.challenge else range(4)
            for rep in reps:
                modes = args.modes if rep % 2 else reversed(args.modes)
                for order, mode in enumerate(modes):
                    dest = root / str(idx) / str(rep) / mode
                    result = execute(work, dest, idx, mode, not args.common, args.daily)
                    w.writerow([args.series, idx, rep, order, mode, *result])
                    stream.flush()
                    print(idx, rep, mode, result[1:], flush=True)
                    if not result[-1]:
                        raise SystemExit(f"failed: {dest}")


if __name__ == "__main__":
    main()

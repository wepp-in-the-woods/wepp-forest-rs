"""Serial release runs on the frozen Stage 2A inputs. Run under taskset."""

import csv
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
from bench import CASES, CHALLENGE, DEVELOPMENT, prepare

MODES = ("native", "standard", "distributed")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(root, dest, idx, mode, quality):
    native = mode == "native"
    cmd, path, env = prepare(root, dest, idx, "native" if native else "plain", quality)
    if not native:
        cmd[0] = root / "model"
        # Use the same isolated H1 identity as the corrected controls.
        text = cmd[3].read_text()
        old = next(
            line for line in text.splitlines() if line.startswith("hillslope_id = ")
        )
        n = old.split()[-1]
        text = text.replace(old, "hillslope_id = 1").replace(f'"H{n}.hbp"', '"H1.hbp"')
        if mode == "distributed":
            text = "distributed_hydrology = true\n" + text
        cmd[3] = path.parent / "hill.toml"
        cmd[3].write_text(text)
        cmd[2] = dest / "out"
    binary = digest(cmd[0])
    with (
        path.open() as inp,
        (dest / "stdout").open("wb") as out,
        (dest / "log").open("wb") as log,
    ):
        start = time.monotonic()
        with subprocess.Popen(
            cmd, cwd=path.parent, env=env, stdin=inp, stdout=out, stderr=log
        ) as child:
            _, status, usage = os.wait4(child.pid, 0)
            elapsed = time.monotonic() - start
            child.returncode = os.waitstatus_to_exitcode(status)
    if native:
        ok = (
            b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
            in (dest / "stdout").read_bytes()
        )
    else:
        log = (dest / "log").read_text()
        ok = (dest / "out/H1.hbp").is_file()
        ok &= ("distributed=upwind target_m=2 " in log) == (mode == "distributed")
        ok &= (dest / "budget.csv").exists() == bool(
            quality and CASES[idx]["wq_config"]
        )
    return [
        binary,
        round(elapsed, 6),
        round(usage.ru_utime + usage.ru_stime, 6),
        usage.ru_maxrss,
        child.returncode,
        ok and child.returncode == 0,
    ]


def main(root):
    (cpu,) = os.sched_getaffinity(0)
    with (root / "raw.csv").open("x") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(
            [
                "series",
                "id",
                "rep",
                "order",
                "mode",
                "cpu",
                "sha256",
                "wall_s",
                "cpu_s",
                "rss_kib",
                "exit",
                "complete",
            ]
        )
        for group, ids in [
            ("full", DEVELOPMENT),
            ("common", (1617, 1660)),
            ("challenge", CHALLENGE),
        ]:
            for idx in ids:
                for rep in [1] if group == "challenge" else range(4):
                    for order, mode in enumerate(MODES if rep % 2 else reversed(MODES)):
                        dest = root / group / str(idx) / str(rep) / mode
                        result = run(root, dest, idx, mode, group != "common")
                        out.writerow([group, idx, rep, order, mode, cpu, *result])
                        stream.flush()
                        print(group, idx, rep, mode, result[1:], flush=True)
                        if not result[-1]:
                            raise SystemExit(f"failed: {dest}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

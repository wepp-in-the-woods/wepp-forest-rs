"""Profile the frozen router, preserving the archived runs. Record logical process reads."""

import os
import subprocess as sp
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r4"))
from freeze import rows
from network import fingerprint


def run(x, binary, scratch):
    for a in ("A", "D0"):
        dst = scratch / ("route-" + a)
        dst.mkdir()
        ctrl = x / "network" / a / "runs/pw0.run.toml"
        with (dst / "log").open("w") as log:
            sp.run(
                [
                    "perf",
                    "record",
                    "-e",
                    "cpu-clock:u",
                    "-F",
                    "197",
                    "-o",
                    dst / "perf.data",
                    "--",
                    sys.executable,
                    "-B",
                    Path(__file__).resolve(),
                    "measure",
                    dst,
                    "taskset",
                    "-c",
                    "16-25",
                    binary,
                    "watershed",
                    ctrl,
                    dst / "output",
                    "--threads",
                    "10",
                    "--pass-memory-mib",
                    "4096",
                ],
                stderr=log,
                check=True,
            )
        digest = fingerprint(dst / "output")
        assert {digest} == {
            r["output_sha"] for r in rows("network_cost.csv") if r["arm"] == a
        }
        print(a, digest, (dst / "stats").read_text(), flush=True)


def measure():
    import time

    dst = Path(sys.argv[2])
    start = time.monotonic()
    proc = sp.Popen(sys.argv[3:])
    io = ""
    while not os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG):
        try:
            io = Path(f"/proc/{proc.pid}/io").read_text()
        except (PermissionError, ProcessLookupError, FileNotFoundError):
            break
        time.sleep(0.05)
    elapsed = time.monotonic() - start
    _, status, r = os.wait4(proc.pid, 0)
    proc.returncode = os.waitstatus_to_exitcode(status)
    assert proc.returncode == 0
    (dst / "stats").write_text(
        f"{elapsed},{r.ru_utime},{r.ru_stime},{r.ru_maxrss}\n" + io
    )


if __name__ == "__main__":
    if sys.argv[1] == "measure":
        measure()
    else:
        run(*map(Path, sys.argv[1:]))

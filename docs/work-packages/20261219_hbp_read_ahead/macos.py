"""Manual native macOS comparison. Use fresh, disposable copies of both decks."""
import csv
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import time


RESULTS = Path("results")
OPTIONS = {"floor": ["--pass-memory-mib", "512"], "explicit": ["--pass-memory-mib", "1024"]}


def measure(args, out, err, hide):
    # Darwin reports per-child peak RSS in bytes. Reap the child exactly once.
    held = RESULTS / "held.hbp"
    moved = False
    staged = None
    with err.open("xb") as log:
        start = time.monotonic()
        pid = os.posix_spawn(args[0], args, os.environ,
                             file_actions=[(os.POSIX_SPAWN_DUP2, log.fileno(), 2)])
        try:
            while True:
                monitor = staged is None or (hide and not moved)
                child, status, usage = os.wait4(pid, os.WNOHANG if monitor else 0)
                if child:
                    wall = time.monotonic() - start
                    break
                report = next(out.rglob("chnwb.parquet"), None)
                if report:
                    if staged is None:
                        staged = time.monotonic() - start
                    if hide and report.stat().st_size > 8192:
                        hide.rename(held)
                        moved = True
                time.sleep(0.1)
        finally:
            if moved:
                held.rename(hide)
    if hide and not moved:
        raise RuntimeError(f"Missed the file rename on {out}")
    if staged is None:
        raise RuntimeError(f"No staged water report on {out}, see {err}")
    return f"{staged:.3f}", f"{wall:.3f}", usage.ru_maxrss, os.waitstatus_to_exitcode(status)


def trial(writer, deck, number, mode, hide=False):
    out = RESULTS / f"{deck}-{number}-{mode}"
    err = out.with_suffix(".err")
    binary = "./control-bin" if mode == "control" else "./reader-bin"
    args = [binary, "watershed", f"{deck}/runs/pw0.run.toml", str(out), "--threads", "8"]
    path = Path(deck) / "output/H1.hbp" if hide else None
    info = measure(args + OPTIONS.get(mode, []), out, err, path)
    code = info[-1]
    if hide and mode == "floor":
        message = err.read_text()
        if code != 1 or "HBP hill 1 year 3:" not in message or "os error 2" not in message:
            raise RuntimeError(f"Unexpected refill result on {out}, see {err}")
        if out.exists() and any(out.iterdir()):
            raise RuntimeError(f"Partial publication on {out}")
    else:
        if code:
            raise RuntimeError(f"Exit {code} on {out}, see {err}")
        files = sorted((out / "interchange").iterdir())
        if len(files) != 15:
            raise RuntimeError(f"Unexpected report count on {out}")
        base = f"{deck}-1-control"
        hashes = "".join(f"{sha256(f.read_bytes()).hexdigest()}  {base}/interchange/{f.name}\n"
                         for f in files)
        hashes += f"{sha256(err.read_bytes()).hexdigest()}  {base}.err\n"
        reference = RESULTS / f"{deck}.sha256"
        if out.name == base:
            reference.write_text(hashes)
        elif hashes != reference.read_text():
            raise RuntimeError(f"Control mismatch on {out}")
    writer.writerow([deck, number, mode, *info])


def main():
    RESULTS.mkdir()
    rejected = RESULTS / "rejected"
    invalid = subprocess.run(["./reader-bin", "watershed", "nominal/runs/pw0.run.toml",
                              str(rejected), "--pass-memory-mib", "511"], capture_output=True)
    if invalid.returncode != 1 or b"at least 512 MiB" not in invalid.stderr or rejected.exists():
        raise RuntimeError("Invalid budget was not rejected before output")
    with (RESULTS / "trials.csv").open("x", newline="", buffering=1) as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["deck", "round", "mode", "staged_s", "wall_s", "peak_rss_bytes", "exit"])
        order = ["control", "floor", "default"]
        for number in range(1, 4):
            for mode in reversed(order) if number == 2 else order:
                trial(writer, "nominal", number, mode)
        trial(writer, "nominal", 4, "explicit")
        trial(writer, "wide", 1, "control")
        trial(writer, "wide", 1, "floor", hide=True)
        trial(writer, "wide", 2, "floor")
        trial(writer, "wide", 2, "explicit", hide=True)


if __name__ == "__main__":
    main()

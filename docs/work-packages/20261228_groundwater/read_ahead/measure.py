"""Manual GW8 follow-up. Monitor open events on a private, idle local pass directory."""

import csv
import ctypes
import os
import re
import selectors
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gw8"))
from bench import fingerprint, sha

OPEN = 0x20
OVERFLOW = 0x4000


def watch(folder, command, log):
    libc = ctypes.CDLL(None, use_errno=True)
    handle = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if handle < 0:
        raise OSError(ctypes.get_errno(), "inotify_init1")
    counts = Counter()
    with (
        os.fdopen(handle, "rb", buffering=0) as events,
        selectors.DefaultSelector() as poll,
    ):
        if libc.inotify_add_watch(handle, os.fsencode(folder), OPEN) < 0:
            raise OSError(ctypes.get_errno(), "inotify_add_watch")
        poll.register(events, selectors.EVENT_READ)
        with subprocess.Popen(command, stderr=log) as proc:
            while True:
                done = proc.poll() is not None
                if poll.select(0 if done else 0.5):
                    data = events.read(65536)
                    cursor = 0
                    while cursor < len(data):
                        _, mask, _, size = struct.unpack_from("iIII", data, cursor)
                        cursor += 16
                        name = data[cursor : cursor + size].rstrip(b"\0")
                        cursor += size
                        assert not mask & OVERFLOW
                        if mask & OPEN and re.fullmatch(rb"H[0-9]+\.hbp", name):
                            counts[name] += 1
                elif done:
                    break
            if proc.returncode:
                raise subprocess.CalledProcessError(proc.returncode, command)
    return counts


def run(writer, dest, name, exe, deck, hills, threads, size, enabled, expected):
    out = dest / name
    out.mkdir()
    cmd = [
        "/usr/bin/time",
        "-o",
        out / "time",
        "-f",
        "%e,%U,%S,%M",
        "taskset",
        "-c",
        f"16-{15 + threads}",
        exe,
        "watershed",
        deck,
        out / "output",
        "--threads",
        str(threads),
        "--pass-memory-mib",
        str(size),
    ]
    if enabled:
        cmd.append("--pass-read-ahead")
    with (out / "stderr").open("wb") as log:
        counts = watch((deck.parent.parent / "output").resolve(), cmd, log)
    assert len(counts) == hills and len(set(counts.values())) == 1, Counter(
        counts.values()
    )
    digest = fingerprint(out / "output"), sha(out / "stderr")
    if expected is not None:
        assert digest == expected, (name, digest, expected)
    timing = (out / "time").read_text().strip().split(",")
    writer.writerow(
        [
            name,
            sha(exe),
            sha(deck),
            threads,
            size,
            enabled,
            counts.total(),
            counts[b"H1.hbp"],
            *timing,
            *digest,
        ]
    )
    print(name, counts.total(), timing, flush=True)
    return digest


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use assertions")
    root, exe, dest = map(Path, sys.argv[1:])
    dest.mkdir()
    with (dest / "samples.csv").open("x", buffering=1) as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "case binary_sha256 deck_sha256 workers mib read_ahead opens per_hill wall_s user_s system_s peak_kib output_sha256 stderr_sha256".split()
        )
        expected = None
        for size, active in [(1024, False), (512, True), (1024, True), (4096, True)]:
            expected = run(
                writer,
                dest,
                "rule-" + (str(size) if active else "single"),
                exe,
                root / "full/Rule/runs/pw0.run.toml",
                601,
                10,
                size,
                active,
                expected,
            )
        expected = None
        for repeat in range(6):
            for active in [False, True] if repeat % 2 == 0 else [True, False]:
                name = f"d2-{repeat}-" + ("batched" if active else "single")
                expected = run(
                    writer,
                    dest,
                    name,
                    exe,
                    root / "formal/d2/runs/scale.toml",
                    1000,
                    8,
                    512,
                    active,
                    expected,
                )

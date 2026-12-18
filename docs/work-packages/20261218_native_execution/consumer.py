"""Manual Linux process probe. No production runner imports."""

import json
import os
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path


def advance(last, event):
    stage = event["event"]
    if stage == "validation":
        metric = next(k for k in ("read", "checked", "validated") if k in event)
    elif stage in ("simulation", "consolidate", "pass", "publish"):
        metric = {"simulation": "days", "consolidate": "rows", "pass": "bytes", "publish": "entries"}[
            stage
        ]
    elif stage == "finalize":
        metric = event["table"]
    else:
        return False
    key = (stage, event.get("id"), metric)
    value = 1 if stage == "finalize" else event[metric]
    if value <= last.get(key, 0):
        return False
    last[key] = value
    return True


def consume(binary, out, files, flags, log, hook=None, expected=True, extra=None):
    cmd = [binary, "hillslopes", out, *files, *flags]
    env = dict(
        os.environ,
        RAYON_NUM_THREADS="64",
        OMP_NUM_THREADS="64",
        WEPP_WQ_CONFIG="retired",
        WEPP_WQ_LAYER_FILE="ignored",
    )
    env.update(extra or {})
    progress = "--progress-json" in flags
    begin = time.monotonic()
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    events = []
    gaps, times, last = Counter(), {}, {}
    peak = active = volume = 0
    first = None
    live = set()
    days = {}
    with log.with_suffix(".stderr").open("wb") as err, log.with_suffix(".jsonl").open("wb") as raw:

        def drain():
            for block in iter(lambda: p.stderr.read(8192), b""):
                err.write(block)

        reader = threading.Thread(target=drain)
        reader.start()
        try:
            for line in p.stdout:
                t = time.monotonic() - begin
                raw.write(line)
                volume += len(line)
                event = json.loads(line)
                assert line.endswith(b"\n") and event["v"] == 1
                events.append(event)
                stage, hill = event["event"], event.get("id")
                if stage == "start":
                    live.add(hill)
                    active = max(active, len(live))
                elif stage == "terminal":
                    live.discard(hill)
                elif stage == "simulation":
                    assert event["days"] > days.get(hill, -1)
                    days[hill] = event["days"]
                if advance(last, event):
                    assert not advance(last, event)  # identical heartbeat
                    if first is None:
                        first = t
                    key = (stage, hill)
                    if key in times:
                        gaps[stage] = max(gaps[stage], t - times[key])
                    times[key] = t
                if hook:
                    hook(p, event)
            _, status, usage = os.wait4(p.pid, 0)
            p.returncode = os.waitstatus_to_exitcode(status)
            peak = usage.ru_maxrss
        finally:
            if p.returncode is None:
                p.kill()
                p.wait()
            reader.join()
    elapsed = time.monotonic() - begin
    assert (p.returncode == 0) == expected, (cmd[:4], log)
    if progress:
        terminal = [e for e in events if e["event"] == "terminal"]
        assert sorted(e["index"] for e in terminal) == list(range(len(files)))
        summary = events[-1]
        assert summary["event"] == "summary" and summary["published"] == expected
        assert summary["selected"] == len(files) == summary["attempted"] + summary["unattempted"]
        for status in ("succeeded", "failed", "unattempted"):
            assert summary[status] == sum(e["status"] == status for e in terminal)
        assert active <= events[0]["threads"]
        failures = [e for e in events if e["event"] == "failure"]
        assert len(failures) == summary["failed"]
        assert failures == sorted(failures, key=lambda e: (e["id"] is None, e["id"], e["index"]))
    else:
        assert not events
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(
        log.name,
        f"{elapsed:.4f}s {len(files) / elapsed:.2f}/s {peak}KiB {size}B",
        f"active={active} messages={len(events)} bytes={volume}",
        "first_ms",
        round(1000 * (first or 0), 2),
        "max_ms",
        {k: round(1000 * v, 2) for k, v in gaps.items()},
        flush=True,
    )
    return events, elapsed


if __name__ == "__main__":
    # Run in a private copy of the verified Blackwood archive.
    controls = sorted(Path("runs").glob("p[0-9]*.run.toml"), reverse=True)
    assert len(controls) == 625
    consume(sys.argv[1], Path("output"), controls, sys.argv[2:], Path("events"))

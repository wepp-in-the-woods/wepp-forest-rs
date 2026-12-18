"""Manual overhead and concurrency probe. Start with staged private inputs."""

import shutil
import sys
from pathlib import Path
from statistics import median

from consumer import consume


def main(binary, blackwood, chemistry, root):
    root.mkdir()
    for name, ids in [("long", [1]), ("mixed", [1, 3, 11, 7, 8]), ("blackwood", list(range(32, 0, -1)))]:
        times = {False: [], True: []}
        for i, enabled in enumerate([False, True, True, False, False, True]):
            label = root / f"{name}-{i}"
            files = []
            if name == "blackwood":
                files = [blackwood / f"p{hill}.run.toml" for hill in ids]
            else:
                for hill in ids:
                    runs = label / str(hill)
                    shutil.copytree(
                        chemistry / str(hill) / "runs",
                        runs,
                        ignore=shutil.ignore_patterns("*.wq.csv", "layers.csv"),
                    )
                    files.append(runs / "hill.toml")
            flags = ["--threads", "4"]
            if enabled:
                flags.append("--progress-json")
            seen = []

            def live(p, event, seen=seen):
                if event["event"] == "simulation" and event["days"] == 128 and not seen:
                    seen.append(p.poll() is None)

            events, elapsed = consume(binary, label / "output", files, flags, label, live)
            if enabled:
                assert seen == [True]
                if len(ids) > 1:
                    running = set()
                    for e in events:
                        if e["event"] == "terminal":
                            break
                        if e["event"] == "simulation" and e["days"] > 0:
                            running.add(e["id"])
                    assert len(running) > 1
            times[enabled].append(elapsed)
        off, on = map(median, times.values())
        print(name, "median off/on seconds", off, on, "delta %", 100 * (on / off - 1), flush=True)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

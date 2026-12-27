"""Isolated coefficient screen on the archived root study decks."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOTS = Path(__file__).resolve().parents[1] / "roots"
sys.path.insert(0, str(ROOTS))
from extract import MAPS
from panel import launch

LEVELS = {"cedar": [110, 120, 95, 80, 65, 50], "blackwood": [95, 80, 65, 50]}


def cases():
    for b, levels in LEVELS.items():
        for soil in ["source", "prepared"] if b == "cedar" else ["source"]:
            ids = (
                sorted(MAPS.loc[MAPS.basin == b, "hill"].unique())
                if soil == "source"
                else [1]
            )
            for mode in "DS":
                for level in levels:
                    yield b, soil, mode, level, ids


def stage(old, home, level, base):
    for name in ["study-arm", "inflow"]:
        (home / name).symlink_to(old / name)
    runs = home / "runs"
    runs.mkdir()
    for f in (old / "runs").iterdir():
        if f.name != "pmetpara.txt":
            (runs / f.name).symlink_to(f)
            continue
        rows = f.read_text().splitlines()
        assert int(rows[0]) == len(rows) - 1
        for i in range(1, len(rows)):
            parts = rows[i].split(",")
            assert float(parts[1]) == base / 100
            parts[1] = str(level / 100)
            rows[i] = ",".join(parts)
        (runs / f.name).write_text("\n".join(rows) + "\n")


def main(prior, work, workers):
    binary = prior / "model/target/release/wepp-forest-rs"
    jobs = []
    for b, soil, mode, level, ids in cases():
        old = prior / b / f"{mode}-{soil}"
        home = work / b / f"{mode}-{soil}-{level}"
        home.parent.mkdir(exist_ok=True)
        if level == LEVELS[b][0]:
            home.symlink_to(old)
            continue
        home.mkdir()
        stage(old, home, level, LEVELS[b][0])
        for h in ids:
            with (old / f"{h}.err").open("rb") as f:
                f.seek(-300, 2)
                cost = float(f.readlines()[-1].split()[1])
            jobs.append((cost, binary, home, h, None))
    jobs.sort(key=lambda j: (j[0] > 90, j[3] == 1, j[0]), reverse=True)
    print(len(jobs), "replays", flush=True)
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(launch, jobs))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]))

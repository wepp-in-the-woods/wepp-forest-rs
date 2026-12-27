"""Deliberately vary depth and area across a single connection."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from run_links import replay, stage
from wetting import read as hourly

# isort: split
# run_links loads the N5 reader.
from hills import calendar, read


def prepare(work, mode, arm, first):
    home = work / "step" / f"{mode}-{arm}-{first}"
    src = work / "uniform" / f"{mode}-{arm}-2/runs"
    stage(home, arm)
    dest = home / "runs"
    dest.mkdir()
    for f in src.iterdir():
        if f.suffix not in [".slp", ".sol"]:
            (dest / f.name).symlink_to(f)
    (dest / "p1.slp").write_text(
        "97.5\n2\n193.9857 160.0\n2 60\n0.0, 0.20 1.0, 0.20\n2 20\n0.0, 0.20 1.0, 0.20\n"
    )
    header, profiles = (src / "p1.sol").read_text().split("Any comments:\n2 1\n")
    long = profiles[: len(profiles) // 2]
    assert profiles == long * 2
    name, a, b, c, _d, last = long.splitlines()
    short = "\n".join(
        [name.replace("\t 4\t", "\t 3\t"), a, b, c.replace("940.0 ", "400 "), last, ""]
    )
    assert short.splitlines()[0] != name and short.splitlines()[3].startswith("400 ")
    (dest / "p1.sol").write_text(
        header
        + "Any comments:\n2 1\n"
        + (long + short if first == 1600 else short + long)
    )
    return home, 1, 0


def report(work):
    rows = []
    for home in sorted((work / "step").iterdir()):
        mode, arm, first = home.name.split("-")
        (home / "output").mkdir(exist_ok=True)
        link = home / "output/H1.hbp"
        if not link.exists():
            link.hardlink_to(home / "hills/1/H1.hbp")
        x, a, _, _ = read(home, 1, calendar("cedar"), False)
        assert a["area"] == 12800 and a["ofes"] == 2
        t = pd.DataFrame(hourly(home / "1.err", "cedar", mode, arm, 0)[0])
        assert set(t.area) == {9600, 3200}
        for y, j in [(1994, 299), (1994, 300), (1999, 329)]:
            date = pd.Timestamp(y, 1, 1) + pd.Timedelta(days=j - 1)
            g = t.query("year==@y and julian==@j and ofe==2")
            r = x.loc[date] / a["area"]
            assert abs(g.final_side.sum() * 1000 / a["area"] - r.lateral) < 0.0001
            rows.append(
                {
                    "mode": mode,
                    "arm": arm,
                    "first": first,
                    "date": date.date(),
                    "inflow_m3": g.internal.sum(),
                    "deeper_m3": g.fallback.sum(),
                    "fallback_mm": g.fallback.sum() * 1000 / 3200,
                    "surface": r.surface,
                    "lateral": r.lateral,
                    "base": r.base,
                    "delivery": r.surface + r.lateral + r.base,
                }
            )
    pd.DataFrame(rows).to_csv(work / "step.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 2:
        replay.binary = w / "model/target/release/wepp-forest-rs"
        tasks = [
            prepare(w, m, k, f)
            for m in "DS"
            for k in ["top", "same"]
            for f in (1600, 400)
        ]
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(replay.launch, tasks))
        assert not any(results)
    report(w)

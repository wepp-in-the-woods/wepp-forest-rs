"""Reduce completed runs and require exact D6 parity before reporting speed."""

import csv
import hashlib
import re
import sys
import tomllib
from datetime import date
from pathlib import Path

import pandas as pd
from build_speed import BIN, REFERENCE, U4, digest
from run_speed import PILOT, TABLE, archive, output, panel


def identity(files):
    listing = "".join(f"{files[f]}  {f}\n" for f in sorted(files))
    return hashlib.sha256(listing.encode()).hexdigest()


def readlog(home, days, columns):
    assert (home / "exit").read_text().strip() == "0"
    data = []
    with (home / "err").open() as stream:
        for line in stream:
            if line.startswith(("GRID,", "SYNC,", "balance=")):
                data.append(line)
    cost, wall, user, system, rss = line.split()
    assert cost == "cost"
    grid = [row.split(",") for row in data if row.startswith("GRID,")]
    assert len(grid) == columns and all(int(g[3]) == 8 for g in grid)
    assert all(int(g[2]) == max(1, -(-float(g[1]) // 2)) for g in grid)
    assert sum(s.startswith("SYNC,true,8,") for s in data) == 1
    ledgers = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)",
        "".join(data),
    )
    assert {a[0] for a in ledgers} == {
        "surface",
        "soil",
        "hill",
        "lateral",
        "link",
    } and len(ledgers) == 5
    for label, n, drift, peak, bound in ledgers:
        assert int(n) == days and abs(float(peak)) <= float(bound)
        if label == "hill":
            residual = float(peak)
            cumulative = float(drift)
    return {
        "wall_s": float(wall),
        "cpu_s": round(float(user) + float(system), 2),
        "rss_kib": int(rss),
        "hill_max_m3": residual,
        "hill_drift_m3": cumulative,
        "strips": sum(int(g[2]) for g in grid),
    }, data


def runset(root, stage, cases, kinds):
    info = {
        (r["basin"], int(r["hill"])): r
        for r in csv.DictReader((TABLE / "panel.csv").open())
    }
    binaries = {
        name: digest(
            {"base": REFERENCE, "u4": U4 / "model"}.get(name, root / name / "model")
            / BIN
        )
        for name in kinds
    }
    rows = []
    for b, h in cases:
        short = stage.startswith("wet")
        row = info[b, h]
        years = 1 if short else int(row["years"])
        days = (date(1980 + years, 1, 1) - date(1980, 1, 1)).days
        n = int(row["ofes"])
        dest = root / stage / b / str(h) / "D"
        ref = dest / "base" if short else archive(b, h)
        files = output(ref)
        assert len(files) == 11
        _, entries = readlog(ref, days, n)
        src = archive(b, h) / "runs"
        name = f"p{h}.run.toml"
        original = tomllib.loads((src / name).read_text())
        original["years"] = years
        names = [k for k in original["inputs"].values() if isinstance(k, str)]
        hashes = {v: digest(src / v) for v in names}
        for kind in kinds:
            home = dest / kind
            assert (home / "binary").read_text().strip() == binaries[kind]
            deck = home / "runs"
            assert tomllib.loads((deck / name).read_text()) == original
            assert all(digest(deck / v) == hashes[v] for v in names)
            for marker in ("sync", "trial", "study-arm", "inflow"):
                assert (home / marker).read_bytes() == (
                    archive(b, h) / marker
                ).read_bytes()
            assert not any(
                (home / k).exists() for k in ["discharge", "fixed-window", "probe"]
            )
            measurements, actual = readlog(home, days, n)
            assert entries == actual and files == output(home), home
            rows.append(
                dict(
                    stage=stage,
                    basin=b,
                    hill=h,
                    ofes=n,
                    days=days,
                    arm=kind,
                    core=int((home / "core").read_text()),
                    **measurements,
                    deck=identity({**hashes, name: digest(deck / name)}),
                    result=identity(files),
                    binary=binaries[kind],
                )
            )
    return pd.DataFrame(rows)


def summarize(data):
    parts = []
    for name, subset in [
        ("all", data),
        ("single", data[data.ofes == 1]),
        ("multi", data[data.ofes > 1]),
        ("cedar", data[data.basin == "cedar"]),
        ("blackwood", data[data.basin == "blackwood"]),
    ]:
        for kind, x in subset.groupby("arm"):
            ref = subset[subset.arm == "base"].set_index(["basin", "hill"])
            y = x.set_index(["basin", "hill"])
            delta = y.wall_s - ref.wall_s
            parts.append(
                {
                    "group": name,
                    "arm": kind,
                    "hills": len(y),
                    "days": y.days.sum(),
                    "wall_sum_s": y.wall_s.sum(),
                    "cpu_sum_s": y.cpu_s.sum(),
                    "rss_max_kib": y.rss_kib.max(),
                    "wall_relative": y.wall_s.sum() / ref.wall_s.sum(),
                    "faster": (delta < 0).sum(),
                    "max_delay_s": delta.max(),
                    "max_gain_s": -delta.min(),
                    "worst_m3": y.hill_max_m3.abs().max(),
                    "drift_m3": y.hill_drift_m3.abs().max(),
                }
            )
    return pd.DataFrame(parts)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()

    def save(df, key):
        df.to_csv(root / (key + ".csv"), index=False, float_format="%.12g")

    arms = ["base", "resume", "fast"]
    pilots = pd.concat(
        [
            runset(
                root,
                f"wet{i}",
                PILOT,
                ["base", "u4", "live", "lean"] if i < 3 else arms,
            )
            for i in range(1, 6)
        ]
    )
    assert pilots.groupby(["basin", "hill"]).result.nunique().eq(1).all()
    save(pilots, "pilots")
    if "pilot" not in sys.argv:
        data = runset(root, "panel0", panel(), arms)
        save(data, "histories")
        stats = summarize(data)
        save(stats, "summary")
        print(stats.to_string(index=False))

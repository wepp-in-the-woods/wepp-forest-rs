"""Reduce the R4a annual pass scan and the matched instrumented hill replays."""

import struct
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from freeze import ARMS, R4, check
from hills import HILLS

DATES = pd.date_range("1980-01-01", "2003-12-31")
COUNTERS = [
    "return_only",
    "with_direct",
    "with_inlet",
    "with_both",
    "direct_no_return",
    "inlet_no_return",
    "idle",
    "stock",
    "steps",
    "forcing",
    "quiet",
    "midnight",
    "water_steps",
    "opening",
    "closing",
    "queued",
    "only_s",
    "mixed_s",
    "other_s",
    "idle_s",
    "chain_s",
    "pack_s",
    "zip_s",
]


def save(df, path):
    df.to_csv(
        path,
        index=False,
        float_format="%.10g",
        compression={"method": "gzip", "mtime": 0} if path.suffix == ".gz" else None,
    )


def inventory(x, s, dest):
    assert (
        s / "scan.log"
    ).read_text().strip() == "Day 72 Surface 280 Arrivals 6912 hourly 96"
    activity = pd.read_csv(R4 / "activity.csv").set_index(["arm", "hill"])
    year_rows = []
    by_hill = []
    for a in ARMS:
        scan = s / ("scan-" + a)
        for h in range(1, 865):
            folder = x / a / str(h)
            annual = np.loadtxt(scan / f"{h}.csv", delimiter=",", dtype=np.int64)
            assert (annual[:, 0] == h).all() and (
                annual[:, 1] == np.arange(1980, 2004)
            ).all()
            # Verify the raw and stored lengths independently of the Rust parser.
            with (folder / "pass.hbp").open("rb") as f:
                head = f.read(300000)
            n = 24 * 366
            offset = head.index(struct.pack("<IIiH", n, 1, 1980, 1)) + 4 + 29 * n
            assert struct.unpack_from("<I", head, offset) == (24,)
            lengths = np.array(
                [
                    struct.unpack_from("<II", head, offset + 4 + 37 * j + 20)
                    for j in range(24)
                ]
            )
            assert np.array_equal(lengths[:, 0], annual[:, 5])
            for r, raw in zip(annual, lengths[:, 1]):
                year_rows.append([a, *r, raw])
            flags = np.fromfile(scan / f"{h}.tags", "u1")
            event = flags & 1 > 0
            zero = event & ((flags & 14) == 0)
            t = np.fromfile(folder / "terminal", "<f8").reshape(-1, 7)
            assert len(flags) == len(t) == len(DATES)
            assert event.sum() == annual[:, 3].sum() == activity.loc[(a, h), "events"]
            assert zero.sum() == annual[:, 4].sum()
            assert (t[zero, 5] == 0).all()
            # Only gross wire scalars have a quantum. Never round an export test.
            half_quantum = 0.5e-9
            assert np.array_equal((flags[zero] & 16) > 0, t[zero, 6] >= half_quantum)
            assert np.array_equal((flags[zero] & 32) > 0, t[zero, 4] >= half_quantum)
            by_hill.append(
                (
                    a,
                    h,
                    event.sum(),
                    zero.sum(),
                    (zero & (t[:, 3] > 0)).sum(),
                    (zero & (t[:, 4] > 0)).sum(),
                    (zero & (t[:, 6] > 0)).sum(),
                    (zero & (flags & 16 > 0)).sum(),
                    (zero & (flags & 32 > 0)).sum(),
                    (~np.isin(flags & 14, [0, 14])).sum(),
                    (folder / "pass.hbp").stat().st_size,
                )
            )
    raw = pd.DataFrame(
        year_rows,
        columns=[
            "arm",
            "hill",
            "year",
            "days",
            "events",
            "zero",
            "stored",
            "convert_ns",
            "drop_ns",
            "read_ns",
            "scan_ns",
            "raw",
        ],
    )
    by = pd.DataFrame(
        by_hill,
        columns=[
            "arm",
            "hill",
            "events",
            "zero",
            "det",
            "dep",
            "complete",
            "wire_det",
            "wire_dep",
            "discordant",
            "file_bytes",
        ],
    )
    save(raw[["arm", "hill", "year", "stored", "raw"]], dest / "blocks.csv.gz")
    annual = raw.drop(columns=["hill"]).groupby(["arm", "year"], as_index=False).sum()
    annual["live_bytes"] = 72 * annual.days + (280 + 6912 + 96) * annual.events
    annual["zero_class_bytes"] = 5760 * annual.zero
    save(annual.drop(columns=["scan_ns", "read_ns"]), dest / "annual.csv")
    save(by, dest / "inventory.csv")
    times = (
        raw.groupby("arm")[["read_ns", "scan_ns", "convert_ns", "drop_ns"]].sum() / 1e9
    )
    save(
        times.reset_index().rename(columns=lambda k: k.replace("_ns", "_s")),
        dest / "scan.csv",
    )
    print(by.drop(columns="hill").groupby("arm").sum().T, times)
    print(annual.loc[annual.groupby("arm").live_bytes.idxmax()].T)


def hills(x, s, dest):
    idx = pd.read_csv(R4 / "handoff.csv.gz").set_index(["arm", "hill"])
    frames = []
    costs = []
    for a in ARMS:
        for h in HILLS:
            folder = s / a / str(h)
            r = idx.loc[(a, h)]
            for f, k in [
                ("pass.hbp", "hbp"),
                ("water", "water_sha"),
                ("terminal", "terminal_sha"),
            ]:
                check(folder / f, r[k])
            profile = np.fromfile(folder / "probe", "<u8").reshape(
                len(DATES), len(COUNTERS)
            )
            assert np.array_equal(profile[:, 0], profile[:, 7:11].sum(axis=1))
            frame = pd.DataFrame(profile, columns=COUNTERS)
            frame["date"] = DATES
            frame["arm"] = a
            frame["hill"] = h
            tags = np.fromfile(s / f"scan-{a}" / f"{h}.tags", "u1")
            frame["outlet"] = np.select(
                [tags & 14 > 0, tags & 1 > 0], ["export", "zero"], "none"
            )
            t = np.fromfile(folder / "terminal", "<f8").reshape(-1, 7)
            for col, v in zip(["det", "dep", "export", "complete"], t[:, 3:].T):
                frame[col] = v > 0
            lines = (folder / "log").read_text().splitlines()
            final, write = map(
                int, next(v for v in lines if v.startswith("profile,")).split(",")[1:]
            )
            wall, user, system, rss = map(
                float, next(v for v in lines if v.startswith("cost,")).split(",")[1:]
            )
            costs.append(
                (a, h, wall, user + system, int(rss), final / 1e9, write / 1e9, r.hbp)
            )
            frames.append(frame)
    df = pd.concat(frames, ignore_index=True)
    keys = ["arm", "hill", "outlet"]
    df["days"] = 1
    df["return_days"] = df.return_only > 0
    df["quiet_days"] = df.quiet > 0
    df["carry_days"] = df.opening > 0
    df["settled_days"] = df.dep & ~df.det
    agg = df.drop(columns="date").groupby(keys, as_index=False).sum()
    for name in COUNTERS[16:]:
        agg[name] = agg[name] / 1e9
    save(agg, dest / "cross.csv")
    costs = pd.DataFrame(
        costs,
        columns=[
            "arm",
            "hill",
            "wall_s",
            "cpu_s",
            "rss_kib",
            "final_s",
            "write_s",
            "pass_sha",
        ],
    )
    save(costs, dest / "hills.csv")
    # Preserve a compact date-keyed cross-tabulation independent of timing jitter.
    fields = (
        keys
        + ["date"]
        + COUNTERS[:12]
        + COUNTERS[13:16]
        + ["det", "dep", "export", "complete"]
    )
    save(df[fields], dest / "daily.csv.gz")
    print(agg.drop(columns=["hill", "outlet"]).groupby("arm").sum().T)
    print(costs.groupby("arm")[["cpu_s", "final_s", "write_s"]].sum())
    print(
        agg.groupby(["arm", "outlet"])[
            ["days", "return_days", "quiet_days", "carry_days", "return_only", "quiet"]
        ].sum()
    )


if __name__ == "__main__":
    x, s, dest = map(Path, sys.argv[1:4])
    dest.mkdir(exist_ok=True)
    for op in sys.argv[4:]:
        {"inventory": inventory, "hills": hills}[op](x, s, dest)

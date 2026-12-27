"""Reduce natural and diagnostic winter replays without changing any archive."""

import io
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from exports import MANIFEST, hashes, ledgers, paths, read, series, sha
from winter_runs import BINARY, trials

OPEN = "day col min_c max_c precip_m swe_m tail_m frozen front_m thaw_m surface_ice_m retired timed natural used"
CLOSE = "day col snowfall_m close_swe_m close_tail_m liquid_m hourly"
HOUR = "day air_c raw_air_c snow_depth_m front_end_m thaw_end_m surface_ice_end_m retired_end"
HEAT = "day adjusted_c resistance flux lower branch start_front_m start_thaw_m theta frozen_m ice_m flag total_ice_m height_m residue_m pond_m bottom_m"


def trace(root):
    logs = defaultdict(list)
    with (root / "1.log").open() as log:
        for line in log:
            tag, _, rest = line.partition(",")
            if tag in ("OPEN", "CLOSE", "HOUR", "HEAT"):
                logs[tag].append(rest)

    def table(tag, fields):
        return pd.read_csv(io.StringIO("".join(logs[tag])), names=fields.split())

    daily = table("OPEN", OPEN).merge(
        table("CLOSE", CLOSE), on=["day", "col"], validate="one_to_one"
    )
    assert (daily.frozen == ((daily.front_m > 0) | (daily.surface_ice_m >= 1e-5))).all()
    assert (
        daily.natural
        == (
            (daily.min_c <= 0)
            | (daily.swe_m > 0)
            | (daily.tail_m > 0)
            | daily.frozen
            | daily.timed
        )
    ).all()
    heat = None
    probes = []
    if logs["HEAT"]:
        # A warm hour can return before computing heat.
        pending = None
        rows = []
        with (root / "1.log").open() as log:
            for line in log:
                if line.startswith("HEAT,"):
                    assert pending is None
                    pending = line.split(",", 1)[1]
                elif line.startswith("PROBE,"):
                    day, label, *vals = line.strip().split(",")[1:]
                    probes.append([int(day), len(rows), label, *map(float, vals)])
                elif line.startswith("HOUR,"):
                    rows.append(
                        pending
                        or (line.split(",")[1] + "," * (len(HEAT.split()) - 1) + "\n")
                    )
                    pending = None
        logs["HEAT"] = rows
        heat = table("HEAT", HEAT)
        hourly = table("HOUR", HOUR)
        assert heat.day.equals(hourly.day) and pending is None
        assert (hourly.groupby("day").size() == 24).all()
        heat = heat.join(hourly.drop(columns="day"))
        heat["hour"] = heat.groupby("day").cumcount() + 1
        probe = pd.DataFrame(
            probes,
            columns=[
                "day",
                "pos",
                "test",
                "pond_m",
                "capacity_m",
                "left_m",
                "ice_m",
                "frozen_m",
                "flag",
                "front_m",
            ],
        )
        probe["hour"] = heat.hour.to_numpy()[probe.pos]
        actual = probe.query("test=='actual'")
        assert (probe.groupby("pos").size() == 7).all()
        for a, b in [
            ("pond_m", "pond_m"),
            ("front_m", "front_end_m"),
            ("ice_m", "surface_ice_end_m"),
        ]:
            np.testing.assert_allclose(
                actual[a], heat.loc[actual.pos, b], rtol=0, atol=np.finfo(float).eps
            )
        return daily, heat, probe.drop(columns="pos")
    return daily, None, None


def condition(work, archive, build, arm, t, k, n):
    root = work / build / f"{arm}-{n}-{k}"
    path = f"integrated/{t}-{k}/cedar/D-room-{n}"
    old = archive / path
    expect = MANIFEST.loc[path]
    row = hashes(root)
    for field in row:
        if arm == "observed" or field in ("spec", "deck"):
            assert row[field] == expect[field], (path, field)
    row.update(ledgers(root, paths("cedar"), k))
    row.update(binary=sha(work / build / BINARY), build=build, arm=arm, n=n, clock=k)
    daily, hourly, probe = trace(root)
    assert len(daily) == n * (24 if build == "winter" else 11)
    changed = daily[daily.natural != daily.used]
    assert changed[["day", "col"]].values.tolist() == (
        [[60, 25]] if arm == "inverted" else []
    )
    if arm == "inverted":
        before = (paths("cedar") < "1997-03-01").sum()
        for name, count in (("wat", n), ("pass", 1)):
            file = f"hills/1/interchange/H.{name}.parquet"
            left, right = [
                pq.read_table(folder / file).slice(0, before * count)
                for folder in (root, old)
            ]
            assert left.equals(right)
    return row, daily, hourly, probe


def march(work, archive, out):
    base = {}
    for arm, t, k, n in trials():
        row, daily, _, _ = condition(work, archive, "winter", arm, t, k, n)
        out["winter_manifest"].append(row)
        root = work / "winter" / f"{arm}-{n}-{k}"
        x = series(root / "hills/1", work / "hours", "cedar", n)
        if arm == "observed":
            base[k, n] = daily
        else:
            fields = OPEN.split()[:-1]
            a = base[k, n].query("day==60")[fields]
            pd.testing.assert_frame_equal(a, daily.query("day==60")[fields])
        for day in (59, 60, 61, 62):
            date = pd.Timestamp(1997, 1, 1) + pd.Timedelta(days=day - 1)
            r = daily[daily.day == day]
            out["march"].append(
                dict(
                    arm=arm,
                    n=n,
                    clock=k,
                    date=date,
                    active=r.used.sum(),
                    icy=r.frozen.sum(),
                    snow=(r.swe_m > 0).sum(),
                    **x.loc[
                        date, ["surface", "peak", "liquid", "swe", "ice", "stock"]
                    ].to_dict(),
                    week=x.surface.loc[date : date + pd.Timedelta(days=6)].sum(),
                )
            )
        if n == 40:
            r = daily[daily.col == 25].copy()
            out["gate"].extend(r.assign(arm=arm, clock=k).to_dict("records"))
        else:
            focus = daily[daily.day.isin([60, 61]) & daily.col.between(49, 54)]
            out["candidate"].extend(focus.to_dict("records"))
    for k in (8, 16):
        native, flip = [
            pd.DataFrame(out["gate"]).query("arm==@a and clock==@k").set_index("day")
            for a in ("observed", "inverted")
        ]
        on, off = (native, flip) if k == 8 else (flip, native)
        assert on.used[60] and not off.used[60] and on.used[61] and off.used[61]
        # The March 1 snow storage is released the following day.
        np.testing.assert_allclose(
            [off.liquid_m[60] - on.liquid_m[60], on.liquid_m[61] - off.liquid_m[61]],
            on.close_swe_m[60],
            rtol=0,
            atol=24 * np.finfo(float).eps,
        )
    for n in (40, 80, 160):
        for k in (8, 16, 32):
            name = f"integrated/0.5-{k}/cedar/D-room-{n}"
            x = pd.read_parquet(work / "cache" / name)
            days = paths("cedar")
            w = read(
                archive / name / "hills/1/interchange/H.wat.parquet",
                ["Snow-Water", "frozwt"],
                days,
            )
            d = days.get_loc("1997-03-01")
            snowy = w["Snow-Water"][d] > 0
            icy = w["frozwt"][d] > 0
            first_clear = [
                days[d + np.flatnonzero(col[d:] == 0)[0]]
                for col in w["frozwt"][:, icy].T
            ]
            out["grids"].append(
                {
                    "n": n,
                    "clock": k,
                    "snow_columns": " ".join(map(str, np.where(snowy)[0] + 1)),
                    "ice_columns": " ".join(map(str, np.where(icy)[0] + 1)),
                    "earliest_clear": min(first_clear),
                    "latest_clear": max(first_clear),
                    "swe": x.swe.iloc[d],
                    "ice": x.ice.iloc[d],
                    "surface": x.surface.iloc[d + 1],
                    "peak": x.peak.iloc[d + 1],
                    "week": x.surface.iloc[d + 1 : d + 8].sum(),
                }
            )


def main(work, archive):
    out = defaultdict(list)
    march(work, archive, out)
    for k in (8, 16):
        row, daily, heat, probe = condition(work, archive, "pond", "observed", 1, k, 40)
        out["winter_manifest"].append(row)
        out["gate"].extend(
            daily[daily.col == 25].assign(arm="observed", clock=k).to_dict("records")
        )
        out["pond"].extend(probe.assign(clock=k).to_dict("records"))
        out["heat"].extend(heat.assign(clock=k).to_dict("records"))
    for name, rows in out.items():
        pd.DataFrame(rows).to_csv(
            work / f"{name}.csv",
            index=False,
            float_format="%.17g" if name == "pond" else "%.15g",
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

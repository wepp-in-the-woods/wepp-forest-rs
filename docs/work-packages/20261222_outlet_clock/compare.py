"""Check the side network at each clock, then compare aligned outlet series."""

import math
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise
from pathlib import Path

import numpy as np
import pyarrow.csv as pc
import pyarrow.parquet as pq

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261222_side_inflows")
)
from verify import SLOTS, kamloops, rows, trace, verify, write

# Preserve the two hills' focus days and the earlier midnight and small-event controls.
FOCUS = ("2021/003", "2023/344", "2024/358", "2025/074", "2025/075", "2025/352")


def check(item):
    root, d = item
    site = root / "net" / str(d) / "1143"
    path = site / "1"
    totals, hills, bounds, years, daily, errors = verify(root / "net", str(d))
    peaks = [r for r in kamloops["parquet"](path, "chan.out") if r["Elmt_ID"] == 5]
    events = [r for r in kamloops["parquet"](path, "ebe_pw0") if r["element_id"] == 5]
    steps = pc.read_csv(path / "sediment_steps.csv")
    assert len(steps) == SLOTS * len(daily)

    def column(key):
        v = steps[key].to_numpy().reshape(len(daily), SLOTS)
        assert np.all(np.isfinite(v) & (v >= 0))
        return v

    assert np.all(column("element") == 5)
    assert np.all(column("end_s") == np.arange(1, SLOTS + 1) * 600)
    assert np.all(column("opening_m3").ravel()[1:] == column("closing_m3").ravel()[:-1])
    assert column("opening_m3")[0, 0] == 0.0
    water = 600 * column("mean_m3_s")
    load = sum(column(f"class{k}_kg") for k in range(1, 6))
    column_year, column_day = column("year"), column("day")
    stream = zip(
        daily,
        peaks,
        events,
        rows(path / "sediment_budget.csv"),
        trace(site / "probe.log"),
        strict=True,
    )
    # Dry days have one row. Peak-only WSHCHR compares time zero last.
    table = pq.read_table(
        site / "samples/interchange/chan.out.parquet", filters=[("Elmt_ID", "=", 5)]
    )
    q = table["Peak_Discharge (m^3/s)"].to_numpy()
    ends = table["Time (s)"].to_numpy()
    keys = table["year"].to_numpy().astype(int) * 1000 + table["julian"].to_numpy()
    start = 0
    endpoints = np.zeros((len(daily), SLOTS + 1))
    for i, (day, peak, event, budget, v) in enumerate(stream):
        y, j = map(int, day["date"].split("/"))
        assert (
            (y, j) == (peak["year"], peak["julian"]) == (event["year"], event["julian"])
        )
        assert np.all(column_year[i] == y) and np.all(column_day[i] == j)
        assert peak["Peak_Discharge (m^3/s)"] == event["peak_runoff"]
        assert np.float32(day["outlet_m3"]) == event["runoff_volume"]
        kamloops["close"](day["outlet_m3"], math.fsum(water[i]))
        kamloops["close"](day["outlet_kg"], math.fsum(load[i]))
        kamloops["close"](day["outlet_kg"], event["sediment_yield"])
        stop = np.searchsorted(keys, y * 1000 + j, side="right")
        assert keys[start] == y * 1000 + j
        hydro = endpoints[i]
        hydro[0] = endpoints[i - 1, -1] if i else 0.0
        if stop - start == 1:
            assert ends[start] == 86400 and q[start] == 0
        else:
            assert np.array_equal(ends[start:stop], np.arange(1, SLOTS + 1) * 600)
            hydro[1:] = q[start:stop]
        start = stop
        assert np.array_equal((hydro[1:] + hydro[:-1]) * 300, water[i])
        assert max(hydro) == event["peak_runoff"]
        pos = 1 + np.argmax(hydro[1:])
        winner = pos if hydro[pos] >= hydro[0] and hydro[pos] > 0 else 0
        assert 600 * winner == peak["Time (s)"]
        day.update(
            ceiling_s=60 // d,
            peak_m3_s=event["peak_runoff"],
            peak_s=int(peak["Time (s)"]),
            hill_kg=budget["hills_kg"],
            water_stock_m3=sum(v[28:31]),
            opening_suspended_kg=budget["opening_suspended_kg"],
        )
    assert start == len(keys)
    return (totals, hills, bounds, years, errors), daily, water, load, endpoints


def run(root, clocks):
    with ProcessPoolExecutor(len(clocks)) as pool:
        results = list(pool.map(check, [(root, d) for d in clocks]))
    tables, days, flows, loads, endpoints = zip(*results, strict=True)
    out = root / "analysis"
    out.mkdir(exist_ok=True)
    for name, table in zip(
        ("totals", "hills", "windows", "years", "errors"),
        zip(*tables, strict=True),
        strict=True,
    ):
        write(out / (name + ".csv"), [row for group in table for row in group])
    dates = [r["date"] for r in days[0]]
    focus = {dates.index(x) for x in FOCUS}
    peaks = []
    switches = []
    changes = []
    for n, history in enumerate(days):
        assert dates == [r["date"] for r in history]
        limit = history[0]["ceiling_s"]
        peak = max(history, key=lambda r: r["peak_m3_s"])
        for field, values in (("volume_m3", flows[n]), ("load_kg", loads[n])):
            i, t = np.unravel_index(values.argmax(), values.shape)
            focus.add(i)
            peaks.append(
                {
                    "ceiling_s": limit,
                    "quantity": field,
                    "date": dates[i],
                    "end_s": 600 * (t + 1),
                    "value": values[i, t],
                    "total_variation": np.abs(np.diff(values.ravel())).sum(),
                }
            )
        peaks.append(
            {
                "ceiling_s": limit,
                "quantity": "peak_m3_s",
                "date": peak["date"],
                "end_s": peak["peak_s"],
                "value": peak["peak_m3_s"],
                "total_variation": "",
            }
        )
    # Track the timing-sensitive pulse from the previous hill refinement.
    detail = []
    day = dates.index("2024/358")
    for n, d in enumerate(clocks):
        raw = subprocess.check_output(
            [
                root / "1/target/release/examples/intervals",
                root / f"runs/1143/{d}/reports/H1.hbp",
            ],
            text=True,
        )
        hill = {
            int(t): (float(v), float(kg))
            for date, t, v, kg in (line.split() for line in raw.splitlines())
            if date == dates[day]
        }
        for slot in range(18, 37):
            volume, mass = hill.get(slot, (0.0, 0.0))
            detail.append(
                {
                    "date": dates[day],
                    "ceiling_s": 60 // d,
                    "slot": slot,
                    "end_s": slot * 600,
                    "hill1143_m3": volume,
                    "hill1143_kg": mass,
                    "outlet_m3_s": endpoints[n][day, slot],
                    "outlet_kg": loads[n][day, slot - 1],
                }
            )
    write(out / "pulse.csv", detail)
    for a, b in pairwise(range(len(days))):
        before, after = days[a], days[b]
        labels = {"from_s": before[0]["ceiling_s"], "to_s": after[0]["ceiling_s"]}
        for j, (x, y) in enumerate(zip(before, after, strict=True)):
            if x["peak_s"] != y["peak_s"] or bool(x["peak_m3_s"]) != bool(
                y["peak_m3_s"]
            ):
                switches.append(
                    {
                        **labels,
                        "date": x["date"],
                        "old_s": x["peak_s"],
                        "new_s": y["peak_s"],
                        "old_m3_s": x["peak_m3_s"],
                        "new_m3_s": y["peak_m3_s"],
                        "old_at_new_m3_s": endpoints[a][j, y["peak_s"] // 600],
                        "new_at_old_m3_s": endpoints[b][j, x["peak_s"] // 600],
                    }
                )

        def metrics(key, x, y, labels=labels):
            delta = y - x
            i, t = np.unravel_index(np.argmax(np.abs(delta)), delta.shape)
            focus.add(i)
            changes.append(
                {
                    **labels,
                    "quantity": key,
                    "sum_abs": np.abs(delta).sum(),
                    "date": dates[i],
                    "end_s": 600 * (t + 1) if x.shape[1] == SLOTS else "",
                    "old": x[i, t],
                    "new": y[i, t],
                    "change": delta[i, t],
                }
            )

        metrics("slot_m3", flows[a], flows[b])
        metrics("slot_kg", loads[a], loads[b])
        for key in (
            "hill_kg",
            "junction_in_kg",
            "outlet_kg",
            "outlet_m3",
            "peak_m3_s",
            "water_stock_m3",
            "suspended_kg",
        ):
            metrics(
                key,
                *(np.array([[r[key]] for r in history]) for history in (before, after)),
            )
    write(out / "peaks.csv", peaks)
    if changes:
        write(out / "changes.csv", changes)
    if switches:
        write(out / "timing.csv", switches)
    write(
        out / "events.csv",
        [
            h[j]
            for j in sorted(focus | {i + 1 for i in focus if i + 1 < len(dates)})
            for h in days
        ],
    )
    print("peak time or wet/dry changes", len(switches))


if __name__ == "__main__":
    run(Path(sys.argv[1]), list(map(int, sys.argv[2:])) or [1, 2, 4])

"""Independent arithmetic and timing experiments. Uses Python 3.12 stdlib only."""

import csv
import datetime as dt
import hashlib
import math
import subprocess
import sys
from decimal import Decimal as D
from decimal import getcontext
from pathlib import Path

getcontext().prec = 60
HERE = Path(__file__).resolve().parent
START = dt.date(1980, 1, 1)
WINDOWS = {"Rule": ["1997-01-01"], "Map": ["1994-10-27", "1999-11-25"]}
HASHES = {
    "Rule": "e4cf2054cb97679832133fd41f95d1f8da345b4f17abf23f63d8be5e99127a0a",
    "Map": "3854941db6e1b5ca2e85215390cb746cb482e05b4d66e9f09bf5c456f1511269",
}


def table(dest, name, rows):
    with (dest / (name + ".csv")).open("w") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def bound(n, scale):
    nu = n * 2**-53
    return scale * nu / (1 - nu)


def dry(dest):
    # Equal initial depth and instantaneous discharge. At 6 mm both rates are 6 mm/day.
    rows = []
    for t in [0, 1, 2, 7, 14, 30, 90, 365]:
        linear = 6 * math.exp(-t)
        quadratic = 6 / (1 + t)
        rows.append(
            {
                "days": t,
                "linear_mm": linear,
                "quadratic_mm": quadratic,
                "linear_rate_mm_day": linear,
                "quadratic_rate_mm_day": quadratic**2 / 6,
            }
        )
    table(dest, "recession", rows)


class Reference:
    """Hourly close, no channel drainage. Exchange at the end of each hour."""

    def __init__(self, cap, area):
        self.cap = cap
        self.a = 1000 / area / 6 / 24
        self.s = self.p = self.b = 0.0
        self.v = -math.expm1(-1 / 240)

    def hour(self, q):
        v = self.v * self.s
        inflow = self.p + 0.8 * v
        gain = self.b - self.b / (1 + self.a * self.b)
        self.b += 0.2 * v - gain
        u = self.s - v + q
        self.p = max(0.0, u - self.cap)
        self.s = min(self.cap, u)
        return inflow, gain


def evaluate(work, case, finite, windows, extremes, midnight):
    data = (work / (case + ".csv")).read_bytes()
    assert hashlib.sha256(data).hexdigest() == HASHES[case]
    rows = list(csv.reader(data.decode().splitlines()))
    length, width, area = map(D, rows.pop(0))
    # A capacity above all cumulative supply makes storage nonbinding.
    total = math.fsum(float(x) for row in rows for x in row[1:])
    depth = "0.6" if finite else str(math.ceil(total / float(length * width)) + 1)
    cap = length * width * D(depth)
    scenario = "finite" if finite else "no_spill"
    result = subprocess.check_output([work / "study", depth], input=data)
    with (work / f"{case}-{scenario}.out").open("wb") as f:
        f.write(result)
    hourly, held = [Reference(float(cap), float(area)) for _ in range(2)]
    carry = (-D("0.1")).exp()
    s = p = b = D(0)
    old_s = old_p = old_b = 0.0
    worst = err = 0.0
    days = []
    waiting = []
    max_hour_error = 0.0
    hours = []
    for n, (raw, line) in enumerate(
        zip(rows, csv.reader(result.decode().splitlines()), strict=True)
    ):
        date = START + dt.timedelta(days=n)
        assert raw[0] == line[0] == str(date)
        q = list(map(float, raw[1:]))
        r, local, spring, deep, storage, queue, gain, aquifer = map(float, line[1:])
        assert len(q) == 24 and min(q) >= 0
        assert min(r, local, spring, deep, storage, queue, gain, aquifer) >= 0
        assert storage <= float(cap) + math.ulp(float(cap))
        if not finite:
            assert queue == 0
        # Direct 60-digit analytical solution, including unrounded daily input.
        hill = sum(map(D, q))
        seep = s * (1 - carry) / 5
        base = b / (1 + 1000 * b / (6 * area))
        expected = [
            hill,
            p + 4 * seep,
            4 * seep,
            seep,
            min(cap, s * carry + hill),
            max(D(0), s * carry + hill - cap),
            b - base,
            base + seep,
        ]
        scale = float(s + p + b + hill)
        err_today = max(
            abs(float(x) - y)
            for x, y in zip(
                expected, (r, local, spring, deep, storage, queue, gain, aquifer)
            )
        )
        err = max(err, err_today)
        # Per day: 24 additions plus <= 24 operations in the storage path.
        assert err_today <= bound(48 * (n + 1), scale), (date, err_today, scale)
        s, p, b = expected[4], expected[5], expected[7]
        residual = max(
            abs(math.fsum([old_s, old_p, r, -local, -deep, -storage, -queue])),
            abs(math.fsum([old_b, deep, -gain, -aquifer])),
        )
        assert residual <= bound(24, old_s + old_p + old_b + r)
        worst = max(worst, residual)
        opening_queue = old_p
        old_s, old_p, old_b = storage, queue, aquifer
        waiting.append(math.fsum((23 - i) * val for i, val in enumerate(q)))
        old_hourly_b = hourly.b
        opening = hourly.s + hourly.b + hourly.p
        hq, hg = zip(*(hourly.hour(x) for x in q))
        # Same hourly algorithm with all recharge delivered at midnight.
        late, _ = zip(*(held.hour(x) for x in [0.0] * 23 + [r]))
        hour_error = abs(
            math.fsum(
                [opening, *q, -sum(hq), -sum(hg), -hourly.s, -hourly.b, -hourly.p]
            )
        )
        assert hour_error <= bound(24 * 24, opening + r)
        max_hour_error = max(hour_error, max_hour_error)
        hours.append((q, hq, late))
        days.append(
            {
                "case": case,
                "scenario": scenario,
                "date": str(date),
                "hill_m3": r,
                "last_hour_recharge_m3": q[-1],
                "spring_m3": spring,
                "spill_m3": opening_queue,
                "closing_pending_m3": queue,
                "hourly_closing_pending_m3": hourly.p,
                "deep_m3": deep,
                "hourly_deep_m3": hourly.b + sum(hg) - old_hourly_b,
                "daily_local_m3": local,
                "hourly_local_m3": sum(hq),
                "midnight_local_m3": sum(late),
                "daily_gain_m3": gain,
                "hourly_gain_m3": sum(hg),
                "daily_local_m3_h": local / 24,
                "hourly_first_m3": hq[0],
                "hourly_peak_m3_h": max(hq),
                "hourly_peak_start": hq.index(max(hq)),
                "midnight_peak_m3_h": max(late),
            }
        )
    for store in [hourly, held]:
        assert 0 <= store.s <= float(cap) and min(store.b, store.p) >= 0
    peak = max(days, key=lambda d: abs(d["daily_local_m3"] - d["hourly_local_m3"]))
    extremes.append(peak)
    if finite:
        for center in [peak["date"], *WINDOWS[case]]:
            start = (dt.date.fromisoformat(center) - START).days
            for lag in range(-1, 3):
                day = days[start + lag]
                q, hq, late = hours[start + lag]
                for h in range(24):
                    midnight.append(
                        {
                            "case": case,
                            "center": center,
                            "date": day["date"],
                            "hour": h,
                            "recharge_m3": q[h],
                            "daily_local_m3": day["daily_local_m3_h"],
                            "hourly_local_m3": hq[h],
                            "midnight_local_m3": late[h],
                        }
                    )

    for day in days:
        for event in [peak["date"], *WINDOWS[case]]:
            lag = (
                dt.date.fromisoformat(day["date"]) - dt.date.fromisoformat(event)
            ).days
            if -2 <= lag <= 7:
                windows.append(dict(event=event, lag=lag, **day))

    def sum_field(key):
        return math.fsum(day[key] for day in days)

    def mae(a, b):
        return math.fsum(abs(d[a] - d[b]) for d in days) / len(days)

    eco = math.fsum(
        [
            total,
            -sum_field("daily_local_m3"),
            -sum_field("daily_gain_m3"),
            -old_s,
            -old_p,
            -old_b,
        ]
    )
    assert abs(eco) <= bound(48 * len(days), total)
    return {
        "case": case,
        "scenario": scenario,
        "mean_recharge_wait_h": math.fsum(waiting) / total,
        "max_hourly_method_day_residual_m3": max_hour_error,
        "days": len(days),
        "hill_m3": total,
        "capacity_m3": float(cap),
        "spring_m3": sum_field("spring_m3"),
        "spill_m3": sum_field("spill_m3"),
        "regional_m3": sum_field("daily_gain_m3"),
        "ending_shallow_m3": old_s,
        "ending_pending_m3": old_p,
        "ending_aquifer_m3": old_b,
        "period_residual_m3": eco,
        "max_daily_residual_m3": worst,
        "max_oracle_error_m3": err,
        "daily_mae_m3": mae("daily_local_m3", "hourly_local_m3"),
        "held_mae_m3": mae("midnight_local_m3", "hourly_local_m3"),
        "release_mae_m3": mae("daily_local_m3", "midnight_local_m3"),
        "gain_mae_m3": mae("daily_gain_m3", "hourly_gain_m3"),
        "daily_deep_m3": sum_field("deep_m3"),
        "hourly_deep_m3": sum_field("hourly_deep_m3"),
        "signed_local_m3": sum_field("daily_local_m3") - sum_field("hourly_local_m3"),
        "max_daily_gap_m3": abs(peak["daily_local_m3"] - peak["hourly_local_m3"]),
        "max_midnight_gap_m3": max(
            abs(d["daily_local_m3_h"] - d["hourly_first_m3"]) for d in days
        ),
        "daily_peak_m3_h": max(d["daily_local_m3_h"] for d in days),
        "hourly_peak_m3_h": max(d["hourly_peak_m3_h"] for d in days),
    }


def main(work, dest):
    dest.mkdir(exist_ok=True)
    dry(dest)
    windows, extremes, midnight = [], [], []
    results = [
        evaluate(work, case, finite, windows, extremes, midnight)
        for case in WINDOWS
        for finite in [True, False]
    ]
    table(dest, "timing", results)
    table(dest, "events", windows)
    table(dest, "extremes", extremes)
    table(dest, "midnight", midnight)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

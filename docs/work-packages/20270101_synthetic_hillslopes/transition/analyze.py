"""Compare whole histories and the two controlled interventions."""

import calendar
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

archive, root = [Path(s).resolve() for s in sys.argv[1:3]]
sys.path.insert(0, str(archive))
from water import records

days = pd.date_range("1980-01-01", "2025-12-31")
targets = {350: ("2010-10-24", 4), 581: ("1996-06-06", 16)}
policies = sys.argv[3:] or ["extra", "rain", "entry", "room", "flow", "carry", "space"]
controls = ["steps", "force", "freeze"]
out = root / "results"
out.mkdir(exist_ok=True)


def lines(src, tag, names):
    return pd.read_csv(
        io.StringIO("".join(line[2:] for line in src if line.startswith(tag + ","))),
        names=names.split(),
    )


def check(a, b):
    np.testing.assert_allclose(a, b, rtol=1e-9, atol=1e-8)


def read(p, h):
    assert (p / "digest").is_file(), p
    t = pd.read_parquet(p / f"output/interchange/H{h}.recharge.parquet")
    assert pd.DatetimeIndex(t.date).equals(days)
    c = np.stack(t.class_kg)
    check(c.sum(1), t.sediment_kg)
    hourly = np.zeros((len(t), 24))
    total = np.zeros_like(c)
    i = 0
    for (y, j, kind), v, (basal,), _ in records(
        (p / f"output/H{h}.hbp").read_bytes(), h, False
    ):
        if j == 366 and not calendar.isleap(y):
            assert kind == 0 and basal == 0
            continue
        assert (y, j) == (days[i].year, days[i].day_of_year)
        if kind == 2:
            a = np.frombuffer(v, dtype="<f8", offset=580).reshape(144, 6)
            assert np.isfinite(a).all() and a.min() >= 0
            hourly[i] = a[:, 0].reshape(24, 6).sum(1)
            total[i] = a[:, 1:].sum(0)
        else:
            assert not c[i].any()
        i += 1
    check(total, c)
    assert i == len(days)
    check(hourly.sum(1), t.surface_m3)
    src = (p / "log").read_text().splitlines(keepends=True)
    m = lines(src, "M", "day det_kg dep_kg sediment_kg")
    a = lines(src, "A", "day mask")
    for df in [m, a]:
        assert (df.day == np.arange(len(days))).all()
    check(m.sediment_kg, t.sediment_kg)
    check(m.det_kg - m.dep_kg, t.sediment_kg)
    assert (m >= 0).all().all()
    m["mask"] = a["mask"]
    m.index = days
    m["sediment_kg"] = t.sediment_kg.values
    m["surface_m3"] = t.surface_m3.values
    return m, hourly, src


def previous(x):
    return np.r_[False, x.ravel()[:-1]].reshape(x.shape)


def windows(flags):
    switched = ~flags & previous(flags)
    return switched | previous(switched)


def annual(w):
    return [w[days.year == y].argmax() for y in days.year.unique()]


def score(h):
    rows, events, traces = [], [], []
    frames, water, flags = {}, {}, {}
    for name, folder in [
        ("hour", "r1/hour"),
        ("ten", "r1/ten"),
        ("fine", "ref/fine"),
        ("old", "trials/hold10"),
    ]:
        p = archive / "cache" / folder / "rect" / str(h)
        f = frames[name] = pd.read_parquet(p / "data.parquet")
        assert f.index.equals(days)
        water[name] = np.load(p / "bins.npz")["hourly"][:, :, 0] * 3600
        check(water[name].sum(1), f.surface_m3)
        flags[name] = np.full_like(water[name], name != "hour", dtype=bool)
    if h in targets:
        date, hour = targets[h]
        day = days.get_loc(date)
    for name in ["adaptive", *policies] + (controls if h in targets else []):
        f, w, src = read(root / name / str(h), h)
        frames[name] = f
        water[name] = w
        flags[name] = f["mask"].to_numpy()[:, None] & (1 << np.arange(24)) != 0
        if name == "adaptive":
            check(w, water["old"])
            for k in ["det_kg", "dep_kg", "mask"]:
                check(f[k], frames["old"][k])
        if h in targets:
            s = lines(
                src,
                "S",
                "section hour step refined available_m3 remaining_m3 liquid_m3 direct_in_m3 timed_in_m3 entry_m3 direct_out_m3 stored_m3 rock_hour_m3",
            )
            r = lines(
                src, "H", "section hour return_m3 lateral_in_m3 lateral_out_m3 area_m2"
            )
            s = s.sort_values(["section", "hour", "step"]).reset_index(drop=True)
            if name == "adaptive":
                prior = s
            if name in controls:
                assert np.array_equal(w[:day], water["adaptive"][:day])
                np.testing.assert_allclose(
                    w[day, :hour], water["adaptive"][day, :hour], atol=1e-7, rtol=1e-6
                )
                pd.testing.assert_frame_equal(
                    s[s.hour < hour], prior[prior.hour < hour], check_exact=True
                )
                pd.testing.assert_frame_equal(
                    s[(s.hour == hour) & (s.step == 0)].drop(columns="refined"),
                    prior[(prior.hour == hour) & (prior.step == 0)].drop(
                        columns="refined"
                    ),
                    check_exact=True,
                )
            last = s.section.max()
            bottom = (
                s[s.section == last]
                .groupby("hour")
                .agg(
                    {"direct_out_m3": "sum", "rock_hour_m3": "first", "entry_m3": "sum"}
                )
            )
            ret = r[r.section == last].set_index("hour").return_m3
            np.testing.assert_allclose(
                bottom.direct_out_m3 + bottom.rock_hour_m3 + ret,
                w[day],
                atol=1e-7,
                rtol=1e-6,
            )
            if name in ["adaptive", *controls]:
                sel = s[s.hour == hour].copy()
                sel["opening_m3"] = s.groupby("section").stored_m3.shift()[sel.index]
                check(
                    sel.opening_m3 + sel.direct_in_m3 + sel.timed_in_m3 + sel.liquid_m3,
                    sel.stored_m3 + sel.entry_m3 + sel.direct_out_m3,
                )
                sel["section"] += 1
                traces.append(sel.assign(hill=h, date=date, schedule=name))
        if name in controls:
            continue
    if h in targets:
        for k, w in water.items():
            if k == "old":
                continue
            for j in range(hour - 1, hour + 5):
                events.append(
                    {
                        "hill": h,
                        "date": date,
                        "hour": j,
                        "schedule": k,
                        "refined": int(flags[k][day, j]),
                        "volume_m3": w[day, j],
                        "day_m3": w[day].sum(),
                    }
                )
    ref = frames["fine"]
    fine = water["fine"]
    for name in ["hour", "adaptive", *policies, "ten"]:
        f = frames[name]
        w = water[name]
        diff = abs(w - water["ten"])
        orig = windows(flags["adaptive"])
        own = windows(flags[name])
        d, j = np.unravel_index(diff.argmax(), diff.shape)
        worst = abs(w.sum(1) - fine.sum(1)).argmax()
        rows.append(
            {
                "hill": h,
                "schedule": name,
                "hours": w.size,
                "refined": flags[name].sum(),
                "own_window_h": own.sum(),
                "own_window_m3": diff[own].sum(),
                "original_window_m3": diff[orig].sum(),
                "gap_ten_m3": diff.sum(),
                "max_ten_m3": diff.max(),
                "date": days[d].date(),
                "hour": j,
                "volume_m3": w[d, j],
                "ten_m3": water["ten"][d, j],
                "midnight_m3": diff[:, :2].sum(),
                "worst_day": days[worst].date(),
                "day_m3": w[worst].sum(),
                "fine_day_m3": fine[worst].sum(),
                "ref_m3": fine.sum(),
                "surface_m3": w.sum(),
                "hourly_m3": abs(w - fine).sum(),
                "daily_m3": abs(w.sum(1) - fine.sum(1)).sum(),
                "peak_m3": abs(w.max(1) - fine.max(1)).sum(),
                "ref_peak_m3": fine.max(1).sum(),
                "shifts": np.count_nonzero(np.array(annual(w)) != annual(fine)),
                "ref_kg": ref.dep_kg.sum(),
                "matched_kg": np.minimum(f.dep_kg, ref.dep_kg).sum(),
                "excess_kg": (f.dep_kg - ref.dep_kg).clip(lower=0).sum(),
                "ref_delivery_kg": ref.sediment_kg.sum(),
                "delivery_kg": f.sediment_kg.sum(),
                "abs_kg": abs(f.sediment_kg - ref.sediment_kg).sum(),
            }
        )
    return rows, events, traces


with ProcessPoolExecutor(5) as pool:
    batches = list(pool.map(score, [350, 547, 548, 549, 581]))
scores = pd.DataFrame([r for a, _, _ in batches for r in a])
scores.to_csv(out / "scores.csv", index=False)
pd.DataFrame([r for _, b, _ in batches for r in b]).to_csv(
    out / "events.csv", index=False
)
pd.concat([r for _, _, c in batches for r in c]).to_csv(
    out / "intervals.csv", index=False
)
a = scores.groupby("schedule", sort=False).sum(numeric_only=True)
summary = pd.DataFrame(
    {
        k: 100 * a[x] / a[y]
        for k, x, y in [
            ("refined", "refined", "hours"),
            ("hourly", "hourly_m3", "ref_m3"),
            ("daily", "daily_m3", "ref_m3"),
            ("peak", "peak_m3", "ref_peak_m3"),
            ("capture", "matched_kg", "ref_kg"),
            ("excess", "excess_kg", "ref_kg"),
            ("delivery", "abs_kg", "ref_delivery_kg"),
        ]
    }
)
summary["shifts"] = a.shifts
summary["gap_ten_m3"] = a.gap_ten_m3
summary.to_csv(out / "summary.csv")
print(summary.round(3).to_string())
print(
    scores.assign(gap=100 * scores.hourly_m3 / scores.ref_m3)
    .pivot(index="hill", columns="schedule", values="gap")
    .round(2)
)

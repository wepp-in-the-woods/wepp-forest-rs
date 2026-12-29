"""Validate the paired sediment paths, reduce full histories, then select windows."""

import gzip
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# isort: split
from isolate import HILLS
from study import HERE, R2, ids, sha

# isort: split
from reduce import autumn, cal, dates, raw, weeks

stages = {"L": 5, "E": 14}
names = ["det", "dep", "splash", "export", "clay", "silt", "small", "large", "sand"]
controls = pd.read_csv(R2 / "results/checks.csv").set_index(["hill", "arm"])
evaluate = np.where(cal.year >= 1982)[0]
periods = [("annual", evaluate, 22), ("autumn", weeks.ravel(), 1)]
periods.extend([(ev, week, 1) for ev, week in zip(autumn.date, weeks)])
periods.extend([(str(y), np.flatnonzero(cal.year == y), 1) for y in range(1982, 2004)])
periods.extend([("day:" + cal[k].date().isoformat(), [k], 1) for k in dates.ravel()])
components = [
    "surface",
    "lateral",
    "recharge",
    "incident",
    "rock_energy",
    "ground_energy",
    "exposed_index",
]


def save(df, path):
    if path.suffix == ".gz":
        with gzip.GzipFile(filename=path, mode="wb", compresslevel=6, mtime=0) as sink:
            df.to_csv(sink, index=False, float_format="%.12g")
    else:
        df.to_csv(path, index=False, float_format="%.12g")


def burden(x, tag, rec):
    a = x.sum(axis=1)
    y = a[:, 0] - a[:, 1] - x[:, -1, 3]
    stock = np.cumsum(y)
    scale = (a[:, 0] + a[:, 1] + x[:, -1, 3]).sum()
    tol = len(cal) * np.finfo(float).eps * scale
    assert stock.min() >= -tol, (rec, tag, stock.min(), tol)
    err = x[:, :, 4:].sum(2) - x[:, :, 3]
    assert (abs(err) <= 16 * np.finfo(float).eps * x[:, :, 3]).all()
    rec.update(
        {
            tag + "_min_kg": stock.min(),
            tag + "_peak_kg": stock.max(),
            tag + "_end_kg": stock[-1],
            tag + "_classes_kg": abs(err).max(),
        }
    )
    return y


def read_study(work, original, row, ref, extra=False):
    path = work / row.arm / str(row.hill)
    assert (path / "ok").read_text() == sha(work / "solver")
    old = original / ref / str(row.hill)
    c = controls.loc[row.hill, row.arm]
    assert sha(path / "fractions") == row.fraction_sha
    assert sha(path / "water") == c.water_sha
    assert sha(old / "terminal") == c.terminal_sha
    n = row.ofes
    w, t = raw(path, n)
    site = np.fromfile(path / "armor", "<f8").reshape(len(cal), n, 23)
    assert np.isfinite(site).all() and site.min() >= 0
    assert site[:, :, :4][:, :, 1:].max() <= 1
    np.testing.assert_array_equal(w["canopy"], site[:, :, 1])
    a = w["area"][0]
    f = w["f"][0]
    assert np.all(f > 0)
    z = np.fromfile(old / "terminal", "<f8").reshape(len(cal), 7)
    for i, k in enumerate(components[:3]):
        np.testing.assert_array_equal(t[k], z[:, i])
    assert np.array_equal(z[:, 0], t["surface"])
    rec = {
        "hill": row.hill,
        "arm": row.arm,
        "source": ref,
        "water_sha": c.water_sha,
        "hbp_sha": sha(path / "pass.hbp"),
        "terminal_sha": sha(path / "terminal"),
        "armor_sha": sha(path / "armor"),
    }
    for line in (path / "log").read_text().splitlines():
        if line.startswith("balance="):
            k, d, _drift, peak, bound = line.split()[:5]
            assert d == "days=8766"
            val = abs(float(peak.split("=")[1]))
            assert val <= float(bound.split("=")[1])
            rec[k.split("=")[1] + "_m3"] = val
        if line.startswith("cost,"):
            wall, user, system, rss = map(float, line.split(",")[1:])
            timing = {
                "hill": row.hill,
                "arm": row.arm,
                "wall": wall,
                "cpu": user + system,
                "rss_kib": rss,
            }
    assert all(k + "_m3" in rec for k in ["surface", "soil", "link", "lateral", "hill"])
    q = {label: site[:, :, j : j + 9] for label, j in stages.items()}
    if row.role == "control":
        assert np.all(f == 1)
        np.testing.assert_array_equal(q["L"], q["E"])
        assert rec["hbp_sha"] == c.hbp and rec["terminal_sha"] == c.terminal_sha
    loads = {}
    for k, x in q.items():
        for j, name in enumerate(names):
            v = x[:, :, j]
            loads[k + "_" + name] = v.sum(1) if j < 3 else v[:, -1]
        loads[k + "_pending"] = burden(x, k, rec)
    for j, s in [(3, "det"), (4, "dep"), (5, "export")]:
        loads["I_" + s] = z[:, j]
        np.testing.assert_allclose(
            loads["L_" + s],
            t[["detachment", "deposition", "sediment"][j - 3]],
            atol=1e-10,
            rtol=1e-12,
        )
    if extra:
        return rec, timing, site, loads
    # IDAT on the whole footprint, before splitting the rock fraction.
    incident = site[:, :, 0]
    rec.update(
        records=incident.size,
        rain_energy_days=np.count_nonzero(incident > 0),
        excess_days=np.count_nonzero(w["excess"] > 0),
        coincident_days=np.count_nonzero((incident > 0) & (w["excess"] > 0)),
        L_interrill_kg=loads["L_splash"].sum(),
        E_interrill_kg=loads["E_splash"].sum(),
    )
    ground = incident * (1 - site[:, :, 2])
    fields = {
        "incident": incident,
        "generated": w["rock"] + w["cut"] + w["pore"] + w["excess"],
        "rock_energy": incident * (1 - f),
        "ground_energy": ground,
        "exposed_index": ground * (1 - f),
    }
    daily = {k: t[k] for k in components[:3]}
    daily.update({k: v @ a for k, v in fields.items()})
    daily.update(loads)
    frame = pd.DataFrame(daily)
    loc = {
        **{k: v * a for k, v in fields.items()},
        "net": w["net"] * a,
        "rock": w["rock"] * a,
        "cut": w["cut"] * a,
        "surface": w["out"] * a,
        "incoming": w["runon"] * a,
    }
    for k, x in q.items():
        for j, name in enumerate(names[:4]):
            loc[k + "_" + name] = x[:, :, j]
    cols = list(loc)
    stack = np.stack(list(loc.values()), axis=-1)
    summaries = []
    sections = []
    key = {"hill": row.hill, "arm": row.arm, "role": row.role}
    for period, mask, d in periods:
        x = frame.values[mask].sum(axis=0) / d
        summaries.append(
            dict(
                **key,
                area=a.sum(),
                rock_m2=a @ (1 - f),
                period=period,
                **dict(zip(frame.columns, x)),
            )
        )
        if period != "annual" and period != "autumn" and period not in set(autumn.date):
            continue
        part = stack[mask].sum(0) / d
        for j in range(n):
            sections.append(
                dict(
                    **key,
                    period=period,
                    ofe=j + 1,
                    area=a[j],
                    rock_fraction=1 - f[j],
                    **dict(zip(cols, part[j])),
                )
            )
    rec.update(
        canopy_min=site[:, :, 1].min(),
        canopy_max=site[:, :, 1].max(),
        ground_min=site[:, :, 2].min(),
        ground_max=site[:, :, 2].max(),
        rill_min=site[:, :, 3].min(),
        rill_max=site[:, :, 3].max(),
    )
    for k in ["E", "L"]:
        delta = loads[k + "_export"] - loads["I_export"]
        j = abs(delta).argmax()
        rec.update(
            {
                k + "_date": str(cal[j].date()),
                k + "_max_daily_kg": delta[j],
                k + "_full_kg": loads[k + "_export"].sum(),
                k + "_then_kg": loads[k + "_export"][j],
                k + "_then_I_kg": loads["I_export"][j],
            }
        )
    rec["I_full_kg"] = loads["I_export"].sum()
    return rec, timing, pd.DataFrame(summaries), pd.DataFrame(sections), frame


def isolate(root, original, row, ref):
    rec, _timing, v, loads = read_study(root / "rill", original, row, ref, True)
    main = np.fromfile(
        root / "test" / row.arm / str(row.hill) / "armor", "<f8"
    ).reshape(v.shape)
    np.testing.assert_array_equal(main[:, :, :5], v[:, :, :5])
    np.testing.assert_array_equal(main[:, :, 14:], v[:, :, 5:14])
    # The three diagnostic decks have no modeled interrill delivery.
    np.testing.assert_array_equal(v[:, :, 7], 0.0)
    np.testing.assert_array_equal(v[:, :, 5:14], v[:, :, 14:])
    a = main[:, -1, 8]
    return [
        {
            "hill": row.hill,
            "period": p,
            "loose": a[idx].sum() / d,
            "rill_only": loads["E_export"][idx].sum() / d,
            "protected": loads["L_export"][idx].sum() / d,
            "sha": rec["armor_sha"],
        }
        for p, idx, d in periods
    ]


def collect(root, original, out):
    out.mkdir(exist_ok=True, parents=True)
    outputs = []
    costs = []
    sums = []
    profiles = []
    byday = {}
    checks = []
    for _, r, ref in sorted(ids(), key=lambda x: (x[1].hill, x[1].arm)):
        rec, timing, totals, units, frame = read_study(root / "test", original, r, ref)
        if r.arm == "D0" and r.hill in HILLS:
            checks.extend(isolate(root, original, r, ref))
        outputs.append(rec)
        costs.append(timing)
        sums.append(totals)
        profiles.append(units)
        if r.role in ("majority", "plurality"):
            if r.arm not in byday:
                byday[r.arm] = frame.copy()
            else:
                byday[r.arm] += frame
    assert len(outputs) == 170 and len(checks) == len(HILLS) * len(periods)
    save(pd.DataFrame(outputs), out / "verification.csv")
    save(pd.DataFrame(costs), out / "cost.csv")
    save(pd.DataFrame(checks), out / "isolation.csv")
    daily = pd.concat(
        [df.assign(arm=k, date=cal.date).iloc[evaluate] for k, df in byday.items()]
    )
    save(daily, out / "daily.csv.gz")
    segments = pd.concat(profiles)
    save(segments, out / "ofes.csv.gz")
    m = pd.concat(sums, ignore_index=True)
    # Check extensive quantities after converting each OFE density to its own area.
    keys = ["hill", "arm", "period"]
    terms = [
        "incident",
        "generated",
        "rock_energy",
        "ground_energy",
        "exposed_index",
        "L_det",
        "E_det",
        "L_dep",
        "E_dep",
    ]
    by_hill = segments.groupby(keys)[terms].sum()
    np.testing.assert_allclose(
        by_hill, m.set_index(keys).loc[by_hill.index, terms], rtol=1e-11
    )
    save(m, out / "hills.csv.gz")
    grouped = []
    contact = pd.read_csv(HERE.parent / "r1/results/contacts.csv")
    terminal = contact[contact.terminal].hill
    base = m.role.isin(["majority", "plurality"])
    for name, part in [
        ("candidate", m[base]),
        ("terminal", m[base & m.hill.isin(terminal)]),
        ("interior", m[base & ~m.hill.isin(terminal)]),
        *m.groupby("role"),
    ]:
        for (arm, p), g in part.groupby(["arm", "period"]):
            q = g.drop(columns=["hill", "role", "arm", "period"]).sum().to_dict()
            change = g.E_export - g.L_export
            grouped.append(
                dict(
                    group=name,
                    arm=arm,
                    period=p,
                    hills=len(g),
                    higher=sum(change > 0),
                    lower=sum(change < 0),
                    mean_change_kg_ha=np.mean(change / g.area) * 1e4,
                    **q,
                )
            )
    groups = pd.DataFrame(grouped)
    ref = pd.read_csv(R2 / "results/groups.csv")
    for k, v in [
        ("quick", lambda r: (r.surface + r.lateral) * 1000 / r.area),
        ("sediment", lambda r: r.I_export),
        ("generated", lambda r: r.generated_r3 * 1000 / r.area),
    ]:
        joint = groups.merge(
            ref[["group", "arm", "period", k]],
            on=["group", "arm", "period"],
            suffixes=("_r3", ""),
        )
        assert len(joint) == 200
        np.testing.assert_allclose(v(joint), joint[k], rtol=1e-5, atol=1e-9)
    save(groups, out / "groups.csv")


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))

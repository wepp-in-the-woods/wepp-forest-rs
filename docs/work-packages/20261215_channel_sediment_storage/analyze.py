"""Compare complete histories on the same water, gauge dates and hill inputs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
armoring = here.parent / "20261215_channel_armoring"
sys.path.insert(0, str(armoring))
from data import daily, unmatched

study, runs, output = map(Path, sys.argv[1:4])
output.mkdir(exist_ok=True)
scores, events, budgets, classes, annual, changes = [], [], [], [], [], []
names = [
    "mobile",
    "mobile0",
    "capacity",
    "half_step",
    "classes",
    "fresh_first",
    "reset",
    "hourly",
    "hourly0",
]
if len(sys.argv) > 4:
    names = sys.argv[4:]


def bed_check(folder, b, site, case):
    z = pd.read_csv(folder / "bed_storage.csv", float_precision="round_trip")
    assert np.isfinite(z.values).all() and (z.values >= 0).all()
    # Check individual reaches as well as the network, by origin and class.
    count = 306 if site == "black" else 378
    assert not z.duplicated(["year", "day", "element", "class"]).any()
    assert len(z) == len(b) * 5 * 2
    tol = (144 + count) * 16 * np.finfo(float).eps
    residual = 0.0
    for origin in ("hill", "channel"):

        def key(v, origin=origin):
            return f"{v}_{origin}_kg"

        opening, incoming, release, deposit, out, old, close = (
            z[key(v)]
            for v in (
                "opening",
                "in",
                "released",
                "deposited",
                "out",
                "out_stored",
                "closing",
            )
        )
        assert (out >= old).all()
        previous = z.groupby(["element", "class"])[key("closing")].shift(fill_value=0)
        if case == "reset":
            reset = z.year.eq(1986) & z.day.eq(1)
            assert (opening[reset] == 0).all()
            previous.loc[reset] = 0.0
        np.testing.assert_array_equal(opening, previous)
        supply = incoming + (z.fresh_kg if origin == "channel" else 0.0)
        for a, c in (
            (opening + deposit, close + release),
            (supply + release, out + deposit),
            (opening + supply, close + out),
        ):
            residual = max(residual, (a - c).abs().max())
            np.testing.assert_allclose(a, c, rtol=tol, atol=0.0)
    network = z[z.element == 0]
    for k, group in network.groupby("class"):
        np.testing.assert_array_equal(group.year, b.index.year)
        np.testing.assert_array_equal(group.day, b.index.dayofyear)
        classes.append(
            dict(
                site=site,
                case=case,
                particle=k,
                **{
                    col.removesuffix("_kg") + "_t": (
                        group[col].iloc[-1]
                        if col.startswith("closing")
                        else group[col].sum()
                    )
                    / 1000
                    for col in group
                    if col.endswith("_kg") and not col.startswith(("in_", "opening"))
                },
            )
        )
    m = network.groupby(["year", "day"]).sum()
    m.index = b.index
    for col, values in {
        "hill": m.local_hill_kg,
        "sim": m.out_hill_kg + m.out_channel_kg,
        "det": m.fresh_kg,
        "dep": m.deposited_channel_kg + m.deposited_hill_kg,
        "release": m.released_channel_kg + m.released_hill_kg,
    }.items():
        np.testing.assert_allclose(b[col], values, rtol=tol, atol=0.0)
    b["from_hill"] = m.out_hill_kg
    b["from_channel"] = m.out_channel_kg
    b["via_storage"] = m.out_stored_hill_kg + m.out_stored_channel_kg
    b["stored_hill"] = m.closing_hill_kg
    b["stored_channel"] = m.closing_channel_kg
    b["opening"] = m.opening_hill_kg + m.opening_channel_kg
    b["closing"] = m.closing_hill_kg + m.closing_channel_kg
    b["residual"] = b.hill + b.det - b.sim - (b.closing - b.opening)
    np.testing.assert_allclose(
        b.opening + b.hill + b.det, b.closing + b.sim, rtol=tol, atol=0.0
    )
    if case == "mobile0":
        assert (b[["det", "release", "from_channel", "via_storage"]] == 0).all().all()
    return residual


def measure(site, case, d, max_error=None):
    test = d[d.period == "test"]
    observed = test[test.event > 0]
    fixed = unmatched(baseline)
    windows = unmatched(d)
    sim = observed.groupby("event")[["sim", "obs_sed"]].sum()
    ratio = sim.sim / sim.obs_sed

    def aggregate(row):
        result = {
            v + "_t": row[v].sum() / 1000
            for v in [
                "hill",
                "det",
                "dep",
                "release",
                "sim",
                "from_hill",
                "from_channel",
                "via_storage",
                "dry",
            ]
            if v in row
        }
        for v in ["opening", "closing", "stored_hill", "stored_channel"]:
            if v in row:
                result[v + "_t"] = row[v].iloc[0 if v == "opening" else -1] / 1000
        if case == "reset":
            before = pd.Timestamp("1985-12-31")
            after = pd.Timestamp("1986-01-01")
            result["discarded_t"] = (
                d.loc[before, "closing"] / 1000
                if before in row.index and after in row.index
                else 0.0
            )
        return result

    for group, frame in [("history", d), ("test", test)]:
        budgets.append(
            dict(
                site=site,
                case=case,
                period=group,
                days=len(frame),
                **aggregate(frame),
                max_daily_residual_kg=frame.residual.abs().max(),
                max_class_origin_error_kg=max_error,
            )
        )
    for year, frame in d.groupby(d.index.year):
        annual.append(
            dict(
                site=site,
                case=case,
                year=year,
                water_m3=frame.volume.sum(),
                **aggregate(frame),
            )
        )
    scores.append(
        {
            "site": site,
            "case": case,
            "hits": ratio.between(0.5, 1.5).sum(),
            "low": (ratio < 0.5).sum(),
            "high": (ratio > 1.5).sum(),
            "observed_t": sim.obs_sed.sum() / 1000,
            "event_t": sim.sim.sum() / 1000,
            "mae_t": (sim.obs_sed - sim.sim).abs().mean() / 1000,
            "outside_t": test.loc[test.event == 0, "sim"].sum() / 1000,
            "outside_gauge_t": test.loc[test.event == 0, "obs_sed"].sum() / 1000,
            "fixed_unmatched_t": sum(test.loc[w, "sim"].sum() for w in fixed) / 1000,
            "unmatched": len(windows),
            "unmatched_t": sum(d.loc[w, "sim"].sum() for w in windows) / 1000,
        }
    )
    for label, seq in (
        ("gauge", [f.index for _, f in observed.groupby("event")]),
        ("daily_unmatched", fixed),
        ("new_unmatched", windows),
    ):
        for idx in seq:
            frame = d.loc[idx]
            events.append(
                dict(
                    site=site,
                    case=case,
                    group=label,
                    start=idx[0].date(),
                    end=idx[-1].date(),
                    gauge_t=frame.obs_sed.sum() / 1000,
                    **aggregate(frame),
                )
            )
    delta = (d.sim - baseline.sim).abs()
    i = delta.idxmax()
    changes.append(
        {
            "site": site,
            "case": case,
            "date": i.date(),
            "daily_kg": baseline.sim.loc[i],
            "case_kg": d.sim.loc[i],
            "abs_difference_kg": delta.loc[i],
        }
    )


for site in ("black", "bull"):
    comparisons = {}
    baseline = daily(study, site, "a0_k1")
    reference = study / site / "routed"
    r = pd.read_csv(reference / "water_events.csv", float_precision="round_trip")
    np.testing.assert_array_equal(r.outlet_sediment_kg, baseline.sim)
    measure(site, "daily", baseline)
    if site == "black":
        measure(site, "daily0", daily(study, site, "no_detach"))
    for case in names:
        if site == "bull" and case not in ("hourly", "mobile"):
            continue
        folder = runs / (("bull_" if site == "bull" else "") + case)
        for file in ("chan.out", "chanwb.out"):
            assert (folder / file).read_bytes() == (reference / file).read_bytes(), (
                site,
                case,
                file,
            )
        e = pd.read_csv(folder / "water_events.csv", float_precision="round_trip")
        keys = ["year", "day", "element", "volume_m3", "peak_m3_s"]
        assert e[keys].equals(r[keys])
        b = pd.read_csv(folder / "sediment_budget.csv", float_precision="round_trip")
        assert b[["year", "day"]].equals(r[["year", "day"]])
        np.testing.assert_array_equal(e.outlet_sediment_kg, b.outlet_kg)
        np.testing.assert_array_equal(b.hills_kg, baseline.hill)
        d = baseline[["period", "event", "obs_sed", "volume", "peak"]].copy()
        d["sim"] = b.outlet_kg.values
        d["hill"] = b.hills_kg.values
        d["det"] = b.detached_kg.values
        d["dep"] = b.deposited_kg.values
        d["dry"] = b.dry_deposit_kg.values
        d["residual"] = b.residual_kg.values
        error = None
        if "released_kg" in b:
            d["release"] = b.released_kg.values
            error = bed_check(folder, d, site, case)
        # Independently integrate all 144 interval exports and compare
        # against the separate daily file. Dry steps may never export.
        t = pd.read_csv(folder / "sediment_steps.csv", float_precision="round_trip")
        np.testing.assert_array_equal(t.year, d.index.year.repeat(144))
        np.testing.assert_array_equal(t.day, d.index.dayofyear.repeat(144))
        np.testing.assert_array_equal(
            t.end_s, np.tile(np.arange(600, 86401, 600), len(b))
        )
        masses = t.filter(regex=r"^class[1-5]_kg$").values
        assert (
            masses.shape == (len(b) * 144, 5)
            and np.isfinite(masses).all()
            and (masses >= 0).all()
        )
        assert (masses[t.mean_m3_s <= 0] == 0).all()
        totals = masses.reshape(-1, 144, 5).sum(axis=1)
        np.testing.assert_allclose(
            totals.sum(axis=1), d.sim, rtol=150 * np.finfo(float).eps, atol=0.0
        )
        if case in ("hourly", "hourly0"):
            for k, x in enumerate(totals.T):
                classes.append(
                    {
                        "site": site,
                        "case": case,
                        "particle": k + 1,
                        "out_t": x.sum() / 1000,
                    }
                )
        else:
            for record, x in zip(classes[-5:], totals.T, strict=True):
                record["out_t"] = x.sum() / 1000
                np.testing.assert_allclose(
                    record["out_t"],
                    record["out_hill_t"] + record["out_channel_t"],
                    rtol=len(b) * np.finfo(float).eps,
                    atol=0.0,
                )
        measure(site, case, d, error)
        comparisons[case] = d.sim.copy()
    for left, right in [
        ("classes", "fresh_first"),
        ("mobile", "half_step"),
        ("mobile", "reset"),
    ]:
        if left not in comparisons or right not in comparisons:
            continue
        a, b = comparisons[left], comparisons[right]
        delta = (a - b).abs()
        day = delta.idxmax()
        print(site, left, right, day.date(), a.loc[day], b.loc[day], delta.loc[day])
        if left == "classes":
            # Same full class allowance even when the source partition differs.
            np.testing.assert_allclose(
                a, b, rtol=306 * 144 * np.finfo(float).eps, atol=0.0
            )
        if right == "reset":
            np.testing.assert_array_equal(a.loc[:"1985"], b.loc[:"1985"])

for file, rows in [
    ("scores", scores),
    ("events", events),
    ("budgets", budgets),
    ("classes", classes),
    ("annual", annual),
    ("largest", changes),
]:
    pd.DataFrame(rows).to_csv(
        output / (file + ".csv"), index=False, float_format="%.12g"
    )
print(pd.DataFrame(scores).round(2).to_string(index=False))

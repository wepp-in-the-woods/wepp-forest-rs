"""Read accepted steps and native layers. All tabulated water depths are mm."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from diagnostic import cases
from flood_replay import (
    ARCHIVE,
    BIN,
    BINS,
    HILLS,
    digest,
    identities,
    load,
    path,
    reduce_one,
    verify,
)

# isort: split
from results import save

FIRST = "1997-01-01"
LAST = "1997-01-07"
EPS = np.finfo("f").eps


def hourly(home, x):
    raw = [
        s.split(",")[1:]
        for s in (home / "err").read_text().splitlines()
        if s.startswith("ACCEPT,")
    ]
    q = pd.DataFrame(
        raw,
        columns=[
            "year",
            "julian",
            "hour",
            "net",
            "direct",
            "return_check",
            "applied",
            "initial_room",
            "ks",
            "suction",
        ],
    ).astype(float)
    q["date"] = pd.to_datetime(
        (q.year * 1000 + q.julian).astype(int).astype(str), format="%Y%j"
    ).dt.strftime("%Y-%m-%d")
    q["hour"] = q.hour.astype(int)
    q = q.drop(columns=["year", "julian"]).set_index(["date", "hour"])
    q *= 1000
    q.ks *= 3600
    data = x.copy()
    data["room"] = (
        ((data.ul / 1000).astype("f").astype(float) * 1000 - data.ice - data.opening)
        .clip(lower=0)
        .where(data.bottom <= 200, 0)
    )
    bins = data.groupby(["date", "hour"])[
        [
            "opening",
            "room",
            "intake",
            "returned",
            "lateral",
            "basal",
            "soil_evap",
            "root",
            "closing",
            "ice",
        ]
    ].sum()
    assert len(q) == len(q.index.unique()) and (q.index.isin(bins.index)).all()
    q = q.join(bins)
    np.testing.assert_allclose(q.return_check, q.returned, atol=0, rtol=1e-14)
    np.testing.assert_allclose(q.applied, q.intake, rtol=2 * EPS, atol=0)
    q = q.drop(columns=["return_check", "applied"])
    q["surface"] = q.direct + q.returned
    q["surface_change"] = q.net - q.intake - q.direct
    q["soil_error"] = (
        q.opening
        + q.intake
        - q.returned
        - q.lateral
        - q.basal
        - q.soil_evap
        - q.root
        - q.closing
    )
    assert q.soil_error.abs().max() < 1e-9
    return q.reset_index()


def audit(w, g, h, a, stocks):
    home = path(w, g, h, a)
    exe = (
        (ARCHIVE if g == "source" else w / "autumn" if g in ["nov", "power"] else w)
        / a
        / BIN
    )
    assert (home / "binary").read_text().strip() == digest(exe)
    for marker in ["trial", "inflow", "study-arm", "sync", "runs"]:
        ref = path(ARCHIVE, "source", h, a) / marker
        if marker == "runs":
            assert (home / marker).samefile(ref)
        else:
            assert (home / marker).read_bytes() == ref.read_bytes()
    assert (home / "exit").read_text().strip() == "0"
    logs = (home / "err").read_text().splitlines()
    assert (home / "power").exists() == (g == "power")
    assert (home / "bypass95").exists() == (g == "bypass")
    if stocks is not None:
        assert stocks == (home / "stocks").read_text()
        change = np.diff(np.loadtxt(home / "stocks"), axis=1).sum()
        [seen] = [float(row.split(",")[1]) for row in logs if row.startswith("SWAP,")]
        np.testing.assert_allclose(change, seen, rtol=0, atol=6 * np.finfo(float).eps)
    else:
        change = 0.0
    stats = load(home)
    summary, check = reduce_one(home)
    ref = path(ARCHIVE, "source", h, a)
    if g in ["self", "nov", "source", "bypass"]:
        assert identities(home) == identities(ref)
    hist = pd.read_parquet(home / "daily.parquet")
    if stocks is not None:
        old = pd.read_parquet(path(w, "source", h, a) / "daily.parquet")
        pd.testing.assert_frame_equal(
            hist.loc[:"1996"], old.loc[:"1996"], check_exact=True
        )
    x = pd.read_parquet(home / "layers.parquet")
    assert x.received.eq(0).all() and check["days"] == (
        76 if g in ["nov", "power"] else 46
    )
    wat = home / "hills" / str(h) / "interchange"
    water = pd.read_parquet(wat / "H.wat.parquet")
    water.index = hist.index
    peak = pd.read_parquet(wat / "H.peak.parquet")
    peak.index = hist.index
    assert len(hist) == 16802
    closing = summary.groupby("date")[["closing", "ice"]].sum().sum(axis=1)
    dates = pd.to_datetime(closing.index)
    np.testing.assert_allclose(
        closing.values + water.ProfileWPStore.loc[dates],
        hist.stock.loc[dates],
        rtol=4 * EPS,
        atol=0,
    )
    row = {
        **stats,
        **check,
        "wall_s": float(logs[-1].split()[1]),
        "binary": digest(exe),
    }
    if g == "source":
        return row, None, None, None, None
    q = hourly(home, x)
    totals = q.groupby("date")[["surface", "lateral", "basal"]].sum()
    ix = pd.to_datetime(totals.index)
    np.testing.assert_allclose(
        totals.values,
        hist.loc[ix, totals.columns].values,
        rtol=6 * EPS,
        atol=24e-6 / stats["area"],
    )
    np.testing.assert_allclose(
        q.groupby("date").surface.max().values,
        hist.loc[ix, "peak"].values,
        rtol=6 * EPS,
        atol=24e-6 / stats["area"],
    )
    day = hist.loc[FIRST]
    week = hist.loc[FIRST:LAST]
    hour = q[q.date == FIRST]
    assert hour.ice.eq(0).all() and len(hour) == 24
    values = {
        "hill": h,
        "arm": a,
        "trial": g,
        "swap_mm": change * 1000,
        "opening": hour.opening.iloc[0] + water.ProfileWPStore.loc[FIRST],
        "room": hour.room.iloc[0],
        "rain_melt": day.rain_melt,
        "net": hour.net.sum(),
        "intake": hour.intake.sum(),
        "surface": day.surface,
        "direct": hour.direct.sum(),
        "returned": hour.returned.sum(),
        "lateral": day.lateral,
        "basal": day.basal,
        "base": day.base,
        "delivery": day.delivery,
        "closing": day.stock,
        "peak": day.peak,
        "peak_hour": day.hour,
        "peak5": peak.peak_5min_mm_h.loc[FIRST],
        "start5": peak.peak_5min_start_s.loc[FIRST],
        "jan2_surface": week.surface.iloc[1],
        "jan2_peak": week.peak.iloc[1],
        "week_surface": week.surface.sum(),
        "week_peak": week.peak.max(),
        "week_peak_date": week.peak.idxmax().date(),
        "week_delivery": week.delivery.sum(),
    }
    if g not in ["power", "nov"]:
        return row, values, None, None, None
    selected = hist.loc["1996-09-30":LAST].copy()
    selected["precip"] = water.P
    selected["reserve"] = water.ProfileWPStore
    selected["peak5"] = peak.peak_5min_mm_h
    selected["daily_net"] = pd.Series(q.groupby("date").net.sum().values, index=ix)
    selected["daily_intake"] = pd.Series(
        q.groupby("date").intake.sum().values, index=ix
    )
    key = {"hill": h, "arm": a, "trial": g}
    layer = x[x.date.between("1996-11-01", LAST)]
    if a == "legacy" and g == "nov":
        # Reconstruct donor supply before the upward sweep can return water.
        z = layer[layer.date == FIRST]
        n = int(z.bottom.nunique())
        k = np.array(
            [
                np.fromstring(r[2:], sep=",")[5:].reshape(n, 6)
                for r in logs
                if r.startswith("K,1997,1,1,")
            ]
        )
        assert k.shape == (24, n, 6)

        def grid(name):
            return z[name].to_numpy().reshape(24, n)

        gross = grid("opening") + grid("intake")

        def real(values):
            return (values / 1000).astype("f").astype(float) * 1000

        limit = real(grid("ul"))
        surplus = np.maximum(0, gross - real(grid("fc")))
        factor = np.clip(
            (gross / limit) ** k[:, :, 4].astype("f").astype(float), 0.002, 1
        )
        capacity = 3600000 * k[:, :, 2].astype("f").astype(float)
        unrestricted = np.minimum(capacity * factor, surplus)
        # All interior transfers survive removal of both overrides.
        np.testing.assert_allclose(
            unrestricted[:, :-1], grid("down")[:, :-1], rtol=0, atol=1e-10
        )
        assert np.all(grid("ice") == 0)
        within = grid("trigger")[:, :-1]
        assert np.all((within >= 0) & (within <= 3))
        pd.DataFrame(
            {
                "hill": h,
                "hour": z.hour,
                "bottom": z.bottom,
                "switch": z.trigger,
                "power_factor": factor.ravel(),
                "conductivity_mm_h": capacity.ravel(),
                "surplus": surplus.ravel(),
                "power_transfer": unrestricted.ravel(),
                "recorded": z.down,
            }
        ).query("bottom<@z.bottom.max()").to_csv(w / f"check{h}.csv", index=False)

    return (
        row,
        values,
        q.assign(**key),
        layer.assign(**key),
        selected.rename_axis("date").reset_index().assign(**key),
    )


def attribution(events):
    rows = []
    for h in HILLS:
        t = events.query("hill==@h").set_index(["arm", "trial"])
        for key in [
            "surface",
            "intake",
            "lateral",
            "peak",
            "week_surface",
            "week_delivery",
        ]:
            d = t[key]
            ll, cc = d["legacy", "self"], d["candidate", "self"]
            lc, cl = d["legacy", "all"], d["candidate", "all"]
            state = ((lc - ll) + (cc - cl)) / 2
            rest = ((cl - ll) + (cc - lc)) / 2
            assert np.isclose(state + rest, cc - ll)
            rows.append(
                {
                    "hill": h,
                    "metric": key,
                    "change": cc - ll,
                    "liquid": state,
                    "other": rest,
                    "interaction": (cc - cl) - (lc - ll),
                    "legacy_legacy": ll,
                    "legacy_d6": lc,
                    "d6_legacy": cl,
                    "d6_d6": cc,
                }
            )
    return pd.DataFrame(rows)


def main(w):
    verify()
    jobs = [
        (g, h, a, None)
        for h in HILLS
        for g in ["source", "nov", "power"]
        for a in BINS
        if g != "power" or a == "legacy"
    ] + list(cases(w))
    rows = [audit(w, *j) for j in jobs]
    stats = pd.DataFrame([r[0] for r in rows])
    events = pd.DataFrame([r[1] for r in rows if r[1]])
    tables = {"runs": stats, "event": events, "effects": attribution(events)}
    for i, name in enumerate(["hourly", "layers", "daily"], 2):
        table = pd.concat([r[i] for r in rows if r[i] is not None], ignore_index=True)
        if name == "layers":
            layer = table[table.date == FIRST]
            by = layer.groupby(["hill", "arm", "trial", "top", "bottom"])
            agg = by[
                [
                    "intake",
                    "request",
                    "lateral",
                    "down",
                    "up",
                    "basal",
                    "returned",
                    "soil_evap",
                    "root",
                ]
            ].sum()
            agg["net_down"] = agg.down - agg.up
            agg["liquid_start"] = by.opening.first()
            agg["liquid_end"] = by.closing.last()
            agg["full_limit"] = by.ul.first()
            agg["switch_hours"] = by.trigger.apply(lambda u: u.between(1, 3).sum())
            tables["contacts"] = agg.reset_index()
            table = layer
        if name == "hourly":
            table = table[table.date.between("1996-12-31", "1997-01-02")]
        tables[name] = table
    tables["percolation"] = pd.concat([pd.read_csv(w / f"check{h}.csv") for h in HILLS])
    rows = []
    for h in HILLS:
        for a in BINS:
            frame = pd.read_parquet(path(w, "nov", h, a) / "layers.parquet")
            for start, end in [
                ("1996-11-17", "1996-11-21"),
                ("1996-12-29", "1996-12-31"),
            ]:
                bands = frame[frame.date.between(start, end)].groupby(["top", "bottom"])
                t = bands[
                    [
                        "intake",
                        "down",
                        "up",
                        "lateral",
                        "root",
                        "soil_evap",
                        "returned",
                        "basal",
                    ]
                ].sum()
                t["opening"] = bands.opening.first()
                t["closing"] = bands.closing.last()
                rows.append(t.reset_index().assign(hill=h, arm=a, start=start, end=end))
    tables["antecedent"] = pd.concat(rows)
    pairs = []
    for h in HILLS:
        for a in BINS:
            base = path(w, "standard", h, a, "S")
            src = path(ARCHIVE, "source", h, a, "S")
            base.mkdir(parents=True, exist_ok=True)
            for f in ["hills", "err"]:
                if not (base / f).exists():
                    (base / f).symlink_to(src / f)
            load(base)
            data = pd.read_parquet(base / "daily.parquet")
            for dt in [FIRST, "1997-01-02"]:
                pairs.append(
                    dict(
                        hill=h,
                        arm=a,
                        date=dt,
                        opening=data.stock.shift()[dt],
                        **data.loc[dt].to_dict(),
                    )
                )
    tables["standard"] = pd.DataFrame(pairs)
    for name, table in tables.items():
        save(table, w / f"{name}.csv")
        print(name, len(table), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

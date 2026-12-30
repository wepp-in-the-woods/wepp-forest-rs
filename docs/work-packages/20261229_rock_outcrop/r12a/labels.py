"""Reconcile snapshot tracers with measured output masses from each R12 run."""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
r12 = here.parent / "r12/results"
work = Path(os.environ["X"])
prev = Path(os.environ["PREV"])
period = slice("1982", "2003")


def read_tags(a, d, windows):
    base = work / f"tag-{a}"
    checks = json.loads((here / "results/probes.json").read_text())
    assert (
        next(v for v in checks if v["model"] == a)["original"]
        == json.loads((prev / f"network/{a}/main/verified.json").read_bytes())["digest"]
    )
    with (base / "log").open() as f:
        tags = np.array(
            [
                np.fromstring(s[7:].replace("[", "").replace("]", ""), sep=",")
                for s in f
                if s.startswith("tracer,")
            ]
        )
    assert tags.shape == (len(d), 30) and np.isfinite(tags).all() and tags.min() >= 0
    np.testing.assert_array_equal(tags[:, 0], d.index.year)
    np.testing.assert_array_equal(tags[:, 1], d.index.day_of_year)
    first_h, first_c, via_h, via_c = tags[:, 2:6].T
    sent, opening, closing = np.split(tags[:, 6:], 3, axis=1)
    np.testing.assert_allclose(
        first_h + via_h + first_c + via_c, d.outlet_kg, atol=1e-9, rtol=1e-12
    )
    # Each snapshot is independent. It has no new inputs between relabelings.
    residual = opening - closing - sent
    np.testing.assert_allclose(opening, closing + sent, rtol=1e-11, atol=1e-9)
    pair = sent.reshape(-1, 4, 2)
    assert (
        pair <= np.column_stack((via_h, via_c))[:, None, :] * (1 + 1e-10) + 1e-10
    ).all()
    before = np.vstack([np.zeros(8), closing[:-1]])
    first = d.index.isin(windows["first"])
    october = (d.index.month == 10) & (d.index.day == 1)
    for mask, k in [(first, 0), (october, 2)]:
        np.testing.assert_array_equal(
            opening[~mask, k : k + 2], before[~mask, k : k + 2]
        )
        np.testing.assert_allclose(
            opening[mask, k : k + 2].sum(axis=1),
            d.opening_bed_kg[mask],
            rtol=1e-12,
            atol=1e-9,
        )
    np.testing.assert_array_equal(opening[~october, 4:], before[~october, 4:])
    np.testing.assert_array_equal(opening[october, 4:], before[october, 2:6])
    y = pd.DataFrame(
        {
            "first_hill": first_h,
            "first_channel": first_c,
            "via_hill": via_h,
            "via_channel": via_c,
        },
        index=d.index,
    )
    for k, name in enumerate(["before", "oct", "one", "two"]):
        y[name + "_hill"] = pair[:, k, 0]
        y[name + "_channel"] = pair[:, k, 1]
    for k in [
        "outlet",
        "released",
        "deposited",
        "hills",
        "detached",
        "bed_change",
        "opening_bed",
        "closing_suspended",
    ]:
        y[k] = d[k + "_kg"]
    print(a, "maximum label residual (kg)", np.abs(residual).max())
    return y / 1000


def reaches(path, d):
    r = pd.read_parquet(path / "main/output/interchange/sediment.channel.daily.parquet")
    assert len(r) == len(d) * 371
    np.testing.assert_array_equal(r.wepp_id, np.tile(np.arange(865, 1236), len(d)))
    np.testing.assert_array_equal(r.year, np.repeat(d.index.year, 371))
    np.testing.assert_array_equal(r.julian, np.repeat(d.index.day_of_year, 371))
    bed = r.bed_storage_end_kg.to_numpy().reshape(-1, 371)
    np.testing.assert_allclose(bed.sum(axis=1), d.bed_kg, rtol=1e-11, atol=1e-9)
    return bed / 1000


def study(a, events):
    path = prev / "network" / a
    d = pd.read_pickle(path / "flow.pkl")
    w = events[events.model.eq(a)]
    y = read_tags(a, d, w)
    bed = reaches(path, d)
    rows = []
    for r in w.itertuples():
        start, end = y.index.get_loc(r.first), y.index.get_loc(r.last)
        s = y.loc[r.first : r.last].sum()
        np.testing.assert_allclose(s.outlet, r.mass_t, rtol=1e-10)
        delta = bed[end] - bed[start - 1]
        np.testing.assert_allclose(delta.sum(), s.bed_change, atol=1e-9)
        rows.append(
            {
                "model": a,
                "first": r.first,
                "last": r.last,
                "peak": r.peak,
                "rank": r.rank,
                "days": r.n,
                "outlet_t": s.outlet,
                "via_bed_t": s.via_hill + s.via_channel,
                "before_t": s.before_hill + s.before_channel,
                "before_hill_t": s.before_hill,
                "one_year_t": s.one_hill + s.one_channel,
                "two_year_t": s.two_hill + s.two_channel,
                "two_year_hill_t": s.two_hill,
                "net_bed_t": s.bed_change,
                "drawn_t": -delta[delta < 0].sum(),
                "pickup_t": s.released,
                "deposit_t": s.deposited,
                "incoming_t": s.hills,
                "fresh_t": s.detached,
            }
        )
    table = pd.DataFrame(rows).sort_values("first")
    z = y.loc[period].copy()
    z["event"] = False
    for r in table.itertuples():
        z.loc[r.first : r.last, "event"] = True
    # The episode tag outside threshold runs has no interpretation for this analysis.
    z.loc[~z.event, ["before_hill", "before_channel"]] = np.nan
    z.insert(0, "model", a)
    return table, z.rename_axis("date").reset_index()


def export(frame, name):
    frame.to_csv(
        here / "results" / name,
        index=False,
        float_format="%.12g",
        compression={"method": "gzip", "mtime": 0} if name.endswith("gz") else None,
    )


if __name__ == "__main__":
    assert __debug__
    events = pd.read_csv(r12 / "episodes.csv", parse_dates=["first", "last", "peak"])
    episodes, daily = zip(*(study(a, events) for a in ("F", "E", "C")), strict=True)
    export(pd.concat(episodes), "episodes.csv")
    export(pd.concat(daily), "sediment.csv.gz")

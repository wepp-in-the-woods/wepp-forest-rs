"""Offline checks of the R4a reductions against each other and the archived R4 digests."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from freeze import R4
from hills import HILLS
from reduce_a import COUNTERS, DATES


def verify(root):
    def read(name):
        return pd.read_csv(root / (name + ".csv"))

    inv = read("inventory")
    years = read("annual")
    assert len(inv) == 1728 and len(years) == 48
    assert inv.discordant.eq(0).all()
    activity = pd.read_csv(R4 / "activity.csv")
    joined = inv.merge(activity, on=["arm", "hill"], validate="1:1")
    assert len(joined) == 1728 and joined.events_x.equals(joined.events_y)
    assert joined.file_bytes.equals(joined.pass_bytes)
    for col in ["zero", "events"]:
        assert inv.groupby("arm")[col].sum().equals(years.groupby("arm")[col].sum())
    assert (years.days == 864 * (365 + years.year.mod(4).eq(0).astype(int))).all()
    assert (years.live_bytes == 72 * years.days + 7288 * years.events).all()
    assert (years.zero_class_bytes == 5760 * years.zero).all()
    assert (years.zero_class_bytes <= years.live_bytes).all()
    ledger = pd.read_csv(root / "daily.csv.gz", parse_dates=["date"])
    keys = ["arm", "hill"]
    locations = ledger.groupby(keys)
    assert len(locations) == 2 * len(HILLS) and set(ledger.hill) == set(HILLS)
    assert all(g.date.tolist() == DATES.tolist() for _, g in locations)
    ofes = activity.set_index(keys).ofes
    assert all(
        (g[COUNTERS[:7]].sum(axis=1) == 24 * ofes.loc[k]).all() for k, g in locations
    )
    assert (ledger[COUNTERS[7:11]].sum(axis=1) == ledger.return_only).all()
    assert (ledger.export == ledger.outlet.eq("export")).all()
    assert (ledger.complete == (ledger.dep | ledger.export)).all()
    assert (locations.closing.shift(fill_value=0) == ledger.opening).all()
    flowcounts = locations.outlet.value_counts().unstack(fill_value=0)
    sub = inv.set_index(keys).loc[flowcounts.index]
    assert sub.zero.equals(flowcounts.zero)
    assert sub.events.equals(flowcounts.zero + flowcounts.export)
    carry = ledger[(ledger.arm == "D0") & ledger.dep & ~ledger.det & ~ledger.export]
    assert list(zip(carry.hill, carry.date.dt.strftime("%Y-%m-%d"))) == [
        (10, "1984-05-12"),
        (95, "1982-05-08"),
    ]
    xkeys = keys + ["outlet"]
    agg = read("cross").set_index(xkeys).sort_index()
    cols = COUNTERS[:12] + COUNTERS[13:16]
    assert ledger.groupby(xkeys)[cols].sum().equals(agg[cols])
    assert (ledger.groupby(xkeys).size() == agg.days).all()
    assert np.all(agg.pack_s >= agg.zip_s)
    assert np.all(agg.chain_s >= agg[COUNTERS[16:20]].sum(axis=1))
    original = pd.read_csv(R4 / "handoff.csv.gz").set_index(keys)
    hill = read("hills").set_index(keys)
    assert hill.pass_sha.equals(original.loc[hill.index].hbp)
    routed = read("network").set_index("arm")
    prior = pd.read_csv(R4 / "network_cost.csv").groupby("arm").first()
    assert routed.output_sha.equals(prior.loc[routed.index].output_sha)
    assert np.allclose(read("samples").groupby("arm").percent.sum(), 100)
    control = read("baseline").set_index(keys)
    assert control.index.equals(hill.index)
    assert (control.wall_s <= control.batch_wall_s).all()
    print(
        f"Passed for {len(inv)} complete pass files, {len(years)} annual groups and {len(ledger)} instrumented hill-days."
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]))

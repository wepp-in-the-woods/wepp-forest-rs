"""Check both stopped histories independently and compare the bounded replays."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))

import pandas as pd
from results import load, save

w = Path(sys.argv[1]).resolve()
records = []
trial = []
for arm in ["equal", "flux"]:
    path = Path(arm) / "blackwood/61/D/candidate"
    fail = w / path
    assert (fail / "exit").read_text().strip() == "1"
    record = re.search(
        r"Wave-1 mass imbalance at minute (\d+), supplied (\S+), spent (\S+) kg on OFE (\d+), (\d+) day (\d+)",
        (fail / "err").read_text(),
    )
    minute, supply, spent, ofe, year, day = record.groups()
    replay = w / "two_year" / path
    assert (replay / "exit").read_text().strip() == "0"
    rows = [
        r.split(",")[1:]
        for r in (replay / "err").read_text().splitlines()
        if r.startswith("SUBNORMAL,")
    ]
    assert any(
        (int(q), float(a), float(b)) == (int(minute), float(supply), float(spent))
        for q, a, b, _ in rows
    )
    assert all(abs(float(a) - float(b)) <= float(bound) for _, a, b, bound in rows)
    stats = load(replay, "1981-12-31", expect_mass_rejection=arm == "flux")
    stats["hourly_accepted"] = arm == "equal"
    records.append(
        dict(
            **stats,
            year=year,
            day=day,
            minute=minute,
            ofe=ofe,
            supplied_kg=float(supply),
            spent_kg=float(spent),
            gap_kg=float(supply) - float(spent),
            absolute_bound_kg=float(rows[0][3]),
            subnormal_calls=len(rows),
            max_gap_kg=max(abs(float(a) - float(b)) for _, a, b, _ in rows),
        )
    )
    first = pd.read_parquet(w / "first_year" / path / "daily.parquet")
    actual = pd.read_parquet(replay / "daily.parquet")
    pd.testing.assert_frame_equal(
        actual.loc["1980"], first[actual.columns], check_exact=True
    )
    for y, d in actual.groupby(actual.index.year):
        trial.append(
            dict(
                trial=arm,
                year=y,
                **d[["surface", "lateral", "delivery", "et"]].sum().to_dict(),
                peak=d.peak.max() if "peak" in d else None,
            )
        )
pd.DataFrame(records).to_csv(w / "guard.csv", index=False)
save(pd.DataFrame(trial), w / "startup.csv")

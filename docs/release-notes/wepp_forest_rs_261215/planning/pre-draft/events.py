"""Compare total modeled export in the same Blackwood windows as the field record."""

import math
import sys
from pathlib import Path

from fields import rows
from routing import save, series


def evaluate(work, dest):
    base = Path(__file__).resolve().parents[4] / "work-packages"
    records = [
        r
        for r in rows(base / "20261214_sediment_calibration/10336660.csv")
        if r["period"] == "test"
    ]
    observed = {r["date"]: float(r["obs_sed"]) for r in records}
    assert len(records) == len(observed) == 2464
    earlier = {
        r["event"]: r
        for r in rows(base / "20261216_blackwood_cedar_110/events.csv")
        if r["case"] == "old-ref" and r["period"] == "test"
    }
    assert len(earlier) == 17
    largest = sorted(earlier, key=lambda i: float(earlier[i]["obs_t"]), reverse=True)[
        :2
    ]
    flows = {r["run"]: r for r in rows(dest / "gauge.csv") if r["site"] == "black"}
    histories = {"observed_suspended": observed}
    for code, folder in {
        "BB": "run/black/beta/beta",
        "BR": "common/beta/rust",
        "RB": "common/rust/beta",
        "RR": "common/rust/rust",
        "paired": "run/black/rust/rust",
    }.items():
        dates, values, sha = series(
            work / folder, "black", "beta" if code.endswith("B") else "rust"
        )
        assert sha == next(
            r["output_sha256"]
            for r in rows(dest / "routes.csv")
            if r["site"] == "black" and r["run"] == code
        )
        histories[code] = {
            d.isoformat(): k for d, k in zip(dates, values[:, 2], strict=True)
        }
    out = []
    for label, ids in [
        ("two_largest", largest),
        ("other_events", sorted(set(earlier) - set(largest))),
        ("outside", ["0"]),
        ("all", list(earlier) + ["0"]),
    ] + [(k, [k]) for k in earlier]:
        dates = [r["date"] for r in records if r["event"] in ids]
        amounts = {
            name + "_t": math.fsum(d[dstr] for dstr in dates) / 1000
            for name, d in histories.items()
        }
        if label in earlier:
            prev = earlier[label]
            assert dates[0] == prev["start"] and dates[-1] == prev["end"]
            assert math.isclose(
                amounts["paired_t"], float(prev["sim_t"])
            ) and math.isclose(amounts["observed_suspended_t"], float(prev["obs_t"]))
        elif label == "all":
            assert len(dates) == 2464
            for code, row in flows.items():
                assert math.isclose(amounts[code + "_t"], float(row["sediment_t"]))
        out.append(
            {
                "event": label,
                "start": dates[0] if label in earlier else "",
                "end": dates[-1] if label in earlier else "",
                "days": len(dates),
                **amounts,
            }
        )
    save(dest / "events.csv", out)


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))

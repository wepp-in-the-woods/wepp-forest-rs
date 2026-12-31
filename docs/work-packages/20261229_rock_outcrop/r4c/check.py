"""Offline R4c consistency checks. Timings and build hashes may change across machines."""

import csv
import gzip
import sys
from pathlib import Path

from reduce import MIB, PRIOR, batches


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def verify(folder):
    old = read(PRIOR / "annual.csv")
    annual = read(folder / "annual.csv")
    admissions = read(folder / "admission.csv")
    routes = read(folder / "routes.csv")
    carry = read(folder / "carryover.csv")
    assert len(annual) == 48 and len(admissions) == 16 and len(routes) == 8
    for r, s in zip(annual, old, strict=True):
        for col in ["arm", "year", "days", "events", "zero", "stored"]:
            assert r[col] == s[col], (r[col], s[col])
        days, events, zero, dense, compact = map(
            int, (r[k] for k in ("days", "events", "zero", "dense", "compact"))
        )
        assert dense == int(s["live_bytes"]) == 72 * days + 7288 * events
        assert compact == 72 * days + 1440 * zero + 7296 * (events - zero)
        assert int(r["largest_raw_plus_parser"]) > int(r["largest_parser_year"]) > 0
        assert (int(r["scan_ns"]) > 0) == (r["year"] == "1980")
        assert (int(r["decode_ns"]) > 0) == (r["year"] != "1980")
        assert all(int(r[k]) > 0 for k in ("plan_ns", "compact_ns", "dense_ns"))
    with gzip.open(PRIOR / "daily.csv.gz", "rt") as f:
        dates = {
            (r["hill"], r["date"])
            for r in csv.DictReader(f)
            if r["arm"] == "D0"
            and r["outlet"] == "zero"
            and r["dep"] == "True"
            and r["det"] == "False"
        }
    assert len(dates) == len(carry) == 2 and dates == {
        (r["hill"], r["date"]) for r in carry
    }
    for row in carry:
        assert float(row["deposited_kg"]) == float(row["detached_kg"]) > 0
        assert float(row["runoff_m3"]) > 0 and float(row["export_kg"]) == 0
    for a in ("A", "D0"):
        clean = [r for r in read(folder / "clean_days.csv") if r["arm"] == a]
        assert [int(r["year"]) for r in clean] == list(range(1980, 2004))
        assert sum(int(r["days"]) for r in clean) == {"A": 4196, "D0": 3196}[a]
        for r in clean:
            assert 0 < int(r["peak_flowing_hills"]) <= 864
            assert r["peak_date"].startswith(r["year"])
            assert 0 <= float(r["peak_gauge_kg"]) <= float(r["gauge_kg"])
            assert 0 <= float(r["peak_remobilized_kg"]) <= float(r["remobilized_kg"])

        years = [r for r in annual if r["arm"] == a]
        assert [int(r["year"]) for r in years] == list(range(1980, 2004))
        assert sum(int(r["days"]) for r in years) == 864 * 8766
        assert sum(int(r["gross"]) for r in years) == sum(
            int(r["wire_det"]) for r in read(PRIOR / "inventory.csv") if r["arm"] == a
        )
        runs = [r for r in routes if r["arm"] == a]
        assert len({r["stderr_sha"] for r in runs}) == 1
        for build, key in [("base", "dense"), ("compact", "compact")]:
            pair = [r for r in runs if r["build"] == build]
            assert sorted(r["mode"] for r in pair) == ["ahead", "annual"]
            assert len({r["output_sha"] for r in pair}) == 1
            for mib in (512, 1024, 2048, 4096):
                spans = batches(years, key, mib)
                (adm,) = [
                    r
                    for r in admissions
                    if (r["arm"], r["layout"], int(r["mib"])) == (a, key, mib)
                ]
                assert adm["ahead_opens_per_hill"] == str(len(spans) or "rejected")
                assert adm["ahead_years"] == " + ".join(
                    str(j - i) for i, j, _, _ in spans
                )
                assert adm["peak_planned_bytes"] == str(
                    max((s + d for _, _, s, d in spans), default="")
                )
                assert (
                    int(adm["annual_min_mib"])
                    == (max(int(y[key]) for y in years) + MIB - 1) // MIB
                )
                if mib == 4096:
                    for r in pair:
                        count = 24 if r["mode"] == "annual" else len(spans)
                        assert count == int(r["per_hill"]) and 864 * count == int(
                            r["opens"]
                        )
                        assert all(
                            float(r[k]) > 0
                            for k in ("wall_s", "user_s", "system_s", "peak_kib")
                        )
    assert len({r["deck_sha"] for r in routes}) == 1
    for build in ("base", "compact"):
        assert len({r["binary_sha"] for r in routes if r["build"] == build}) == 1
    print(
        "Verified 48 years, 16 admission estimates, two carryover events and eight route records."
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    verify(Path(sys.argv[1]))

"""Cross-check the diagnostic against the R4a full inventory and compute memory admission."""

import csv
import gzip
import sys
from collections import Counter
from pathlib import Path

PRIOR = Path(__file__).resolve().parents[1] / "r4a/results"
MIB = 1024**2
KEYS = [
    "hill",
    "year",
    "days",
    "events",
    "zero",
    "gross",
    "temporary",
    "dense",
    "compact",
    "decode_ns",
    "repeat_plan_ns",
    "dense_ns",
    "compact_ns",
    "scan_ns",
    "plan_ns",
    "stored",
]


def write(path, rows):
    with path.open("w") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def batches(rows, key, mib):
    # First year comes directly from the scan. Later batches hold the complete
    # compressed range together with the largest decoded year of the batch.
    limit = mib * MIB
    values = [int(r[key]) for r in rows]
    first = 0
    spans = []
    while first < len(rows):
        stored = decoded = 0
        end = first
        while end < len(rows):
            raw = 0 if end == 0 else int(rows[end]["stored"])
            biggest = max(decoded, values[end])
            if stored + raw + biggest > limit:
                break
            stored += raw
            decoded = biggest
            end += 1
        if first == end:
            return []
        spans.append((first, end, stored, decoded))
        first = end
    return spans


def main(w):
    with gzip.open(PRIOR / "blocks.csv.gz", "rt") as f:
        blocks = {
            (r["arm"], int(r["hill"]), int(r["year"])): (
                int(r["stored"]),
                int(r["raw"]),
            )
            for r in csv.DictReader(f)
        }
    with (PRIOR / "inventory.csv").open() as f:
        hills = {(r["arm"], int(r["hill"])): r for r in csv.DictReader(f)}
    with (PRIOR / "annual.csv").open() as f:
        annual = {(r["arm"], int(r["year"])): r for r in csv.DictReader(f)}
    matched = []
    admission = []
    for arm in ["A", "D0"]:
        totals = {y: Counter() for y in range(1980, 2004)}
        for h in range(1, 865):
            check = Counter()
            with (w / arm / f"{h}.csv").open() as f:
                rows = [
                    dict(zip(KEYS, map(int, line), strict=True))
                    for line in csv.reader(f)
                ]
            for y, row in zip(totals, rows, strict=True):
                assert (row.pop("hill"), row.pop("year")) == (h, y)
                assert (row["scan_ns"] > 0) == (y == 1980)
                assert (row["decode_ns"] > 0) == (y != 1980)
                length, raw = blocks[arm, h, y]
                assert row["stored"] == length
                assert (
                    row["compact"]
                    == row["dense"] + 8 * row["events"] - 5856 * row["zero"]
                )
                stats = totals[y]
                temp = row.pop("temporary")
                stats["largest_parser_year"] = max(stats["largest_parser_year"], temp)
                stats["largest_raw_plus_parser"] = max(
                    stats["largest_raw_plus_parser"], temp + raw
                )
                stats.update(row)
                check.update(row)
            ref = hills[arm, h]
            for k in ("events", "zero", "gross"):
                assert check[k] == int(ref["wire_det" if k == "gross" else k]), (
                    arm,
                    h,
                    k,
                    check[k],
                    ref,
                )
        series = []
        for y, stats in totals.items():
            ref = annual[arm, y]
            for k in ("days", "events", "zero", "stored", "dense"):
                assert stats[k] == int(ref["live_bytes" if k == "dense" else k])
            series.append(dict(arm=arm, year=y, **stats))
        matched.extend(series)
        for key in ["dense", "compact"]:
            peak = max(series, key=lambda r: r[key])
            print(arm, key, "maximum", peak["year"], peak[key] / MIB, "MiB")
            for mib in [512, 1024, 2048, 4096]:
                spans = batches(series, key, mib)
                admission.append(
                    {
                        "arm": arm,
                        "layout": key,
                        "mib": mib,
                        "annual_min_mib": (peak[key] + MIB - 1) // MIB,
                        "ahead_opens_per_hill": len(spans) or "rejected",
                        "ahead_years": " + ".join(str(j - i) for i, j, _, _ in spans),
                        "peak_planned_bytes": max(
                            (s + d for _, _, s, d in spans), default=""
                        ),
                    }
                )
        print(
            arm,
            {
                k: sum(t[k] for t in totals.values())
                / (1e9 if k.endswith("_ns") else 1)
                for k in [
                    "events",
                    "zero",
                    "gross",
                    "scan_ns",
                    "decode_ns",
                    "plan_ns",
                    "dense_ns",
                    "compact_ns",
                ]
            },
        )
    write(w / "results/annual.csv", matched)
    write(w / "results/admission.csv", admission)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

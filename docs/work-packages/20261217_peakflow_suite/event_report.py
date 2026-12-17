"""Summarize the manual replay's five-minute CSVs. This module never runs a model."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import math
from pathlib import Path
import statistics
import tempfile

STEP = 5  # minutes
DAY = 24 * 60
GROUP = ("control", "id", "station", "profile", "texture", "severity", "climate")
DAILY = ("year", "julian_day", "ofe", "method", "minutes", "runoff_mm",
         "hourly_peak_mm_h", "peak_mm_h", "hourly_direct_peak_mm_h", "direct_peak_mm_h",
         "hourly_export_kg_m", "export_kg_m")
MEASURES = ("erosion", "export", "runoff", "direct")
FIELDS = (*GROUP, *DAILY, "detachment_kg_m", "deposition_kg_m",
          *(f"{key}_{suffix}" for key in MEASURES
            for suffix in ("intervals", "runs", "discontinuous")),
          "erosion_gap_intervals", "longest_erosion_gap_intervals", "erosion_windows_min")


def windows(starts):
    """Half-open [start, end) runs. Leading and trailing idle time never form gaps."""
    result = []
    for start in starts:
        if result and result[-1][1] == start:
            result[-1][1] += STEP
        else:
            result.append([start, start + STEP])
    return result


def activity(starts):
    result = {}
    for key in MEASURES:
        runs = windows(starts[key])
        result[f"{key}_intervals"] = len(starts[key])
        result[f"{key}_runs"] = len(runs)
        result[f"{key}_discontinuous"] = int(len(runs) > 1)
        if key == "erosion":
            gaps = [(b[0] - a[1]) // STEP for a, b in zip(runs, runs[1:])]
            result.update(erosion_gap_intervals=sum(gaps),
                          longest_erosion_gap_intervals=max(gaps, default=0),
                          erosion_windows_min="|".join(f"{a}-{b}" for a, b in runs))
    return result


def event_rows(case, daily, bins):
    """Use the model event day. Never infer activity in an unobserved interval."""
    header = next(bins)
    indices = [header.index(key) for key in ("detachment_kg_m", "deposition_kg_m",
                                              "export_kg_m", "direct_mm", "return_mm")]
    if header[:5] != ["year", "julian_day", "ofe", "start_min", "minutes"]:
        raise ValueError(f"{case['control']} unexpected interval key")
    for day in daily:
        if day["method"] == "dry":
            continue
        event = {k: case[k] for k in GROUP}
        event.update({k: day.get(k, "") for k in DAILY})
        if day["method"] not in ("refined", "routed"):
            # E.g. melt and hourly-only return. Keep the event with empty counts.
            if day["minutes"] != "60":
                raise ValueError(f"unexpected event method {event}")
            yield event
            continue
        key = [day[k] for k in ("year", "julian_day", "ofe")]
        if day["minutes"] != str(STEP):
            raise ValueError(f"wrong reporting step for {event}")
        active = {k: [] for k in MEASURES}
        detached, deposited = [], []
        for start in range(0, DAY, STEP):
            row = next(bins, None)
            if not row or row[:5] != [*key, str(start), str(STEP)]:
                raise ValueError(f"{case['control']} expected {key} at minute {start}, got {row}")
            det, dep, export, direct, returned = (float(row[i]) for i in indices)
            if not all(math.isfinite(x) and x >= 0 for x in (det, dep, export, direct, returned)):
                raise ValueError(f"{case['control']} invalid flux at {key}, minute {start}")
            detached.append(det)
            deposited.append(dep)
            if det > 0:
                active["erosion"].append(start)
            if export > 0:
                active["export"].append(start)
            if direct + returned > 0:
                active["runoff"].append(start)
            if direct > 0:
                active["direct"].append(start)
        event.update(detachment_kg_m=math.fsum(detached), deposition_kg_m=math.fsum(deposited))
        event.update(activity(active))
        yield event
    if next(bins, None) is not None:
        raise ValueError(f"{case['control']} unexpected extra intervals")


def process(job):
    root, case, dest = job
    folder = (root / case["control"]).with_suffix("") / str(STEP)
    with (folder / "comparison.csv").open(newline="") as daily, \
            (folder / "intervals.csv").open(newline="") as bins, dest.open("x", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS, lineterminator="\n")
        writer.writerows(event_rows(case, csv.DictReader(daily), csv.reader(bins)))
    return dest


def summary(events):
    groups = defaultdict(list)
    with events.open(newline="") as f:
        for row in csv.DictReader(f):
            counts = tuple(int(row[k]) if row[k] else None for k in
                           ("erosion_intervals", "erosion_discontinuous", "export_intervals",
                            "export_discontinuous", "runoff_discontinuous", "direct_discontinuous"))
            for key in [(row["climate"], row["severity"]), (row["climate"], "all"), ("all", "all")]:
                groups[key].append(counts)
    for (climate, severity), rows in sorted(groups.items()):
        observed = [r for r in rows if r[0] is not None]
        positive = [r[0] for r in observed if r[0]]
        yield dict(climate=climate, severity=severity, hourly_only=len(rows)-len(observed),
                   five_min_events=len(observed), eroding_events=len(positive),
                   erosion_intervals=sum(positive),
                   median_intervals_when_eroding=statistics.median(positive) if positive else "",
                   max_intervals_when_eroding=max(positive, default=""),
                   discontinuous_erosion_events=sum(r[1] for r in observed),
                   exporting_events=sum(r[2] > 0 for r in observed),
                   discontinuous_export_events=sum(r[3] for r in observed),
                   discontinuous_runoff_events=sum(r[4] for r in observed),
                   discontinuous_direct_events=sum(r[5] for r in observed))


def report(root, jobs):
    with (root / "manifest.csv").open(newline="") as f:
        cases = list(csv.DictReader(f))
    # Validate all cases before publishing the event table. Keep manifest order.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        parts = [(root, case, Path(tmp) / str(i)) for i, case in enumerate(cases)]
        events = Path(tmp) / "events.csv"
        with ProcessPoolExecutor(jobs) as pool, events.open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(FIELDS)
            for part in pool.map(process, parts):
                f.write(part.read_text())
        totals = Path(tmp) / "event-summary.csv"
        with totals.open("w", newline="") as f:
            for i, row in enumerate(summary(events)):
                if not i:
                    writer = csv.DictWriter(f, fieldnames=row, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
        for path in events, totals:
            path.replace(root / path.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path, help="existing manual suite output directory")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    report(args.replay, args.jobs)

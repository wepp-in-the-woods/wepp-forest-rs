"""Replay the unchanged 1986–2024 fractious-injustice watershed, including incomplete Rust histories."""
from convert_run import stage_control
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from itertools import zip_longest
import json
from pathlib import Path
import subprocess

from peak_series import comparison, rows
from replay_p1 import PIN
from replay_subtle_network import reference, stage, stage_watershed_engines

SOURCE = Path("/wc1/runs/fr/fractious-injustice/wepp/runs")
DIGEST = "8b5eb8958ffdf27b645513366a039574f1195da42990545ea45ad65c6c954fb6"
HILLS = range(1, 146)
START, STOP = date(1986, 1, 1), date(2025, 1, 1)


def build_passes(folder, source, binary, native, jobs):
    runs = stage(source, folder, DIGEST)
    jobs = min(len(HILLS), jobs)

    def worker(index):
        work = runs
        if native:
            # Native processes write private Fortran units. The original
            # relative paths lead to distinct H*.hbp and H*.wat.dat files.
            work = folder / f"worker-{index}"
            work.mkdir()
            for path in runs.iterdir():
                (work / path.name).symlink_to(path)
        errors = {}
        for i in HILLS[index::jobs]:
            deck = work / f"p{i}.run"
            if native:
                reference(binary, deck, "HILLSLOPE", folder / f"p{i}.log")
            else:
                shard = folder / "output" / f"H{i}.hbp"
                with shard.open("xb") as stream:
                    result = subprocess.run([binary, "write-pass", stage_control(deck), str(i)], cwd=work,
                                            stdout=stream, stderr=subprocess.PIPE, text=True)
                if result.returncode:
                    shard.unlink()
                    errors[i] = result.stderr.strip()
        return errors

    with ThreadPoolExecutor(jobs) as pool:
        return {i: err for group in pool.map(worker, range(jobs)) for i, err in group.items()}


def native_summary(folder):
    daily = rows(folder / "runs/chanwb.out")
    peaks = rows(folder / "runs/chan.out")
    events = rows(folder / "output/ebe_pw0.txt")
    dates = (START + timedelta(days=i) for i in range((STOP - START).days))
    for when, balance, peak, event in zip_longest(dates, daily, peaks, events):
        if None in (when, balance, peak, event):
            raise ValueError(f"incomplete native outlet history in {folder}")
        key = [str(when.year), str(when.timetuple().tm_yday), "208", "63"]
        if balance[:4] != key or peak[:4] != key or (
            int(event[2]) + START.year - 1, int(event[1]), int(event[0]), int(event[-1])
        ) != (when.year, when.month, when.day, 208):
            raise ValueError(f"native outlet key differs at {when} in {folder}")
    return dict(days=len(events), positive_outflow_days=sum(float(r[4]) > 0 for r in events),
                positive_export_days=sum(float(r[6]) > 0 for r in events),
                printed_export_kg=round(sum(float(r[6]) for r in events), 2))


def compare_consumer(rust, folder, native, candidate):
    routed = folder / "routed"
    result = subprocess.run([rust, "watershed", stage_control(folder / "runs/pw0.run"), routed],
                            stderr=subprocess.PIPE, text=True)
    partial = None
    report = {"reference": native_summary(native)}
    if result.returncode:
        signature = result.stderr.strip()
        daily = routed / "chanwb.out"
        partial = len(rows(daily)) if daily.is_file() else 0
        if partial >= (STOP - START).days:
            raise ValueError(f"watershed failed after final daily key: {signature}")
        report.update(failure=signature, next_outlet_date=str(START + timedelta(days=partial)))
    for name, lane in (("release", native), ("candidate", candidate)):
        if lane is not None and partial != 0:
            report[name] = comparison(routed, lane, START, STOP, 208, 63, prefix_days=partial)
    return report


def native_consumer(folder, binary, source):
    runs = stage(source, folder, DIGEST)
    for hill in HILLS:
        name = f"H{hill}.hbp"
        (folder/"output"/name).symlink_to(folder.parent/"output"/name)
    reference(binary, runs/"pw0.run", "WATERSHED", folder/"pw0.log")
    return folder


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--candidate-watershed", type=Path)
    parser.add_argument("--jobs", type=int, default=4, help="concurrent hillslope processes")
    parser.add_argument("--require-complete", action="store_true",
                        help="exit unsuccessfully if a Rust pass or watershed run stops")
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    dest = args.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    rust, consumers = stage_watershed_engines(args.forest, dest, args.candidate_watershed)
    report = dict(source=str(args.source.resolve()), inputs_sha256=DIGEST, forest_pin=PIN,
                  executables=json.loads((dest / "executables.json").read_text()))
    for producer in ("forest", "rust"):
        folder = dest / producer
        is_forest = producer == "forest"
        errors = build_passes(folder, args.source, dest/"wepp_261207_hill" if is_forest else rust,
                              is_forest, args.jobs)
        if errors:
            report[producer] = dict(completed_hills=len(HILLS) - len(errors), failures=errors)
        else:
            if is_forest:
                native = folder
                reference(consumers["release"], folder/"runs/pw0.run", "WATERSHED", folder/"pw0.log")
            else:
                native = native_consumer(folder/"release", consumers["release"], args.source)
            candidate = (native_consumer(folder/"candidate", consumers["candidate"], args.source)
                         if args.candidate_watershed else None)
            report[producer] = compare_consumer(rust, folder, native, candidate)
        (dest / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    if args.require_complete and any("failure" in report[p] or "failures" in report[p]
                                     for p in ("forest", "rust")):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

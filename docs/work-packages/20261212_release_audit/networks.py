"""Inventory archive watershed controls and route the available native HBP networks."""
import argparse
import calendar
import csv
import math
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from replay_local import CASES, COMMON_SUPPORT


def verify(directory, start, years):
    # Both archived HBP controls request one daily peak at the outlet.
    for filename in ("chan.out", "chanwb.out", "water_events.csv"):
        with (directory / filename).open() as stream:
            header = next(stream).replace(",", " ").split()
            for year in range(start, start + years):
                for day in range(1, 366 + calendar.isleap(year)):
                    fields = next(stream, "").replace(",", " ").split()
                    if (len(fields) != len(header) or fields[:2] != [str(year), str(day)]
                            or not all(math.isfinite(float(x)) for x in fields)):
                        raise ValueError(f"{directory}/{filename} invalid at {year=} {day=}")
            if next(stream, None) is not None:
                raise ValueError(f"{directory}/{filename} extra rows")


def check(source, work, start, years):
    runs = work / "runs"
    runs.mkdir(parents=True)
    (work / "output").mkdir()
    manifest = []

    def stage(name):
        data = (source / name).read_bytes()
        (runs / name).write_bytes(data)
        manifest.append(f"{sha256(data).hexdigest()}  {name}\n")
        return data

    deck = stage("pw0.run").decode().splitlines()
    key = [int(stage("pw0.chn").split()[1]), int(stage("pw0.imp").split()[1])]
    if deck[4] == "../output/pass_pw0.txt":
        key += [int(deck[5]), "ASCII"]
        # The control itself should be rejected before opening any pass.
    else:
        hills = int(deck[4])
        key += [hills, "HBP"]
        for name in ["pw0.str", "pw0.man", "pw0.slp", "pw0.cli", "pw0.sol", *COMMON_SUPPORT,
                     *(x for x in ("snow.txt", "frost.txt", "tc.txt", "phosphorus.txt") if (source / x).exists())]:
            stage(name)
        for n in range(1, hills + 1):
            name = deck[4 + 3 * n]
            if name != f"../output/H{n}.hbp":
                raise ValueError(f"unexpected pass in {source} at slot {n}")
            stage(name)
    inputs = "".join(manifest)
    (work / "inputs.sha256").write_text(inputs)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    result = subprocess.run([ROOT / "target/release/wepp-forest-rs", "watershed",
                             "pw0.run", "../routed", "--forest-sources"],
                            cwd=runs, env=env, capture_output=True, text=True)
    status = result.stderr.strip() or f"exit {result.returncode}"
    if not result.returncode:
        verify(work / "routed", start, years)
        status = "complete"
    return key + [sha256(inputs.encode()).hexdigest(), status]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--archive", type=Path, default=Path("/wc1/runs"))
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    with (dest / "networks.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("project channels ponds hills pass staged_manifest_sha256 status".split())
        for project, _, start, years, *_ in CASES:
            source = args.archive / project[:2] / project / "wepp/runs"
            try:
                result = check(source, dest / project, start, years)
            except FileNotFoundError as exc:
                result = ["", "", "", "", "", f"missing {Path(exc.filename).name}"]
            writer.writerow([project, *result])
            out.flush()


if __name__ == "__main__":
    main()

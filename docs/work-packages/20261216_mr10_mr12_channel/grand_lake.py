"""Run from the repository root. Save both full-year decks, passes and routing reports."""

import argparse
import csv
import math
import shutil
import subprocess
from pathlib import Path

EXAMPLES = Path("examples/run-files").resolve()
HILLS = EXAMPLES.parent / "delicate-game"
CHANNEL_FILES = ("pw0.str", "pw0.chn", "pw0.slp", "chan.inp")


def stage(folder, case):
    # Reproduce MR-05's first hour and MR-19's timed sequence independently.
    for name in CHANNEL_FILES:
        shutil.copy(EXAMPLES / name, folder)
    channel = (EXAMPLES / "pw0.run.toml").read_text()
    channel = channel.replace("../../tests", str(Path("tests").resolve()))
    (folder / "pw0.run.toml").write_text(channel.replace("../delicate-game", str(HILLS)))
    hill = (EXAMPLES / "p1.run.toml").read_text().replace("../delicate-game", str(HILLS))
    weather = (EXAMPLES / "p1.cli").read_text().splitlines()
    if case == "first":
        first = weather[15].split()
        if first[:4] != ["1", "1", "1", "80.0"]:
            raise ValueError("Grand Lake first date changed")
        first[3] = "30.0"
        weather[15] = " ".join(first)
    else:
        dry = Path("tests/fixtures/climate/midnight.cli").read_text().splitlines()[:15]
        dry[1] = "1 0 0"
        for row in weather[15:]:
            dry.append(" ".join(row.split()[:3]) + " 0 0 0 0 11 1 180 2 170 -2")
        weather = dry
        for day, start, duration, depth in [(1, 84600, 3600, 7.2), (2, 2700, 900, 2),
                                            (59, 84600, 3600, 80)]:
            hill += f"""
[[inputs.rain_events]]
start_day = {day}
start_s = {start}
duration_s = {duration}
depth_mm = {depth}
"""
    (folder / "p1.cli").write_text("\n".join(weather) + "\n")
    (folder / "p1.run.toml").write_text(hill)


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def report(case, out, inlet):
    daily = read(out / "sediment_budget.csv")
    arrivals = read(inlet)
    if len(daily) != 365 or len(arrivals) != 365:
        raise ValueError("expected one full year and a single inlet")
    residuals = []
    for j, (day, hill) in enumerate(zip(daily, arrivals), 1):
        for r in (day, hill):
            if (int(r["year"]), int(r["day"])) != (1, j):
                raise ValueError(f"misaligned day {j}")
        residuals.append(float(day["water_residual_m3"]))
    first = None
    early = []
    export = []
    with (out / "sediment_steps.csv").open() as stream:
        for index, step in enumerate(csv.DictReader(stream)):
            day, slot = divmod(index, 144)
            key = tuple(int(step[k]) for k in ("year", "day", "element", "end_s"))
            if key != (1, day + 1, 2, (slot + 1) * 600):
                raise ValueError(key)
            kg = math.fsum(float(step[f"class{i}_kg"]) for i in range(1, 6))
            if kg > 0 and first is None:
                first = (key[1], key[3], kg)
            if case == "midnight" and key[1] == 59 and key[3] <= 84600:
                early.append(kg)
            export.append(kg)
    if len(export) != 52560 or not all(map(math.isfinite, residuals + export)):
        raise ValueError("incomplete or nonfinite outlet series")
    peak = max(range(365), key=lambda j: abs(residuals[j]))
    days = [1, 2] if case == "first" else [59, 60, 61]
    print(case, out.name, "water residual m3 by day", {j: residuals[j-1] for j in days},
          "largest", (peak+1, residuals[peak]), "annual", math.fsum(residuals))
    print("first sediment (day, end_s, kg)", first, "annual kg", math.fsum(export))
    if early:
        print("day 59 kg through 23:30", math.fsum(early))
        # The controlled reach has no earlier mobile sediment or fresh detachment.
        return first is not None and first[0] == 59 and first[1] > 84600 and not any(early)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=Path("target/release/wepp-forest-rs"))
    parser.add_argument("--passes", type=Path, help="read existing passes from another replay")
    parser.add_argument("--check-onset", action="store_true",
                        help="require day 59 export to start strictly after 23:30")
    args = parser.parse_args()
    premature = []
    binary = args.binary.resolve()
    args.output.mkdir()
    for case in ("first", "midnight"):
        folder = (args.output / case).resolve()
        folder.mkdir()
        stage(folder, case)
        deck = folder / "pw0.run.toml"
        hbp = folder / "output/H1.hbp"
        hbp.parent.mkdir()
        if args.passes:
            shutil.copy(args.passes / case / "output/H1.hbp", hbp)
        else:
            with hbp.open("wb") as stream:
                subprocess.run([binary, "write-pass", folder / "p1.run.toml", "1"],
                               stdout=stream, check=True)
        inlet = folder / "inlet.csv"
        with inlet.open("wb") as stream:
            subprocess.run([binary, "pass-boundary", deck], stdout=stream, check=True)
        for mode, flags in [("default", []), ("average", ["--interval-average"])]:
            out = folder / mode
            subprocess.run([binary, "watershed", deck, out, "--threads", "1", *flags], check=True)
            if not report(case, out, inlet):
                premature.append(mode)
    if args.check_onset and premature:
        raise SystemExit(f"unexpected midnight sediment onset in {premature}")


if __name__ == "__main__":
    main()

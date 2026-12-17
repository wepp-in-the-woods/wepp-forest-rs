"""Save full histories and report winter timing. Run from the repository root."""

import argparse
import csv
import json
import math
import subprocess
from pathlib import Path

examples = Path("examples/run-files").resolve()
weather = (examples / "p1.cli").read_text().splitlines()
template = (examples / "p1.run.toml").read_text().replace(
    "../delicate-game", str(examples.parent / "delicate-game")
)


def generate(root, temperatures, *, pack=False, storm=(3, 3), timed=False):
    # RST = -1 C lets both sides of the phase switch stay below the melt gate.
    deck = template.replace("rst = 0.0", "rst = -1.0")
    forcing = {24: storm}
    if pack:
        forcing[23] = (2, 1)
    if timed:
        forcing.clear()
        deck += """
[[inputs.rain_events]]
start_day = 24
start_s = 82800
duration_s = 7200
depth_mm = 0.16
"""
    climate = weather[:15]
    for day, row in enumerate(weather[15:], 1):
        date = " ".join(row.split()[:3])
        mm, hours = forcing.get(day, (0, 0))
        shape = "0.5 1" if mm else "0 0"
        if 23 <= day <= 25:
            temp = (-2, *temperatures)[day - 23]
            air = f"{temp} {temp} 0 0 0 {temp}"
        else:
            air = "11 1 180 0 0 1"
        climate.append(f"{date} {mm} {hours} {shape} {air}")
    (root / "p1.cli").write_text("\n".join(climate) + "\n")
    path = root / "p1.run.toml"
    path.write_text(deck)
    return path


def run(binary, root, name, temperatures, verify=False, **options):
    folder = root / name
    folder.mkdir()
    path = generate(folder, temperatures, **options)
    liquid = {}
    for day in (24, 25):
        result = subprocess.run(
            [binary, "run", path, "--trace", "1", str(day)], capture_output=True, text=True
        )
        (folder / f"day{day}.log").write_text(result.stderr)
        if result.returncode:
            reason = "timed rain requires snow-free weather on simulation day 24"
            if options.get("timed") and reason in result.stderr:
                print(name, reason)
                return None
            raise RuntimeError(result.stderr)
        if day == 24:
            (folder / "daily.csv").write_text(result.stdout)
            rows = list(csv.DictReader(result.stdout.splitlines()))
            if len(rows) != 365:
                raise ValueError(f"{name} has {len(rows)} OFE-days")
        elif result.stdout != (folder / "daily.csv").read_text():
            raise ValueError(f"{name} output depends on trace date")
        if verify:
            row = rows[day - 1]
            pending = sum(float(line.split("pending_winter_m=")[1].split()[0]) * 1000
                          for line in result.stderr.splitlines()
                          if "pending_winter_m=" in line)
            if options.get("timed"):
                pending = float(result.stderr.split("pending_rain_m=")[1].split()[0]) * 1000
            if day == 24:
                source = 0.16 if options.get("timed") else options.get("storm", (3, 3))[0]
                opening = 0
            else:
                source = 0
            p = float(row["precipitation_mm"])
            omitted = float(result.stderr.split("winter_omitted_m=")[1].split()[0]) * 1000
            phase = (float(rows[day - 2]["snow_water_mm"]) + p - omitted
                     - float(row["snow_water_mm"]) - float(row["liquid_input_mm"]))
            assert abs(phase) <= 96 * 2**-23 * (p + float(rows[day - 2]["snow_water_mm"]))
            assert abs(source + opening - pending - p) <= 6 * 2**-23 * (source + opening)
            assert pending == 0 or day == 24
            opening = pending
        prefix = "hourly_liquid_m="
        traces = [
            json.loads(line.removeprefix(prefix))
            for line in result.stderr.splitlines()
            if line.startswith(prefix)
        ]
        if len(traces) != 1 or len(traces[0]) != 24:
            raise ValueError(f"{name} day {day} needs one 24-hour trace")
        for slot, depth in enumerate(traces[0], 1):
            if depth:
                liquid[day, slot] = depth * 1000
    stocks = [float(rows[j - 1]["snow_water_mm"]) for j in (23, 24, 25)]
    print(f"{name}: SWE 23/24/25 {stocks}, liquid (day, slot) {liquid}")
    return stocks, liquid


def mismatch(actual, expected):
    stocks, liquid = actual
    target, wet = expected
    # Allow four rounded arithmetic operations per hour for two days of
    # cold settling, plus conversion to mm and CSV rounding. Check slots exactly.
    relative = (4 * 48 + 2) * 2**-23
    if liquid.keys() != wet.keys():
        return True
    pairs = list(zip(stocks, target))
    pairs.extend((liquid[k], wet[k]) for k in wet)
    return any(not math.isclose(a, b, rel_tol=relative) for a, b in pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=Path("target/release/wepp-forest-rs"))
    parser.add_argument("--verify", action="store_true", help="require corrected generated storms")
    args = parser.parse_args()
    root = args.output.resolve()
    root.mkdir()
    binary = args.binary.resolve()
    print("All depths in mm, one-based slots")
    failures = []

    def check(name, temperatures, stocks, liquid, **options):
        result = run(binary, root, name, temperatures, args.verify, **options)
        if mismatch(result, (stocks, liquid)):
            failures.append(name)

    last_two = {(24, 23): 1, (24, 24): 1}
    for surface, opening in [("bare", 0), ("pack", 2)]:
        check(f"{surface}-cooling", (-0.5, -2), [opening, opening, opening + 1],
              last_two, pack=bool(opening))
        check(f"{surface}-warming", (-2, -0.5), [opening, opening + 2, opening + 2],
              {(25, 1): 1}, pack=bool(opening))
    check("exact-end", (-0.5, -2), [0, 0, 0], last_two, storm=(2, 2))
    check("trace-single", (-2, -2), [0, 0.16, 0.16], {}, storm=(0.16, 1))
    check("trace-crossing", (-2, -2), [0, 0.08, 0.16], {}, storm=(0.16, 4))
    if args.verify:
        check("warm-dry", (-0.5, 3), [0, 0, 0], {**last_two, (25, 1): 1})
        check("trace-equal", (-2, -2), [0, 0, 0], {}, storm=(0.1, 4))
    timed = run(binary, root, "timed", (-2, -2), args.verify, timed=True)
    if timed is None or mismatch(timed, ([0, 0.08, 0.16], {})):
        failures.append("timed")
    control = Path("tests/fixtures/run-files/mccall.run.toml")
    with (root / "mccall.csv").open("w") as output:
        subprocess.run([binary, "run", control], stdout=output, check=True)
    if failures:
        print("Storms differing from overlap:", ", ".join(failures))
        if args.verify:
            raise SystemExit(1)


if __name__ == "__main__":
    main()

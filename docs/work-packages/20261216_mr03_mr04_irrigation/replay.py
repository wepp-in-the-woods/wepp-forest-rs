"""Stage P2 irrigation controls and retain full histories. Run from the repo root."""

import argparse
import csv
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ARCHIVE = Path("diagnostics/hillslopes/management/release_audit")
TRIALS = {
    "furrow-early": ("furrow", "0.003 0 3600"),
    "furrow-late": ("furrow", "0.003 82800 86400"),
    "sprinkler-long": ("sprinkler", "0.0000001 0.020 1"),
}


def real(token):
    # Recover each binary32 value from the solver's round-trip trace.
    return struct.unpack("f", struct.pack("f", float(token)))[0]


def overlap(trace):
    event = trace.split("Event { applied: ", 1)[1].split(" }", 1)[0]
    fields = dict(item.split(": ") for item in event.split(", outline:")[0].split(", ")[1:])
    start, duration, depth = (real(fields[k]) for k in ("arrival", "duration", "runoff"))
    today = depth * min(duration, max(0, 86400 - start)) / duration
    print(f"  uniform tail from {start:.6f} s for {duration:.6f} s,"
          f" D {1000*today:.6f} mm, D+1 {1000*(depth-today):.6f} mm")


def replay(binary, output, name, daily):
    root = output / name
    if name in TRIALS:
        system, supply = TRIALS[name]
        shutil.copytree(ARCHIVE / f"{system}-fixed", root)
        header = "1 2 2\n1 150 1\n1" if system == "furrow" else "1 1 2\n1 150 1"
        (root / f"{system}.fix").write_text(f"95.7\n{header}\n{supply}\n1 0 0\n")
    else:
        shutil.copytree(ARCHIVE / name, root)
    subprocess.run([sys.executable, "tools/convert_run.py", root / "p2.run"],
                   stdout=subprocess.DEVNULL, check=True)
    deck = root / "p2.run.toml"
    if daily:
        deck.write_text(deck.read_text().replace('water_balance = "hourly"', 'water_balance = "daily"'))
    command = [binary, "run", deck]
    result = subprocess.run(command, capture_output=True)
    (root / "daily.csv").write_bytes(result.stdout)
    (root / "stderr.txt").write_bytes(result.stderr)
    result.check_returncode()
    rows = list(csv.DictReader(result.stdout.decode().splitlines()))
    assert [(r["ofe"], r["simulation_year"], int(r["julian_day"])) for r in rows] == [
        ("1", "1", d) for d in range(1, 366)
    ]
    print(name, "year", *(f"{key}={sum(float(r[key]) for r in rows):.9f}"
                          for key in ("irrigation_mm", "runoff_mm", "sed_leave_kg_m")))
    if name not in TRIALS:
        return
    for day in (150, 151, 152):
        row = rows[day - 1]
        print(" ", day, "applied mm", row["irrigation_mm"], "tail mm",
              row.get("irrigation_runoff_mm", "n/a"), "sediment kg/m", row["sed_leave_kg_m"])
        traced = subprocess.run([*command, "--trace", "1", str(day)], capture_output=True, check=True)
        assert traced.stdout == result.stdout
        (root / f"day-{day}.txt").write_bytes(traced.stderr)
        if day == 150 and name.startswith("furrow-"):
            overlap(traced.stderr.decode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for decks, daily CSVs and traces")
    parser.add_argument("--binary", type=Path, default=Path("target/release/wepp-forest-rs"))
    parser.add_argument("--daily", action="store_true")
    args = parser.parse_args()
    args.output.mkdir()
    for system in ("furrow", "sprinkler"):
        for schedule in ("fixed", "depletion", "both"):
            replay(args.binary, args.output, f"{system}-{schedule}", args.daily)
    for trial in TRIALS:
        replay(args.binary, args.output, trial, args.daily)

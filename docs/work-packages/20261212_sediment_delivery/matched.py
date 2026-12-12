"""Run the two instrumented executables in a fresh agricultural scratch tree."""
import ast
import csv
from pathlib import Path
import shutil
import subprocess

results = []
for source in sorted(Path("ag").iterdir()):
    case = Path("cases") / source.name
    runs = case / "runs"
    shutil.copytree(source / "runs", runs)
    (case / "output").mkdir()
    with (runs / "p2.run").open() as deck:
        log = subprocess.check_output([Path("for/src/wepp_hill").resolve()],
                                      stdin=deck, cwd=runs, text=True)
    reference = {}
    for line in log.splitlines():
        fields = line.split()
        if fields[:1] == ["EX"]:
            date = tuple(map(int, fields[1:3]))
            assert date not in reference
            reference[date] = list(map(float, fields[3:]))
    if not reference:
        continue
    with (runs / "export.txt").open("w") as inputs:
        for date, (depth, duration, *_) in reference.items():
            print(*date, depth, duration, file=inputs)
    trial = subprocess.run([Path("rs/target/release/wepp-forest-rs").resolve(), "run", "p2.run"],
                           cwd=runs, capture_output=True, check=True)
    # The diagnostic solve must leave the regular history untouched.
    assert trial.stdout == (source / "daily.csv").read_bytes()
    for line in trial.stderr.decode().splitlines():
        if not line.startswith("MATCH "):
            continue
        _, year, day, mass, shares = line.split(maxsplit=4)
        depth, duration, native, *expected = reference.pop((int(year), int(day)))
        actual = ast.literal_eval(shares)
        error = max(abs(x-y) for x, y in zip(expected, actual, strict=True))
        results.append((source.name, year, day, depth, duration, native, float(mass), error))
    assert not reference
assert len(results) == 10
with Path("matched.csv").open("w", newline="") as output:
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["schedule", "year", "day", "runoff_m", "duration_s",
                     "forest_kg_m", "rust_kg_m", "max_fraction_error"])
    writer.writerows(results)
print("Maximum mass difference (kg/m)", max(abs(r[6]-r[5]) for r in results))
print("Maximum class fraction difference", max(r[7] for r in results))
assert all(abs(r[6]-r[5]) < 1e-7 and r[7] < 1e-6 for r in results)

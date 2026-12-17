"""Diagnose the optional agricultural parity test on its 25 paired P2 decks."""
import csv
import math
import subprocess
import sys
import tempfile
from pathlib import Path


def read_rows(binary, *args):
    return csv.DictReader(subprocess.check_output([binary, *args], text=True).splitlines())


def compare(root, reader, binary):
    # Every schedule uses the same single plane. Check the archived slope
    # before converting mm and kg/m independently of the pass writer.
    volumes = []
    sediment = []
    mismatches = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "H2.hbp"
        for case in sorted(root.iterdir()):
            if case.name == "future":
                continue
            slope = (case / "runs/p2.slp").read_text().splitlines()
            width = float(slope[2].split()[1])
            length = float(slope[3].split()[1])
            assert (int(slope[1]), width, length) == (1, 894, 135.9)
            native = {}
            for line in (case / "output/H2.hbp").read_text().splitlines():
                parts = line.split()
                if parts and parts[0] == "EVENT":
                    key = int(parts[1]), int(parts[2])
                    assert key not in native
                    water = float(parts[7])
                    native[key] = water, water * sum(map(float, parts[15:20]))

            deck = case / "runs/p2.run.toml"
            path.write_bytes(subprocess.check_output([binary, "write-pass", deck, "2"]))
            records = {}
            for row in read_rows(reader, path, "2"):
                key = int(row["year"]), int(row["julian"])
                assert key not in records
                water = float(row["runvol"])
                classes = [float(row[f"sedcon_{i}"]) for i in range(1, 6)]
                assert min(classes) >= 0
                records[key] = water, water * sum(classes)
            for row in read_rows(binary, "run", deck):
                key = int(row["simulation_year"]), int(row["julian_day"])
                date = (case.name, *key)
                v, s = records.pop(key)
                f, g = native.pop(key, (0., 0.))
                volumes.append((date, f, v))
                sediment.append((date, g, s))
                # As in MR-03's inlet check, allow the f32 area and depth
                # products and one HBP volume quantum on readback.
                for amount, expected in [(v, float(row["runoff_mm"]) * width * length / 1000),
                                         (s, float(row["sed_leave_kg_m"]) * width)]:
                    if not math.isclose(amount, expected, rel_tol=8*2**-23, abs_tol=1e-9):
                        mismatches.append((date, amount, expected))
            assert not native
            assert all(day == 366 and pair == (0., 0.) for (_, day), pair in records.items())
    assert len(volumes) == 19349
    print(binary, len(volumes), "dates")
    for label, pairs in [("water m3", volumes), ("sediment kg", sediment)]:
        print(label, "native / Rust / shared positive dates",
              sum(a > 0 for _, a, b in pairs), sum(b > 0 for _, a, b in pairs),
              sum(a > 0 and b > 0 for _, a, b in pairs))
        print("first unpaired", next((p for p in pairs if bool(p[1]) != bool(p[2])), None))
        print("largest", max(pairs, key=lambda p: abs(p[1] - p[2])))
        print("totals", math.fsum(a for _, a, b in pairs), math.fsum(b for _, a, b in pairs))
    print("daily vs HBP discrepancies", len(mismatches), mismatches[:1])
    return mismatches


if __name__ == "__main__":
    paired, decoder, *references, current = sys.argv[1:]
    for model in references:
        compare(Path(paired), decoder, model)
    if compare(Path(paired), decoder, current):
        sys.exit("current agricultural pass disagrees with daily exports")

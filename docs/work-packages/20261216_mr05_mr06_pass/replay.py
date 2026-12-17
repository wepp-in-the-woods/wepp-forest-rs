"""Compare terminal OFE fluxes with parsed hourly HBP deliveries from the repo root."""

import argparse
import csv
import math
import shutil
import subprocess
from pathlib import Path

EXAMPLES = Path("examples/run-files").resolve()
FIXTURES = Path("tests/fixtures/run-files")
# The three decks have no tiles. pass-boundary combines tile and lateral flow.
# Geometry is the last OFE's width and length in metres, from each slope file.
CASES = [
    ("mccall", FIXTURES / "mccall.run.toml", 1, 1, 3652, 798.0769333333334, 300.0),
    ("road", FIXTURES / "road.run.toml", 3, 2000, 5844, 43.1052293811319, 39.62),
    ("grand-lake", EXAMPLES / "p1.run.toml", 1, 1, 365, 372.4, 248.9),
]


def storm(folder, deck):
    # Vary just the first day's precipitation. Keep the rest of the year intact.
    climate = (EXAMPLES / "p1.cli").read_text().splitlines()
    first = climate[15].split()
    if first[:4] != ["1", "1", "1", "80.0"]:
        raise ValueError("Grand Lake baseline changed")
    first[3] = "30.0"
    climate[15] = " ".join(first)
    (folder / "p1.cli").write_text("\n".join(climate) + "\n")
    path = folder / deck.name
    path.write_text(deck.read_text().replace("../delicate-game", str(EXAMPLES.parent / "delicate-game")))
    return path


def replay(binary, folder, deck):
    for name in ("pw0.run.toml", "pw0.str"):
        shutil.copy(EXAMPLES / name, folder)
    (folder / "output").mkdir()
    for file, cmd in [
        ("daily.csv", ["run", deck]),
        ("boundary.csv", ["run", deck, "--output", "boundary"]),
        ("output/H1.hbp", ["write-pass", deck, "1"]),
        ("read.csv", ["pass-boundary", folder / "pw0.run.toml"]),
    ]:
        with (folder / file).open("wb") as output, (folder / "run.log").open("ab") as log:
            subprocess.run([binary, *cmd], stdout=output, stderr=log, check=True)


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def compare(folder, ofe, start, days, width, length):
    all_rows = rows(folder / "daily.csv")
    daily = [d for d in all_rows if int(d["ofe"]) == ofe]
    if len(daily) != days or len(all_rows) != days * ofe:
        raise ValueError(f"unexpected history length in {folder}")
    received = rows(folder / "read.csv")
    boundary = rows(folder / "boundary.csv")
    pairs = {k: [] for k in ("surface_m3", "sediment_kg", "lateral_m3", "baseflow_m3")}
    for d, b, r in zip(daily, boundary, received, strict=True):
        date = (start + int(d["simulation_year"]) - 1, int(d["julian_day"]))
        if any(date != (int(v["year"]), int(v["day"])) for v in (b, r)):
            raise ValueError(f"misaligned dates at {date}")
        if r["hill"] != "1" or r["element"] != "2" or "tile_m3" in b:
            raise ValueError("expected one inlet and no tile drainage")
        # Baseflow checks serialization only. It is absent from the OFE daily CSV.
        source = {
            "surface_m3": float(d["qofe_mm"]) * length * width / 1000,
            "sediment_kg": float(d["sed_leave_kg_m"]) * width,
            "lateral_m3": float(d["lateral_flow_mm"]) * length * width / 1000,
            "baseflow_m3": float(b["baseflow_m3"]),
        }
        for field, value in source.items():
            pairs[field].append((f"{date[0]}/{date[1]}", value, float(r[field])))
    errors = 0
    for field, data in pairs.items():
        # Depth conversion, length and width products and CSV round trips use
        # binary32. HBP rounds volumes to 1e-9 m³. Concentrations use f64.
        failures = []
        for index, (day, src, dst) in enumerate(data):
            reported = float(boundary[index][field])
            if not math.isfinite(src + dst + reported) or min(src, dst, reported) < 0:
                raise ValueError((day, field, src, dst))
            if field == "sediment_kg":
                # Bound class mass error from quantizing the day's surface volume.
                volume = float(boundary[index]["surface_m3"])
                quantum = 0.5e-9 * src / volume if volume else 0.
            else:
                quantum = 0.5e-9
            tolerance = 8 * 2**-23 * max(src, dst, reported) + quantum
            if max(abs(src - dst), abs(reported - dst), abs(src - reported)) > tolerance:
                failures.append((day, src, reported, dst))
        errors += len(failures)
        worst = max(data, key=lambda x: abs(x[1] - x[2]))
        print(folder.name, field, "mismatches", len(failures), "first", failures[:1],
              "largest", worst, "totals", math.fsum(v[1] for v in data), math.fsum(v[2] for v in data))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=Path("target/release/wepp-forest-rs"))
    parser.add_argument("--verify", action="store_true", help="fail on unresolved transfer differences")
    args = parser.parse_args()
    args.output.mkdir()
    errors = 0
    print("First mismatch (date, source, boundary, read), largest (date, source, read)")
    for name, deck, *geometry in CASES:
        folder = args.output / name
        folder.mkdir()
        if name == "grand-lake":
            deck = storm(folder, deck)
        replay(args.binary.resolve(), folder, deck)
        errors += compare(folder, *geometry)
    if args.verify and errors:
        raise SystemExit(f"{errors} transfer differences")


if __name__ == "__main__":
    main()

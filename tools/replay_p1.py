"""Run the pinned WEPP hillslope beside Rust and compare daily precipitation."""
import argparse
import csv
from datetime import date
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PIN = "b96bfced25b7388e930100693f5549df93375a99"
FIXTURE = "tests/fixtures/delicate_game_pw0/runs"
BINARY = "wepp_261207_hill"


def stage_executable(source, destination):
    """Keep every producer and consumer lane on a single executable build."""
    shutil.copyfile(source, destination)
    destination.chmod(0o555)
    return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path, help="local wepp-forest Git repository")
    parser.add_argument("destination", type=Path, help="new directory for both outputs")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    runs = dest / "runs"
    runs.mkdir()
    (dest / "output").mkdir()

    def extract(path, target):
        with target.open("wb") as out:
            subprocess.run(["git", "-C", args.forest, "show", f"{PIN}:{path}"],
                           stdout=out, check=True)

    for path in (ROOT / "examples/delicate-game").glob("p1.*"):
        shutil.copy(path, runs)
    for name in "p1.run chan.inp chntyp.txt gwcoeff.txt pmetpara.txt snow.txt wepp_ui.txt".split():
        extract(f"{FIXTURE}/{name}", runs / name)
    binary = dest / BINARY
    extract(f"release/{BINARY}", binary)
    binary.chmod(0o755)
    with (runs / "p1.run").open() as deck, (dest / "legacy.log").open("w") as log:
        subprocess.run([binary], stdin=deck, stdout=log, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    if "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in (dest / "legacy.log").read_text():
        raise SystemExit(f"Legacy run incomplete. See {dest / 'legacy.log'}")

    forcing = dest / "forcing.csv"
    with forcing.open("w") as out:
        subprocess.run(["cargo", "run", "--locked", "--release", "--quiet", "--",
                        "forcing", runs / "p1.cli"], cwd=ROOT, stdout=out, check=True)
    water = (dest / "output/H1.wat.dat").read_text().splitlines()
    rows = [line.split() for line in water if line.split()[:1] == ["1"]]
    if len(rows) != 1095:
        raise SystemExit(f"Expected 1095 P1 water-balance rows, found {len(rows)}")
    max_error = 0
    with forcing.open() as source:
        for raw, rust in zip(rows, csv.DictReader(source), strict=True):
            day = date(int(rust["year"]), int(rust["month"]), int(rust["day"]))
            if (int(raw[2]), int(raw[1])) != (day.year, day.timetuple().tm_yday):
                raise SystemExit(f"Calendar mismatch on {day}")
            error = abs(float(raw[3]) - float(rust["precip_m"]) * 1000)
            max_error = max(max_error, error)
            if not error <= 0.005001:  # WAT writes P to 0.01 mm.
                raise SystemExit(f"Precipitation differs on {day} by {error:g} mm")
    print(f"{len(rows)} dates matched. Maximum precipitation difference {max_error:.3g} mm.")


if __name__ == "__main__":
    main()

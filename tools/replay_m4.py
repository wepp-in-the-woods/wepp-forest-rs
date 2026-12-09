"""Rebuild both three-hill references and compare physical daily pass fluxes."""
import argparse
import csv
import os
from pathlib import Path
import re
import subprocess

from replay_p1 import ROOT, PIN, FIXTURE, BINARY


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    git = ["git", "-C", args.forest.resolve()]

    def extract(source, target):
        with target.open("wb") as output:
            subprocess.run([*git, "show", f"{PIN}:{source}"], stdout=output, check=True)

    rust = ROOT / "target/release/wepp-forest-rs"
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=ROOT, check=True)
    for name in (BINARY, BINARY.removesuffix("_hill")):
        extract(f"release/{name}", dest/name)
        (dest/name).chmod(0o755)
    template = "tests/fixtures/hbp_three_hills_channel"
    names = subprocess.check_output([*git, "ls-tree", "--name-only", f"{PIN}:{template}"], text=True).splitlines()
    env = {key: value for key, value in os.environ.items()
           if key not in ("WEPP_WQ_CONFIG", "WEPP_WQ_BUDGET_FILE")}
    for case, slot3 in [("baseline", 3), ("sediment", 23)]:
        work = dest/case
        runs = work/"runs"
        runs.mkdir(parents=True)
        (work/"output").mkdir()
        for name in names:
            extract(f"{template}/{name}", runs/name)
        for name in ("wepp_ui.txt", "pmetpara.txt", "gwcoeff.txt", "snow.txt", "chan.inp", "chntyp.txt"):
            extract(f"{FIXTURE}/{name}", runs/name)
        extract(f"{FIXTURE}/p1.cli", runs/"pw0.cli")
        (runs/"chan.inp").write_text("3 600\n0\n1\n4\n")

        def simulate(deck, binary, kind):
            with (runs/deck).open() as control, (work/f"{deck}.log").open("w") as log:
                subprocess.run([dest/binary], cwd=runs, env=env, stdin=control, stdout=log,
                               stderr=subprocess.STDOUT, check=True, timeout=90)
            if f"COMPLETED {kind} SIMULATION SUCCESSFULLY" not in (work/f"{deck}.log").read_text():
                raise RuntimeError(f"{case}/{deck} incomplete")

        actual = {}
        for hill, source in enumerate([1, 2, slot3], 1):
            deck = runs/f"p{hill}.run"
            extract(f"{FIXTURE}/{deck.name}", deck)
            deck.write_text(deck.read_text().replace(".pass.dat", ".hbp"))
            for ext in ("man", "cli", "sol", "slp"):
                extract(f"{FIXTURE}/p{source}.{ext}", runs/f"p{hill}.{ext}")
            simulate(deck.name, BINARY, "HILLSLOPE")
            csvpath = work/f"rust-H{hill}.csv"
            with csvpath.open("w") as stream:
                subprocess.run([rust, "run", deck, "--output", "boundary"], stdout=stream, check=True)
            with csvpath.open() as stream:
                for row in csv.DictReader(stream):
                    actual[int(row["year"]), int(row["day"]), hill] = row
        simulate("pw0.run", BINARY.removesuffix("_hill"), "WATERSHED")
        with (work/"pass.csv").open("w") as stream:
            subprocess.run([rust, "pass-boundary", runs/"pw0.run"], stdout=stream, check=True)
        with (work/"pass.csv").open() as stream:
            reference = {(int(row["year"]), int(row["day"]), int(row["hill"])): row
                         for row in csv.DictReader(stream)}
        if actual.keys() != reference.keys() or len(reference) != 3*1095:
            raise ValueError(f"{case} mismatched physical hill/day keys")
        print(case)
        if slot3 == 23:
            key = (3, 153, 3)
            for label, records in [("Rust", actual), ("Forest HBP", reference)]:
                mass = float(records[key]["sediment_kg"])
                if abs(mass - 1102.57) > 0.25:
                    raise ValueError(f"{label} H3 day 153 delivered {mass} kg")
                print(label, "year 3/day 153 H3 sediment kg", mass)
            outlet = next(line.split() for line in (work/"output/ebe_pw0.txt").read_text().splitlines()
                          if line.split()[:3] == ["2", "6", "3"])
            print("Forest outlet sediment kg", outlet[6])
        for field in ("surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg"):
            errors = {key: abs(float(actual[key][field]) - float(row[field])) for key, row in reference.items()}
            first = next((key for key in sorted(errors) if errors[key] > 0.001), None)
            largest = max(errors, key=errors.get)
            print(field, "max abs", errors[largest], largest, "first >0.001", first,
                  (actual[first][field], reference[first][field]) if first else "")
        samples = [line.split() for line in (runs/"chan.out").read_text().splitlines()
                   if re.match(r"^\s*\d+\s", line)]
        peak = max(samples, key=lambda row: float(row[5]))
        print("Forest hydrograph rows", len(samples), "peak (year/day/element/channel/time/Q)", peak)
        loss = (work/"output/loss_pw0.txt").read_text()
        for label in ("Avg. Ann. sediment discharge", "Avg. Ann. water discharge", "Total contributing area"):
            print(next(line for line in reversed(loss.splitlines()) if line.startswith(label)))
        channel = [line.split() for line in (runs/"chanwb.out").read_text().splitlines()
                   if re.match(r"^\s*\d+\s", line)]
        runon = [line.split() for line in (work/"output/chnwb.txt").read_text().splitlines()
                 if re.match(r"^\s*1\s", line)]
        if len(channel) != 1095 or len(runon) != 1095:
            raise ValueError("incomplete Forest daily output")
        for label, records in [("Forest HBP", reference), ("Rust", actual)]:
            errors = {}
            for row in runon:
                year, day = int(row[2]), int(row[1])
                volume = sum(float(records[year, day, hill][field])
                             for hill in (2, 3, 1)
                             for field in ("surface_m3", "lateral_m3", "baseflow_m3"))
                measured = float(row[10]) * float(row[21]) / 1000
                errors[year, day] = abs(volume - measured)
            worst = max(errors, key=errors.get)
            print(label, "upstream runon max abs m3", errors[worst], worst)
        peaks = [max((row for row in runon if int(row[2]) == year), key=lambda row: float(row[10]))
                 for year in (1, 2, 3)]
        print("Forest integrated daily outlet m3", sum(float(row[5]) for row in channel),
              "day 2 outlet/storage m3", channel[1][5:7], "runon peak days", [row[1] for row in peaks])


if __name__ == "__main__":
    main()

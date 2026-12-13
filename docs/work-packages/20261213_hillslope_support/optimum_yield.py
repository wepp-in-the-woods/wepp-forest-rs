"""Compare full P2 seasons, including delivered mass and actual harvest."""
import argparse
import csv
import re
import subprocess
from pathlib import Path
import zipfile

from replay import REPO, ROOT, HERE, execute, compare
from contour_window import native

CASES = {"control": "control", "barley": "yield", "double": "yield", "auto": "yield",
         "dry": "yield", "storm": "yield", "sprinkler": "sprinkler-fixed", "wheat": "yield", "alfalfa": "yield"}
ALTERNATES = {"wheat": "winter wheat, continuous,no till.man",
              "alfalfa": "alfalfa with cuttings.man"}
RUST = REPO / "target/release/wepp-forest-rs"


def prepare(case, deck):
    path = deck.with_suffix(".man")
    if case == "dry":
        soil = deck.with_suffix(".sol")
        text = soil.read_text()
        assert text.count("0.75\t 5282180.0") == 1
        soil.write_text(text.replace("0.75\t 5282180.0", "0.05\t 5282180.0"))
    if case == "storm":
        climate = deck.with_suffix(".cli")
        lines = climate.read_text().splitlines()
        day = 150
        assert lines[14+day].split()[:3] == ["30", "5", "1"]
        lines[14+day] = "30 5 1 100.0 0.5 0.5 3.0 25.0 14.0 500. 2.0 120. 10."
        climate.write_text("\n".join(lines) + "\n")
    if case in ALTERNATES:
        archive = HERE.parent / "20261211_agricultural_management/inputs.zip"
        with zipfile.ZipFile(archive) as z:
            text = z.read("Agriculture/" + ALTERNATES[case]).decode()
        if case == "alfalfa":
            # Plant type 2 supplies the first year's three cuts.
            old = "0.50000 6.00000 0.00000"
            assert text.count(old) == 2
            a, b = text.rsplit(old, 1)
            path.write_text(a + "0.50000 6.00000 0.50000" + b)
            return
        path.write_text(text)
    changes = {"double": ("5.00000 0.30000", "5.00000 0.60000"),
               "auto": ("1700.00000", "0.00000"),
               "sprinkler": ("5.00000 0.00000", "5.00000 0.30000"),
               "wheat": ("5.00000 0.00000", "5.00000 0.30000")}
    if case in changes:
        old, new = changes[case]
        text = path.read_text()
        assert text.count(old) == 1
        path.write_text(text.replace(old, new))


def harvest(folder, case):
    with (folder / "rust/harvest.csv").open("w") as out:
        subprocess.run([RUST, "run", "p2.run", "--output", "harvest"],
                       cwd=folder / "rust/runs", stdout=out, check=True)
    with (folder / "rust/harvest.csv").open() as stream:
        events = list(csv.DictReader(stream))
    text = (folder / "forest/output/yield.txt").read_text()
    observed = re.findall(r"Crop Type #\s*(\d+) Date =\s*(\d+) OFE #\s*(\d+)\s+yield=\s*([\d.]+)", text)
    assert len(events) == len(observed) == (3 if case == "alfalfa" else 1)
    for r, (crop, day, ofe, mass) in zip(events, observed):
        assert (crop, day, ofe, "1") == (r["crop_type"], r["julian_day"], r["ofe"], r["simulation_year"])
        assert abs(float(r["harvested_kg_m2"]) - float(mass)) <= 0.0005, (case, r, mass)
        yield [case, ofe, 1, day, crop, r["operation"], float(r["harvested_kg_m2"]), float(mass)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True)
    with (ROOT / "inventory.csv").open() as f:
        inventory = {r["run"]: r for r in csv.DictReader(f)}
    with (work / "daily.csv").open("w", newline="") as daily, (work / "harvest.csv").open("w", newline="") as events:
        metrics = csv.writer(daily, lineterminator="\n")
        writer = csv.writer(events, lineterminator="\n")
        metrics.writerow("case field rows ofe year day rust forest max_abs rust_sum forest_sum".split())
        writer.writerow("case ofe year day type operation rust_kg_m2 forest_kg_m2".split())
        for case, source in CASES.items():
            row = inventory[f"management/release_audit/{source}/p2.run"]
            folder = work / case
            for model, binary in [("forest", args.forest.resolve()), ("rust", RUST)]:
                status = execute(folder / model, row, binary, "", model == "forest",
                                 prepare=lambda deck: prepare(case, deck))
                if status != "ok":
                    raise RuntimeError(f"{case} {model}: {status}")
            writer.writerows(harvest(folder, case))
            for name, index in (("runoff_mm", 5), ("soil_water_total_mm", 20)):
                metrics.writerow([case, name, *compare(folder, row, name, index)])
            b = native(folder / "forest/output")
            with (folder / "rust/daily.csv").open() as f:
                a = {(int(r["ofe"]), int(r["simulation_year"]), int(r["julian_day"])):
                     float(r["sed_leave_kg_m"]) for r in csv.DictReader(f)}
            assert a.keys() == b.keys() == {(1, 1, day) for day in range(1, 366)}
            k = max(a, key=lambda k: abs(a[k]-b[k][2]))
            metrics.writerow([case, "sed_leave_kg_m", len(a), *k, a[k], b[k][2],
                              abs(a[k]-b[k][2]), sum(a.values()), sum(v[2] for v in b.values())])


if __name__ == "__main__":
    main()

"""Compare sprinkler application, storage and flux histories with corrected native Forest."""
import argparse
import csv
import math
import subprocess
from pathlib import Path

from replay import REPO, ROOT, compare, execute

CASES = ["control", "sprinkler-fixed", "sprinkler-depletion", "sprinkler-both"]
# Same date and climate. High application rates exercise runoff and erosion.
VARIANTS = {"fast": "0.00005 0.05 1", "half": "0.00005 0.05 0.5",
            "pass": "0.00005 0.1 1", "long": "0.0000008 0.025 1"}
FIELDS = {"precipitation_mm": 3, "liquid_input_mm": 4, "runoff_mm": 5,
          "soil_water_total_mm": 20, "deep_percolation_mm": 9, "lateral_flow_mm": 12,
          "irrigation_mm": 18}


def check_export(binary, folder):
    # Give the exported P2 a single receiving channel and slot 1 so that
    # the production pass reader decodes all physical days.
    (folder / "pw0.str").write_text("99.1\n2 1 0 0 0 0 0 0 0 0\n")
    (folder / "pw0.run").write_text(
        "m\nYes\n1\n2\n1\n1\nYes\nH1.hbp\npw0.str\npw0.slp\npw0.chn\npw0.cli\npw0.man\npw0.sol\n0\n1\n0\n"
    )
    for target, args in [
        ("H1.hbp", ["write-pass", "runs/p2.run", "1"]),
        ("boundary.csv", ["run", "runs/p2.run", "--output", "boundary"]),
        ("import.csv", ["pass-boundary", "pw0.run"]),
    ]:
        with (folder / target).open("wb") as stream:
            subprocess.run([binary, *args], cwd=folder, stdout=stream, check=True)
    with (folder / "boundary.csv").open() as before, (folder / "import.csv").open() as after:
        for day, (a, b) in enumerate(zip(csv.DictReader(before), csv.DictReader(after), strict=True), 1):
            assert (a["year"], a["day"]) == (b["year"], b["day"]) == ("1", str(day))
            for field in ("surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg"):
                x, y = float(a[field]), float(b[field])
                if field == "lateral_m3":
                    x += float(a.get("tile_m3", 0))
                assert math.isclose(x, y, rel_tol=1e-6, abs_tol=1e-7), (day, field, x, y)
        assert day == 365


def check_tile(folder):
    # WATBAL owns scheduled irrigation, while precipitation stays meteorological.
    residuals = []
    with (folder / "daily.csv").open() as stream:
        for row in csv.DictReader(stream):
            inputs = ("precipitation", "irrigation", "surface_runon", "subsurface_runon")
            outputs = ("qofe", "lateral_flow", "tile", "transpiration", "evaporation",
                       "deep_percolation", "storage_change", "winter_trace")
            residuals.append(sum(float(row[k + "_mm"]) for k in inputs) -
                             sum(float(row[k + "_mm"]) for k in outputs))
    print(folder.name, "peak absolute and annual water residual (mm)",
          max(map(abs, residuals)), math.fsum(residuals))
    assert max(map(abs, residuals)) < 0.001 and abs(math.fsum(residuals)) < 0.05


def check_day(folder, tag):
    with (folder / "rust/daily.csv").open() as stream:
        daily = {int(r["julian_day"]): r for r in csv.DictReader(stream)}
    r = daily[180]
    if tag in ("sprinkler-fixed", "sprinkler-both", *VARIANTS):
        assert float(r["precipitation_mm"]) == 0.3
        expected = float(VARIANTS[tag].split()[1]) * 1000 if tag in VARIANTS else 25.
        assert math.isclose(float(r["irrigation_mm"]), expected, abs_tol=1e-5)
        assert math.isclose(float(r["liquid_input_mm"]), expected + 0.3, abs_tol=1e-5)
    if tag in ("fast", "half", "pass"):
        lines = (folder / "forest/output/H2.element.dat").read_text().splitlines()
        native, = [v for line in lines if (v := line.split())[:4] == ["1", "29", "6", "1"]]
        for field, index in (("peak_mm_h", 7), ("sed_leave_kg_m", 23)):
            assert abs(float(r[field]) - float(native[index])) < 0.00051
        if tag == "pass":
            lines = (folder / "forest/output/H2.hbp").read_text().splitlines()
            event, = [v for line in lines if (v := line.split())[:3] == ["EVENT", "1", "180"]]
            with (folder / "rust/import.csv").open() as stream:
                row, = [v for v in csv.DictReader(stream) if v["day"] == "180"]
            assert math.isclose(float(row["surface_m3"]), float(event[7]), rel_tol=5e-5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True)
    rust = REPO / "target/release/wepp-forest-rs"
    with (ROOT / "inventory.csv").open() as f:
        inventory = {r["run"]: r for r in csv.DictReader(f)}
    with (work / "sprinkler.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("case field rows ofe year day rust_mm forest_mm max_abs_mm rust_sum forest_sum".split())
        for tag in [*CASES, *VARIANTS, "tile", "daily"]:
            deck = tag if tag in CASES else "sprinkler-fixed"
            row = inventory[f"management/release_audit/{deck}/p2.run"]

            def prepare(run):
                if tag == "daily":
                    (run.parent / "wepp_ui.txt").unlink()
                if tag == "tile":
                    path = run.with_suffix(".man")
                    text = path.read_text().replace("0  # Number of drainage scenarios",
                        "1\nTile\nFree drainage\n-\n-\n1\n0.9 0.02 0.10 10.0")
                    path.write_text(text.replace("0  # drainage scenario", "1  # drainage scenario"))
                if tag in VARIANTS:
                    path = run.parent / "sprinkler.fix"
                    text = path.read_text()
                    assert text.count("0.000005 0.025 1") == 1
                    path.write_text(text.replace("0.000005 0.025 1", VARIANTS[tag]))

            for model, binary in (("rust", rust), ("forest", args.forest.resolve())):
                status = execute(work / tag / model, row, binary, "", model == "forest", prepare)
                if status != "ok":
                    raise RuntimeError(f"{tag} {model} failed with {status}")
            check_export(rust, work / tag / "rust")
            check_day(work / tag, tag)
            fields = FIELDS.copy()
            if tag == "tile":
                fields["tile_mm"] = 17
                check_tile(work / tag / "rust")
            for name, index in fields.items():
                if tag == "control" and name == "irrigation_mm":
                    continue
                result = compare(work / tag, row, name, index)
                if name == "irrigation_mm":
                    assert result[6] <= 0.00501
                writer.writerow([tag, name, *result])


if __name__ == "__main__":
    main()

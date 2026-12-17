"""Compare the original Linux hillslope executables using the 1.0.0 inputs.

Use Python 3.11+ from a Rust repository containing 122577e. Supply the two
executable paths, then a NEW scratch directory. Do not distribute Forest.
"""

import csv
import hashlib
import math
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = "122577e229dd88acdc4f02e86d008949a79e5936"
BETA = "cee7ec692fd4b56a84959326d4c190a6da609ff11050f908a60fbbbaf6268eda"
RUST = "d96050ce4f91fd5269df6bbd4e10a5ca8a4812ab3eef06d1e8f253b7980d49a6"
CASES = {
    "tile-daily": ("tile/daily/p2.run", 1826),
    "tile-hourly": ("tile/hourly/p2.run", 1826),
    "furrow": ("management/release_audit/furrow-depletion/p2.run", 365),
    "mccall": ("cloud/am/amateurish-regimentation/wepp/runs/p25.run", 3652),
    "delicate": ("examples/delicate-game/p1.run", 1095),
}
for density in (50, 100, 200):
    CASES[f"snow-{density}"] = CASES["mccall"]

# Native WAT positions count from zero. P and RM can include different kinds
# of water. Match RM to liquid input only in the non-irrigated snow case.
FIELDS = {
    "runoff_mm": 5,
    "irrigation_mm": 18,
    "tile_mm": 17,
    "liquid_input_mm": 4,
    "snow_water_mm": 15,
}


def compare(out, name, work, number, first_year, count):
    lines = (work / "output" / f"H{number}.wat.dat").read_text().splitlines()
    header = next(
        line.split() for line in lines if line.split()[:3] == ["OFE", "J", "Y"]
    )
    assert header[4:6] == ["RM", "Q"] and "Snow-Water" in header
    assert header.index("Irr") == header.index("Tile") + 1
    rows = [s.split() for s in lines if s.split() and s.split()[0].isdigit()]
    native = {(int(r[0]), int(r[2]), int(r[1])): r for r in rows}
    with (work / "daily.csv").open() as handle:
        daily = list(csv.DictReader(handle))
    rust = {
        (
            int(r["ofe"]),
            first_year - 1 + int(r["simulation_year"]),
            int(r["julian_day"]),
        ): r
        for r in daily
    }
    assert count == len(rows) == len(native) == len(rust) == len(daily)
    assert native.keys() == rust.keys() and {k[0] for k in rust} == {1}
    keys = sorted(native)
    fields = ["runoff_mm"]
    if name.startswith("tile"):
        fields.append("tile_mm")
    if name == "furrow":
        fields.append("irrigation_mm")
    if name == "mccall" or name.startswith("snow-"):
        fields.extend(["liquid_input_mm", "snow_water_mm"])
    for field in fields:
        x = [float(native[k][FIELDS[field]]) for k in keys]
        y = [float(rust[k][field]) for k in keys]
        assert all(map(math.isfinite, x + y))
        peak = max(range(count), key=lambda i: abs(x[i] - y[i]))
        stock = field == "snow_water_mm"
        summary = (lambda s: s[-1]) if stock else math.fsum
        out.writerow(
            [
                name,
                field,
                count,
                "closing" if stock else "sum",
                f"{summary(x):.9f}",
                f"{summary(y):.9f}",
                *keys[peak],
                x[peak],
                y[peak],
                f"{abs(x[peak] - y[peak]):.9f}",
            ]
        )
    return native, rust


def main():
    old, new, scratch = (Path(p).resolve() for p in sys.argv[1:])
    for path, expected in ((old, BETA), (new, RUST)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected executable {path.name}")
    scratch.mkdir()
    archive = subprocess.check_output(
        [
            "git",
            "-C",
            Path(__file__).resolve().parents[4],
            "archive",
            SOURCE,
            "tools/stage_hillslope.py",
            "tools/convert_run.py",
            "diagnostics/hillslopes/inventory.csv",
            "examples/delicate-game",
            *(
                f"diagnostics/hillslopes/{Path(c).parent}"
                for c, _ in CASES.values()
                if not c.startswith("examples/")
            ),
        ]
    )
    subprocess.run(["tar", "-xf", "-", "-C", scratch], input=archive, check=True)
    focus = []
    with (scratch / "pilot.csv").open("w", newline="") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(
            [
                "case",
                "quantity",
                "days",
                "period_basis",
                "beta6_period",
                "rust100_period",
                "ofe",
                "year",
                "julian_day",
                "beta6_on_day",
                "rust100_on_day",
                "largest_daily_absolute_difference",
            ]
        )
        for name, (deck, count) in CASES.items():
            work = scratch / name
            if name == "delicate":
                shutil.copytree(scratch / Path(deck).parent, work / "runs")
                (work / "output").mkdir()
            else:
                subprocess.run(
                    [sys.executable, scratch / "tools/stage_hillslope.py", deck, work],
                    check=True,
                )
            runs = work / "runs"
            if name.startswith("snow-"):
                # Hold the phase threshold and settling density constant.
                density = int(name.split("-")[1])
                (runs / "snow.txt").write_text(f"0.0\n{density}.0\n250.0\n")
            control = runs / Path(deck).name
            first_year = int(
                control.with_suffix(".cli").read_text().splitlines()[4].split()[4]
            )
            with control.open() as inp, (work / "native.log").open("w") as log:
                subprocess.run(
                    [old], cwd=runs, stdin=inp, stdout=log, stderr=log, check=True
                )
            assert (
                "COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
                in (work / "native.log").read_text()
            )
            if name != "delicate":
                subprocess.run(
                    [sys.executable, scratch / "tools/convert_run.py", control],
                    check=True,
                )
            with (work / "daily.csv").open("wb") as daily:
                subprocess.run(
                    [new, "run", Path(str(control) + ".toml")],
                    cwd=runs,
                    stdout=daily,
                    check=True,
                )
            native, rust = compare(
                out, name, work, int(control.stem[1:]), first_year, count
            )
            if name == "mccall" or name.startswith("snow-"):
                k = (1, 1, 1)
                assert float(native[k][3]) == float(rust[k]["precipitation_mm"]) == 5.9
                assert float(native[k][4]) == float(rust[k]["liquid_input_mm"]) == 0
                focus.append(
                    [name, *k, "snow_water_mm", native[k][15], rust[k]["snow_water_mm"]]
                )
                if name == "mccall":
                    for day in (142, 143, 144):
                        k = (1, 4, day)
                        focus.append(
                            [
                                name,
                                *k,
                                "snow_water_mm",
                                native[k][15],
                                rust[k]["snow_water_mm"],
                            ]
                        )
            if name == "furrow":
                for k in sorted(native):
                    if float(native[k][18]) or float(rust[k]["irrigation_mm"]):
                        focus.append(
                            [
                                name,
                                *k,
                                "irrigation_mm",
                                native[k][18],
                                rust[k]["irrigation_mm"],
                            ]
                        )
    with (scratch / "examples.csv").open("w", newline="") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(
            ["case", "ofe", "year", "julian_day", "quantity", "beta6", "rust100"]
        )
        out.writerows(focus)


if __name__ == "__main__":
    main()

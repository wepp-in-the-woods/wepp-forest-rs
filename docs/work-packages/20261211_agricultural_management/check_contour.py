"""Check routing response and field mass/volume using staged agricultural decks."""
import argparse
import csv
import io
import math
import shutil
import subprocess
import tempfile
from pathlib import Path


def run(binary, runs, output):
    result = subprocess.check_output([binary, "run", runs / "p2.run", "--output", output],
                                     text=True)
    return list(csv.DictReader(io.StringIO(result)))


def check(binary, staged):
    plain = staged / "fallow tilled/runs"
    contour = staged / "fallow tilled 0.5% contours/runs"
    down = run(binary, plain, "daily")
    held = run(binary, contour, "daily")
    assert any(a["peak_mm_h"] != b["peak_mm_h"] for a, b in zip(down, held))
    assert any(a["sed_leave_kg_m"] != b["sed_leave_kg_m"] for a, b in zip(down, held))
    with tempfile.TemporaryDirectory(dir=staged) as scratch:
        case = Path(scratch) / "runs"
        shutil.copytree(contour, case)
        man = case / "p2.man"
        original = man.read_text()
        # A ridge lower than the fall across half the furrow cannot hold water.
        assert original.count("0.00500 0.10000 20.00000 1.00000") == 1
        man.write_text(original.replace("0.00500 0.10000", "0.00500 0.00100"))
        assert run(binary, case, "daily") == down

        # A high ridge holds a warm day-one storm. All geometries start from
        # identical soil and cover, with measurable water and sediment export.
        man.write_text(original.replace("0.00500 0.10000", "0.00500 0.30000"))
        climate = case / "p2.cli"
        lines = climate.read_text().splitlines()
        january = next(i for i, line in enumerate(lines) if line.split()[:3] == ["1", "1", "1"])
        lines[january] = "1 1 1 100.0 0.5 0.5 3.0 25.0 14.0 500. 2.0 120. 10."
        climate.write_text("\n".join(lines) + "\n")
        daily = run(binary, case, "daily")
        edges = run(binary, case, "boundary")
        slope = (case / "p2.slp").read_text().splitlines()
        width = float(slope[2].split()[1])
        length = float(slope[3].split()[1])
        assert len(edges) == len(daily) == 365
        exported = 0
        for d, e in zip(daily, edges):
            assert (d["simulation_year"], d["julian_day"]) == (e["year"], e["day"])
            depth = float(d["runoff_mm"]) / 1000
            sediment = float(d["sed_leave_kg_m"])
            if depth >= 0.001:
                assert math.isclose(float(e["surface_m3"]), depth * width * length, rel_tol=3e-7)
                assert math.isclose(float(e["sediment_kg"]), sediment * width, rel_tol=3e-7)
                if sediment > 0:
                    exported += 1
        assert exported > 0
        assert float(daily[0]["sed_leave_kg_m"]) > 0
        # Compare one 20 m strip with a field holding 135.9 / 20 such strips.
        # Day-one runoff depth and peak depend on the shared row geometry.
        # Export per unit field width scales with its number of strips.
        shorter = slope.copy()
        shorter[3] = "3 20.0"
        (case / "p2.slp").write_text("\n".join(shorter) + "\n")
        strip = run(binary, case, "daily")[0]
        for key in ("runoff_mm", "peak_mm_h"):
            assert math.isclose(float(strip[key]), float(daily[0][key]), rel_tol=3e-7)
        assert math.isclose(float(strip["sed_leave_kg_m"]) * length / 20.,
                            float(daily[0]["sed_leave_kg_m"]), rel_tol=3e-7)
        # Doubling the number of identical row strips leaves the per-unit-area
        # storm and per-unit-width export unchanged and doubles the boundary flux.
        meta = slope[2].split()
        meta[1] = str(width * 2)
        slope[2] = " ".join(meta)
        (case / "p2.slp").write_text("\n".join(slope) + "\n")
        double = run(binary, case, "boundary")
        for one, two in zip(edges, double):
            for key in ("surface_m3", "sediment_kg"):
                assert math.isclose(float(two[key]), 2 * float(one[key]), rel_tol=3e-7)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staged", type=Path, help="destination populated by replay.py")
    parser.add_argument("--binary", type=Path,
                        default=Path(__file__).resolve().parents[3] / "target/release/wepp-forest-rs")
    args = parser.parse_args()
    check(args.binary.resolve(), args.staged.resolve())
    print("Contour geometry, controlled comparison and field export checks passed.")

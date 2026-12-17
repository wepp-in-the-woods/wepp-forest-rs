"""Run from the repository root with the retained five-history directory."""
import csv
import io
import subprocess
import sys
import tempfile
from pathlib import Path

revision = "9cff319aee7db3b7778d77e449ff00563c12fb1e"
root = Path(sys.argv[1]).resolve()
decks = {
    "McCall": "tests/fixtures/run-files/mccall.run.toml",
    "McMinnville": "tests/fixtures/run-files/road.run.toml",
    "runs": root / "runs/runs/p1.run.toml",
    "corn-soybean-wheat-alfalfa-4yrs-consv-till": root / "corn-soybean-wheat-alfalfa-4yrs-consv-till/runs/p2.run.toml",
    "sprinkler-both": root / "sprinkler-both/runs/p2.run.toml",
}
with tempfile.TemporaryDirectory() as tmp:
    scratch = Path(tmp)
    archive = subprocess.check_output(["git", "archive", revision, "Cargo.toml", "Cargo.lock",
                                       "third_party", "src", "examples", "tests/fixtures"])
    subprocess.run(["tar", "-x", "-C", tmp], input=archive, check=True)
    path = scratch / "src/continuous/mod.rs"
    code = path.read_text()
    # Expose the same storage, trace and tile fields as in the furrow report.
    assert code.count("if tiles || furrows {") == 2
    path.write_text(code.replace("if tiles || furrows {", "if true {"))
    subprocess.run(["cargo", "build", "--locked", "--release", "--target-dir", "target"],
                   cwd=tmp, check=True)
    for name, deck in decks.items():
        data = subprocess.check_output([scratch / "target/release/wepp-forest-rs", "run", deck],
                                       text=True)
        errors = {}
        with (root / name / "results/new.daily").open() as baseline:
            for row, original in zip(csv.DictReader(io.StringIO(data)),
                                     csv.DictReader(baseline), strict=True):
                assert all(row[k] == v for k, v in original.items())
                assert float(row["winter_trace_mm"]) == 0
                inputs = ["precipitation", "irrigation", "surface_runon", "subsurface_runon"]
                outputs = ["storage_change", "winter_trace", "tile", "evaporation", "transpiration",
                           "deep_percolation", "lateral_flow", "qofe"]
                error = (sum(float(row.get(k + "_mm", 0)) for k in inputs)
                         - sum(float(row[k + "_mm"]) for k in outputs))
                errors.setdefault(row["ofe"], []).append(error)
        for ofe, values in errors.items():
            print(name, ofe, len(values), "maximum absolute mm", max(map(abs, values)),
                  "signed total mm", sum(values))

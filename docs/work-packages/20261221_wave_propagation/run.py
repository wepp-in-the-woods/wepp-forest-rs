"""Build a scratch executable from W06 water and rill routines."""

import csv
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "20261221_boundary_experiment"
FRONT = HERE.parent / "20261221_front_exposure"
ADMIT = HERE.parent / "20261221_boundary_admission"
PIN = "716195208cb3180badb45b9b36b46099d9d30dee"


def read_plane():
    with (BASE / "anchor.csv").open() as f:
        (row,) = [r for r in csv.DictReader(f) if r["day"] == "1328"]
    return {k: float(v) for k, v in row.items()}


def build(work):
    folder = work / "model"
    folder.mkdir()
    for path in [
        "src/infiltration.rs",
        "src/event/ponding.rs",
        "src/continuous/wave.rs",
    ]:
        target = folder / path
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(subprocess.check_output(["git", "show", f"{PIN}:{path}"]))
    # The probe is a child of wave so it can initialize the private cells.
    with (folder / "src/continuous/wave.rs").open("a") as f:
        f.write('\ninclude!("probe.rs");\n')
    source = folder / "src/continuous"
    for name in ["probe.rs", "dry.rs"]:
        (source / name).write_bytes((HERE / name).read_bytes())
    path = "third_party/openwepp/erosion/erosion_operands.rs"
    operands = subprocess.check_output(["git", "show", f"{PIN}:{path}"], text=True)
    constants = [
        line
        for line in operands.splitlines()
        if line.startswith(("const SHEARS_", "const ACCGAV:", "const WTDENS:"))
    ]
    shear = operands[
        operands.index("fn erosion_rill_friction(") : operands.index(
            "/// Cover surfaces that feed"
        )
    ]
    face = (ADMIT / "admit.rs").read_text().split("fn suite(")[0]
    (source / "physics.rs").write_text("\n".join([*constants, shear, face]))
    (folder / "src/main.rs").write_text("""#![allow(dead_code)]
mod infiltration;
mod event { pub mod ponding; }
mod continuous { pub mod wave; }
fn main(){ continuous::wave::experiment(); }
""")
    (folder / "Cargo.toml").write_text("""[package]
name = "propagation"
version = "0.1.0"
edition = "2024"
[workspace]
""")
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=folder, check=True)
    subprocess.run(
        [
            "cargo",
            "build",
            "--release",
            "--locked",
            "--offline",
            "--target-dir",
            folder / "target",
        ],
        cwd=folder,
        check=True,
    )
    binary = folder / "target/release/propagation"
    print("sha256", hashlib.sha256(binary.read_bytes()).hexdigest())
    a = read_plane()
    with (FRONT / "law.csv").open() as f:
        (law,) = csv.DictReader(f)
    with (FRONT / "root.csv").open() as f:
        roots = {r["slope"]: r["below_m3_s"] for r in csv.DictReader(f)}
    with (work / "wet.csv").open("x") as f:
        subprocess.run(
            [
                binary,
                *[
                    str(a[k])
                    for k in ("length_m", "area_m2", "alpha", "volume_m3", "slot_s")
                ],
                str(a["critical_Pa"]),
                law["plane_width_m"],
                *[
                    law[k]
                    for k in (
                        "spacing_m",
                        "kr",
                        "width_m",
                        "cover",
                        "height_m",
                        "height_max_m",
                        "live",
                        "upper",
                        "lower",
                    )
                ],
                roots[law["upper"]],
                roots[law["lower"]],
            ],
            cwd=work,
            stdout=f,
            check=True,
        )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

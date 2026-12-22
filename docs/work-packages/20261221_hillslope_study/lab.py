"""Build a bounded offline laboratory using the actual W06 water and erosion updates."""

import csv
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "716195208cb3180badb45b9b36b46099d9d30dee"
BASE = HERE.parent / "20261221_boundary_experiment"
FRONT = HERE.parent / "20261221_front_exposure"
OLD = HERE.parent / "20261221_boundary_admission"
SPATIAL = HERE.parent / "20261221_spatial_convergence"


def read(path):
    with path.open() as stream:
        yield from csv.DictReader(stream)


def collect(work, out):
    # First accepted step on the focal day. Enforce the same hydraulic
    # and erosion operands as the preceding analytical 1641 fixture.
    with (out / "inputs.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "id",
                "ofe",
                "day",
                "L",
                "area",
                "width",
                "alpha",
                "tc",
                "kr",
                "spacing",
                "rill",
                "top",
                "cover",
                "height",
                "maxheight",
                "live",
                "ks",
                "suction",
                "depression",
                "perc",
                "grade",
                "temporary",
                "opening",
                "sand",
                "slopes",
                "particles",
            ]
        )
        for idx, ofe, day in [(1641, 2, 1328), (925, 1, 1902), (1143, 5, 1901)]:
            lines = (work / f"hist/{idx}/inputs/log").read_text().splitlines()
            i = next(
                i
                for i, line in enumerate(lines)
                if line.startswith(f"GEOM {ofe} {day} ")
            )
            geom = lines[i].split()[1:]
            assert lines[i + 1].startswith("PART ")
            sand = lines[i + 1].split()[1]
            particles = re.findall(r": ([^, }]+)", lines[i + 1])
            assert len(particles) == 40
            xy = []
            for line in lines[i + 2 :]:
                if not line.startswith("BREAK "):
                    break
                xy.extend(line.split()[1:])
            if idx == 1641:
                a = next(r for r in read(BASE / "anchor.csv") if r["day"] == "1328")
                law = next(read(FRONT / "law.csv"))
                geom[5] = a["alpha"]
                geom[7] = law["kr"]
                geom[9:15] = [
                    law[k]
                    for k in (
                        "width_m",
                        "width_m",
                        "cover",
                        "height_m",
                        "height_max_m",
                        "live",
                    )
                ]
                xy = ["0", law["upper"], "0.05", law["lower"]]
            writer.writerow([idx, *geom, sand, " ".join(xy), " ".join(particles)])


def pinned(path):
    return subprocess.check_output(["git", "show", f"{PIN}:{path}"], text=True)


def build(work, rescue=False):
    src = work / "src"
    src.mkdir(exist_ok=True)
    for path in ["infiltration.rs", "event/ponding.rs", "continuous/wave.rs"]:
        (src / path).parent.mkdir(parents=True, exist_ok=True)
        (src / path).write_text(pinned("src/" + path))
    with (src / "continuous/wave.rs").open("a") as f:
        f.write("""\nimpl Wave {
            pub fn uniform(n:usize,h:f64)->Self {
                let mut w=Wave::new(n);
                for c in &mut w.cells {c.mobile_m=h;c.ponded=h>0.;}
                w
            }
        }""")
    (src / "continuous/operands.rs").write_text(
        pinned("third_party/openwepp/erosion/erosion_operands.rs")
    )
    if rescue:
        file = src / "continuous/operands.rs"
        anchor = "let mut depth = 0.2 * q.powf(0.36);"
        assert file.read_text().count(anchor) == 1
        file.write_text(
            file.read_text().replace(
                anchor,
                """
            let u=if u==0.{
              (q.cbrt() / (chezch*sslope.sqrt()).cbrt()).powi(2)/width_m
            }else{u};
            """
                + anchor,
            )
        )
    erosion = pinned("src/continuous/erosion.rs")
    timed = pinned("src/continuous/erosion/timed.rs")
    # Extract Load, State, Physics::cell, State::advance and budget checks.
    body = timed[timed.index("pub(crate) type Classes") : timed.index("fn strip_slope")]
    body += (
        "impl Physics {"
        + timed[timed.index("    fn rill(") : timed.index("    fn mixed_furrow")]
        + "}\n"
    )
    errors = erosion[
        erosion.index("#[derive(Debug)]\npub enum DirectRuntimeError") : erosion.index(
            "fn validate_nonnegative_direct_m"
        )
    ]
    face = (OLD / "admit.rs").read_text().split("fn suite(")[0]
    surface = pinned("src/event.rs")
    code = surface[surface.index("pub struct Surface") : surface.index("// MIXPEAK")]
    (src / "continuous/mod.rs").write_text(
        "mod operands;use operands::*;mod wave;use wave::*;use crate::event::ponding::Plane;\n"
        + errors
        + body
        + face
        + code
        + '\ninclude!("probe.rs");'
    )
    for file in HERE.glob("*.rs"):
        shutil.copy(file, src / "continuous")
    yalin = pinned("src/lib.rs").split("pub fn yalin_factor")[1].split("\n}")[0]
    (src / "main.rs").write_text(
        """#![allow(dead_code)]
mod infiltration;
mod event {pub mod ponding;}
mod continuous;
fn main(){continuous::lab();}
pub fn yalin_factor"""
        + yalin
        + "\n}\n"
    )
    (work / "Cargo.toml").write_text(
        '[package]\nname="waves"\nversion="0.1.0"\nedition="2024"\n[workspace]\n'
    )
    subprocess.run(["cargo", "generate-lockfile", "--offline"], cwd=work, check=True)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline"], cwd=work, check=True
    )
    binary = work / "target/release/waves"
    print(hashlib.sha256(binary.read_bytes()).hexdigest())
    return binary


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HERE
    out.mkdir(exist_ok=True)
    if (root / "hist").exists():
        collect(root, out)
    else:
        shutil.copy(HERE / "inputs.csv", out)
    binary = build(root, sys.argv[3:] in (["rescue"], ["timed"]))
    subprocess.run([binary, *sys.argv[3:]], cwd=out, check=True)

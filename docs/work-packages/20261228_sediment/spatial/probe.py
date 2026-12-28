"""Build just the channel exchange experiment in an isolated source snapshot."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
REV = "f0c9aac0c208e35f6d6795cca4e335fbacce8e34"


def main(work):
    work.mkdir()
    with subprocess.Popen(
        ["git", "archive", REV, "src", "third_party", "Cargo.toml", "Cargo.lock"],
        cwd=ROOT,
        stdout=subprocess.PIPE,
    ) as source:
        subprocess.run(["tar", "xf", "-"], cwd=work, stdin=source.stdout, check=True)
        assert source.wait() == 0
    for name in ["tests", "docs", "examples"]:
        (work / name).symlink_to(ROOT / name)
    (work / "profiles.txt").write_bytes((HERE / "profiles.txt").read_bytes())
    src = work / "src"
    # Reuse the original accept, class and origin checks. Change only the
    # number of 300 s updates per call, keeping the original 600/2 coefficients.
    module = src / "channel_r3.rs"
    s = module.read_text()
    start = s.index("    pub(super) fn exchange(")
    end = s.index("    // Commit only", start)
    one = (
        s[start:end]
        .replace("fn exchange(", "fn one_update(")
        .replace("(1..=UPDATES).rev()", "(1..=1).rev()")
    )
    assert one.count("(1..=1)") == 1
    module.write_text(s[:end] + one + s[end:])
    with (src / "channel_storage.rs").open("a") as f:
        f.write((HERE / "probe.rs").read_text())
    with (src / "continuous/erosion.rs").open("a") as f:
        f.write("""
pub fn probe_particles()->[(f64,f64,f64,f64);5] {
    let sand=f64::from(66.8_f32/100.);
    let clay=f64::from(7_f32/100.);
    let orgmat=f64::from(3_f32/100.);
    erosion_particle_composition(&ErosionTextureInputs {sand,clay,silt:1.-sand-clay,orgmat})
        .unwrap().map(|p|(p.dia_m*3.281,p.spg,p.frac,p.fall_m_s*3.281))
}
""")
    with (src / "continuous/mod.rs").open("a") as f:
        f.write("\npub use erosion::probe_particles;\n")
    subprocess.run(
        [
            "cargo",
            "test",
            "--locked",
            "--offline",
            "--bin",
            "wepp-forest-rs",
            "spatial_probe::fixed_flow_profile",
        ],
        cwd=work,
        check=True,
    )
    assert (work / "pulse.csv").is_file()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

"""Manual scratch builds. Keep the model pin independent of the study code."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_conservative_water_state"))
from build_water import change, instrument

PIN = "716195208cb3180badb45b9b36b46099d9d30dee"


def build(work, name):
    dest = work / (name + "-src")
    dest.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            PIN,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "docs",
            "examples",
            "tests",
        ],
        stdout=subprocess.PIPE,
    ) as git:
        subprocess.run(["tar", "-xC", dest], stdin=git.stdout, check=True)
        assert git.wait() == 0
    src = dest / "src/continuous"
    if name in ("probe", "pulse"):
        instrument(src)
        from observe import extra

        extra(src)
        if name == "pulse":
            from pulse import trace

            trace(src)
    else:
        assert name == "mesh"
    driver = src / "driver.rs"
    change(
        driver,
        "let target_m = None;",
        """
    let target_m = std::env::var("WEPP_TEST_DX").ok();
    if let Some(policy) = &target_m {
        assert!(distributed);
        eprintln!("target_m={policy} diagnostic");
    }""",
    )
    change(
        driver,
        "wave::cell_count(plane.slplen, target_m)",
        """
        spatial_count(plane.slplen,
            &plane.points.iter().map(|p|p.xinput).collect::<Vec<_>>(),
            target_m.as_deref().unwrap_or("fixed"))""",
    )
    with driver.open("a") as f:
        f.write((HERE / "mesh.rs").read_text())
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", dest / "target"],
        cwd=dest,
        check=True,
    )
    shutil.copy(dest / "target/release/wepp-forest-rs", work / name)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), sys.argv[2])

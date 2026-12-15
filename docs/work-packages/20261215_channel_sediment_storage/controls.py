"""Build isolated storage controls. Keep the accepted water series and HBP masses."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
work = Path(sys.argv[1]).resolve()
deck = Path(sys.argv[2]).resolve() / "runs/pw0.run"
build = work / "sensitivity"
build.mkdir()
for name in ["Cargo.toml", "Cargo.lock"]:
    shutil.copyfile(root / name, build / name)
for name in ["src", "examples", "third_party"]:
    shutil.copytree(root / name, build / name)
file = build / "src/channel_storage.rs"
source = file.read_text()
jobs = []
for case in ["capacity", "half_step"]:
    s = source

    def change(a, b):
        global s
        assert s.count(a) == 1, a
        s = s.replace(a, b)

    if case == "capacity":
        # Disable settling below capacity. Dry arrivals and overload still settle.
        change(
            "particles.map(|p| transmission(p.3, self.parameters.settling * area, q, shear))",
            "[1.; C]",
        )
    else:
        # Route both half-steps in downstream order, including distinct
        # parent loads. Split the local forcing and hold q constant.
        change("[[Load; 5]; N]", "[[Load; 5]; 2*N]")
        change("[[Load::default(); 5]; N]", "[[Load::default(); 5]; 2*N]")
        change(
            "let mut input = local.map(|hill| Load {",
            """
        let mut step=ReachSediment::default();
        for sub in 0..2 {
        let index=2*index+sub;
        let local=local.map(|x| x/2.);
        let mut input = local.map(|hill| Load {""",
        )
        change("particles, f64::from(DT))?;", "particles, f64::from(DT)/2.)?;")
        change("let mut step = ReachSediment::default();", "")
        for name in [
            "export_by_class_kg",
            "exchange.det",
            "exchange.release",
            "exchange.dep",
        ]:
            change(f"step.{name}[k] =", f"step.{name}[k] +=")
        change("Ok(step)", "} Ok(step)")
    file.write_text(s)
    env = dict(os.environ, CARGO_TARGET_DIR=str(build / "target"))
    subprocess.run(
        ["cargo", "build", "--release", "--locked"], check=True, cwd=build, env=env
    )
    exe = work / (case + ".exe")
    shutil.copyfile(build / "target/release/wepp-forest-rs", exe)
    exe.chmod(0o755)
    jobs.append(
        subprocess.Popen(
            [
                exe,
                "watershed",
                deck,
                work / case,
                "--threads",
                "8",
            ]
        )
    )
assert [p.wait() for p in jobs] == [0, 0]

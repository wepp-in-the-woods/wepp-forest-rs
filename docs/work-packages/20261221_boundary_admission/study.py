"""Compile analytical face substitutions only inside a pinned model archive."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FRONT = HERE.parent / "20261221_front_exposure"
sys.path.insert(0, str(FRONT))
from run import build, change, observe, replay


def instrument(src):
    observe(src)
    wave = src / "wave.rs"
    change(
        wave,
        "pub room: Vec<f64>,",
        """pub room: Vec<f64>,
        pub inlet: f64,
        pub imposed: Vec<f64>,""",
    )
    change(
        wave,
        "room,\n            strips: Vec::new(),",
        """room,
            inlet:0., imposed:Vec::new(),
            strips: Vec::new(),""",
    )
    change(
        wave,
        "let Workspace {\n            room,",
        """let Workspace {
            inlet, imposed, room,""",
    )
    change(wave, "let mut incoming = 0.;", "let mut incoming = *inlet;")
    change(
        wave,
        "let out = (alpha * mean_power(start, cell.mobile_m) * step / dx).min(cell.mobile_m);",
        """let out = if let Some(&amount) = imposed.get(i) {
                    assert!(amount >= 0. && amount <= cell.mobile_m,
                            "unfunded face {i}: {amount} vs {}",cell.mobile_m);
                    amount
                } else {
                    (alpha * mean_power(start, cell.mobile_m) * step / dx).min(cell.mobile_m)
                };""",
    )
    # Reuse the original fixed sections, peak probes and source-class ledger.
    path = src / "erosion/boundary.rs"
    code = path.read_text()
    head = code[: code.index("fn simulate(")]
    tail = code[code.index('    eprintln!(\n        "TOTAL {key}') :]
    path.write_text(
        head + (HERE / "admit.rs").read_text().replace("// REPORT", tail.rstrip()[:-1])
    )
    change(path, "for hz in [32, 64]", "for clock in [750, 375]")
    change(
        path,
        "simulate(&physics, plane, widths, &a, label, DURATION / divisor, hz)",
        "suite(&physics, plane, widths, &a, label, DURATION / divisor, clock)",
    )


def measure(root, dest):
    folder = root / "mesh-src"
    instrument(folder / "src/continuous")
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", folder / "target"],
        cwd=folder,
        check=True,
    )
    shutil.copy(folder / "target/release/wepp-forest-rs", root / "observer")
    replay(root, dest)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    build(root, "mesh")
    measure(root, root / "runs")

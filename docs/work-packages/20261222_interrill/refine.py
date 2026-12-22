"""Repeat the hill 45 grid without changing the production run file."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "20261222_hill45"))
from run import CASES, change

root, kamloops = (Path(arg).resolve() for arg in sys.argv[1:])
tree = root / "grid"
tree.mkdir()
for item in ("Cargo.toml", "Cargo.lock"):
    shutil.copy(item, tree)
for item in ("src", "third_party", "examples", "docs", "tests", "target/release"):
    shutil.copytree(item, tree / item)
src = tree / "src/continuous"
wave = src / "wave.rs"
with wave.open("a") as f:
    f.write("""
pub(super) fn trial() -> &'static [f64] {
    static VALUES: std::sync::OnceLock<Vec<f64>> = std::sync::OnceLock::new();
    VALUES.get_or_init(|| std::fs::read_to_string("trial").unwrap()
        .split_whitespace().map(|s|s.parse().unwrap()).collect())
}
""")
change(
    src / "driver.rs",
    "distributed.then_some(wave::DISTRIBUTED_SPACING_M)",
    "distributed.then_some(wave::trial()[0])",
)
change(wave, "left.min(dx / speed)", "left.min(dx / speed / trial()[1])")
change(
    wave,
    "assert!(elapsed + step > elapsed,",
    "let step = step.min(60. / trial()[1]); assert!(elapsed + step > elapsed,",
)
subprocess.run(
    ["cargo", "build", "--release", "--offline", "--locked"], cwd=tree, check=True
)


def run(case):
    dx, d = case
    site = tree / f"{dx}-{d}"
    site.mkdir()
    (site / "trial").write_text(f"{dx} {d}")
    with (site / "log").open("wb") as f:
        subprocess.run(
            [
                tree / "target/release/wepp-forest-rs",
                "hillslopes",
                "out",
                kamloops / "runs/h45.toml",
                "--threads",
                "1",
            ],
            cwd=site,
            stderr=f,
            check=True,
        )


with ThreadPoolExecutor(8) as pool:
    list(pool.map(run, [c for c in CASES if c[0]]))
assert (tree / "2-1/out/H45.hbp").read_bytes() == (
    root / "new/45/out/H45.hbp"
).read_bytes()

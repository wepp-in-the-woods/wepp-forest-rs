"""Build two private source-geometry trials, keeping the archived drivers intact."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from panel import digest

D6 = Path("/workdir/scratch/forest-d6.jbgPoGgb")
U4 = Path("/workdir/scratch/forest-u4.Lykrl5B1/clean")
REFERENCE = D6 / "candidate/model"
BIN = Path("target/release/wepp-forest-rs")
BINARY_HASH = "1e7320da5b97fbbea6543cfa544e0b967e8f108e4b7f5d280ede862dcddd697d"


def replace(src, old, new):
    assert src.count(old) == 1, old
    return src.replace(old, new)


def speed(root, name):
    live = name == "live"
    parent = U4 / "model" if live else REFERENCE
    assert digest(parent / BIN) == (
        "429e3f4c4bfbd3b8648fe9b920f53fb5d36d0ca8c620c87535c5eb746db6de58"
        if live
        else BINARY_HASH
    )
    model = root / name / "model"
    shutil.copytree(parent, model)
    src = model / "src/continuous"
    soil = src / "coupled_soil.rs"
    code = replace(
        soil.read_text(),
        "let from_input = if x < (60. * f64::EPSILON).cbrt() {",
        """static SERIES_LIMIT: std::sync::LazyLock<f64> =
                std::sync::LazyLock::new(|| (60. * f64::EPSILON).cbrt());
            let from_input = if x < *SERIES_LIMIT {""",
    )
    i = code.index("let (q,r) = if c.smooth")
    soil.write_text(
        code[:i]
        + code[i:].replace(
            "let (q,r) = if c.smooth",
            """// Exact dry branch of losses, before building a stencil.
                let (q,r) = if w < 0. && w + recharge*dt <= 0. {
                    (0.,0.)
                } else if c.smooth""",
            1,
        )
    )
    wave = src / "wave.rs"
    code = wave.read_text()
    i = code.index("pub fn advance_bound(" if live else "pub fn advance_observed(")
    j = code.index("        sum.entry /= n;", i)
    part = code[i:j]
    part = replace(part, "let mut incoming = 0.;", "let mut incoming: f64 = 0.;")
    part = replace(
        part,
        "let mut solve = reuse_ponded_depth(ponded_depth);",
        """let mut solve = reuse_ponded_depth(ponded_depth);
            let mut cache: Option<([u64; 5], Ponding, f64, Strip, [f64; 4])> = None;""",
    )
    part = replace(
        part,
        "let start = cell.mobile_m;",
        (HERE / "reuse.rs").read_text()
        + "\n                let start = cell.mobile_m;",
    )
    part = replace(
        part,
        "                incoming = out;",
        """                if !self.track_runon {
                    cache = Some((key, *cell, *space, *strip,
                        [f.entry, f.excess, f.reinfiltration, f.capture]));
                }
                incoming = out;""",
    )
    wave.write_text(code[:i] + part + code[j:])
    with (root / name / "build.log").open("xb") as log:
        subprocess.run(
            ["cargo", "build", "--offline", "--release", "--locked", "-j", "12"],
            cwd=model,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    (root / name / "binary").write_text(digest(model / BIN) + "\n")


if __name__ == "__main__":
    speed(Path(sys.argv[1]).resolve(), sys.argv[2])

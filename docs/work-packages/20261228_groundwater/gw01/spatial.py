"""Prepare a test-only spatial replay in the already patched disposable snapshot."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / "20261228_sediment/spatial"


def stage(root):
    src = root / "src"
    assert not (root / ".git").exists() and (root / "Cargo.toml").is_file()
    (root / "profiles.txt").write_bytes((OLD / "profiles.txt").read_bytes())
    # Same texture, slope integration and single 300 s increment as the pulse test.
    setup = (OLD / "probe.py").read_text().split('f.write("""')[1].split('""")')[0]
    with (src / "continuous/erosion.rs").open("a") as f:
        f.write(setup)
    with (src / "continuous/mod.rs").open("a") as f:
        f.write("\npub use erosion::probe_particles;\n")
    module = src / "channel_r3.rs"
    s = module.read_text().replace("    base: f64,", "    pub(super) base: f64,", 1)
    start = s.index("    pub(super) fn exchange(")
    end = s.index("    // Commit only", start)
    one = (
        s[start:end]
        .replace("fn exchange(", "fn one_update(")
        .replace("(1..=UPDATES).rev()", "(1..=1).rev()")
    )
    assert one.count("(1..=1)") == 1
    module.write_text(s[:end] + one + s[end:])
    slopes = (OLD / "probe.rs").read_text().split("    #[test]")[0]
    with (src / "channel_storage.rs").open("a") as f:
        f.write(slopes + (HERE / "spatial.rs").read_text())


if __name__ == "__main__":
    stage(Path(sys.argv[1]))

"""Rebuild the paired histories with the identical refreezing repair and N5 observers."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from cases import N5

CURRENT = "ae3db413"
PREVIOUS = "dc39d2d6"


def backport(root):
    # The common prefix ends before the two revisions diverge in surface thaw.
    # Check both complete files so that the comparison is reproducible.
    path = Path("src/continuous/frost.rs")

    def source(revision):
        return subprocess.check_output(["git", "show", f"{revision}:{path}"]).decode()

    before = source("6097e7f5")
    after = source(CURRENT)
    old = (root / path).read_text()
    key = "    pub(super) fn hour("
    assert old.partition(key)[0] == before.partition(key)[0]
    patched = after.partition(key)[0] + key + old.partition(key)[2]
    assert (
        hashlib.sha256(patched.encode()).hexdigest()
        == "8909d0d62207e7f59be70fa2f866d8047a1f39eec3aee3b99c65479b344c0986"
    )
    (root / path).write_text(patched)


def build(w, name, rev):
    root = w / name
    script = (
        (N5 / "instrument.py")
        .read_text()
        .replace("69ba651b", rev)
        .replace('"examples",', '"examples", "docs/run-files", "tests/fixtures",')
    )
    context = {"root": root, "here": N5}
    # Extract the numerical revision before inserting the first observer.
    pre, obs = script.split('before("winter.rs"', 1)
    exec(pre.replace("root = Path(sys.argv[1]).resolve()", ""), context)
    if name == "old":
        backport(root)
    exe = root / "target/release/wepp-forest-rs"

    def compile_to(label):
        subprocess.run(
            ["cargo", "build", "--release", "--locked"], cwd=root, check=True
        )
        shutil.copy2(exe, w / label)

    compile_to("d6" if name == "trace" else "patched-previous")
    exec('before("winter.rs"' + obs.split("if __name__")[0], context)
    compile_to("hills" if name == "trace" else "prev")
    # Apply only the ten-date MC4 observer, excluding the erosion experiment.
    diag = (N5 / "diagnostic.py").read_text()
    exec(
        "import csv\nfrom datetime import datetime\n"
        + diag[diag.index('with (here / "blocks.csv")') :],
        context,
    )
    shutil.copy2(exe, w / ("route" if name == "trace" else "prior_route"))


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    for name, rev in [("trace", CURRENT), ("old", PREVIOUS)]:
        build(w, name, rev)

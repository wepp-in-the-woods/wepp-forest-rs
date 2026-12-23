"""Build one scratch positive FIN or donor treatment, leaving production untouched."""

import argparse
import shutil
import subprocess
from pathlib import Path

REV = "82b081a8"


def change(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, old
    path.write_text(text.replace(old, new))


def build(target, mode):
    target.mkdir(parents=True)
    tree = target / "tree"
    tree.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            REV,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "examples",
        ],
        stdout=subprocess.PIPE,
    ) as archive:
        subprocess.run(["tar", "-x", "-C", tree], stdin=archive.stdout, check=True)
        assert archive.wait() == 0
    src = tree / "src/continuous"
    if "U" in mode:
        change(
            src / "driver.rs",
            "partition.as_ref().unwrap().soil[hour] as Depth",
            "fin as Depth / 24.",
        )
    if "B" in mode:
        change(
            src / "soil.rs",
            """        for i in 0..self.layers.len() {
            if !self.has_lateral_drainage_support(i) {
                continue;
            }
            let l = &mut self.layers[i];""",
            """        for i in 0..self.layers.len() {
            let l = &mut self.layers[i];""",
        )
    if mode == "trace":
        from instrument import instrument

        instrument(src)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "-j", "12"], cwd=tree, check=True
    )
    (target / "full").mkdir()
    shutil.copy(tree / "target/release/wepp-forest-rs", target / "full/model")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("mode", choices=["U", "B", "UB", "trace"])
    a = ap.parse_args()
    build(a.root.resolve() / a.mode, a.mode)

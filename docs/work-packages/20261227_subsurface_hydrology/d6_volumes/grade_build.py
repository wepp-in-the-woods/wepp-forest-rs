"""Separate grade experiment on the three single-OFE profiles."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

from prepare import patch


def build(root):
    model = root / "grade/model"
    shutil.copytree(root / "split/model", model)
    src = model / "src/continuous"
    patch(
        src / "coupled_soil.rs",
        (
            "volumes: Vec<Volume>, mean: Bin,",
            "volumes: Vec<Volume>, mean: Bin, pub(super) grade: Vec<f64>,",
        ),
        (
            "volumes:Vec::new(), mean:[0.;10],",
            "volumes:Vec::new(), mean:[0.;10], grade: Vec::new(),",
        ),
        (
            "            line.push(model.clone());",
            """            let mut batch=model.clone();
            let ratio=self.grade[line.len()];
            for rate in &mut batch.rates[..batch.n] {
                rate[3]*=ratio;
                rate[5]*=ratio;
            }
            line.push(batch);""",
        ),
    )
    patch(
        src / "scheduled.rs",
        (
            '    eprintln!("VOLUMES,{count}");',
            """    eprintln!("VOLUMES,{count}");
    assert_eq!(planes.len(),1);
    let factors: Vec<f64> = std::fs::read_to_string("factors")?.split_whitespace()
        .map(|s| s.parse().unwrap()).collect();
    assert_eq!(factors.len(),count);
    assert!(factors.iter().all(|&x|x>0. && x.is_finite()));
    eprintln!("FACTORS,{factors:?}");
    planes[0].state.column.grade=factors;""",
        ),
    )
    with (root / "grade.log").open("xb") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--offline", "--release", "-j", "12"],
            cwd=model,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    (root / "grade/binary").write_text(
        hashlib.sha256(
            (model / "target/release/wepp-forest-rs").read_bytes()
        ).hexdigest()
        + "\n"
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

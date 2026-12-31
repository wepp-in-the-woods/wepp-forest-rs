"""Patch the pinned compact D6 experiment in a separate directory."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEED = Path("/workdir/scratch/forest-speed.ih83")


def patch(path, *pairs):
    text = path.read_text()
    for old, new in pairs:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    path.write_text(text)


def build(root):
    for row in (HERE.parent / "d6_speed/builds.sha256").read_text().splitlines():
        expected, name = row.split()
        if name.startswith("fast/"):
            assert hashlib.sha256((SPEED / name).read_bytes()).hexdigest() == expected
    model = root / "split/model"
    shutil.copytree(SPEED / "fast/model", model)
    src = model / "src/continuous"
    soil = src / "coupled_soil.rs"
    patch(
        soil,
        (
            "pub struct Column {",
            "pub struct Column {\n    volumes: Vec<Volume>, mean: Bin,",
        ),
        (
            "            geom: 0.,",
            "            geom: 0., volumes:Vec::new(), mean:[0.;10],",
        ),
        (
            "#[derive(Default)]\npub(super) struct Batch",
            "#[derive(Clone, Default)]\npub(super) struct Batch",
        ),
        ("    pub fn drain_link(", "    fn drain_one("),
        (
            "        let l = &mut self.layers[0];\n        // Surface return",
            """        (lateral, self.top_return(), 0.)
    }
    fn top_return(&mut self) -> f64 {
        let l = &mut self.layers[0];
        // Surface return""",
        ),
        (
            "        (lateral, surface, 0.)\n    }\n}\n\n// Forest INFPAR",
            "        surface\n    }\n}\n\n// Forest INFPAR",
        ),
    )
    with soil.open("a") as f:
        f.write((HERE / "volumes.rs").read_text())
    patch(
        src / "scheduled.rs",
        (
            "soil: RefCell<soil::Batch>,",
            "soil: RefCell<Vec<soil::Batch>>, count: usize,",
        ),
        (
            "station.soil.replace(c.submit(supply,area));",
            "c.split_submit(supply, area, &mut station.soil.borrow_mut(), station.count);",
        ),
        (
            "let b = station.soil.borrow();",
            "let batches = station.soil.borrow(); let b = &batches[0];",
        ),
        ("let seepage = c.settle(&b);", "let seepage = c.split_settle(&batches);"),
        (
            "let mut prepared = Vec::with_capacity(planes.len());",
            """let mut prepared = Vec::with_capacity(planes.len());
    let count: usize = std::fs::read_to_string("volumes")?.trim().parse()?;
    assert!(matches!(count,1|2|4|8) && !log_layers);
    eprintln!("VOLUMES,{count}");""",
        ),
        ("map(|_|Station::default())", "map(|_| Station{count,..Station::default()})"),
        (
            "held.iter_mut().map(|v|&mut **v).collect()",
            "held.iter_mut().flat_map(|v|v.iter_mut()).collect()",
        ),
    )
    with (root / "build.log").open("xb") as log:
        subprocess.run(
            ["cargo", "build", "--locked", "--offline", "--release", "-j", "12"],
            cwd=model,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    exe = model / "target/release/wepp-forest-rs"
    (root / "split/binary").write_text(
        hashlib.sha256(exe.read_bytes()).hexdigest() + "\n"
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

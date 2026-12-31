"""Preserve source domains and the original integrated face rule."""

import shutil
import subprocess
import sys
from pathlib import Path

from build_speed import BIN, BINARY_HASH, HERE, REFERENCE, U4, digest, replace


def update(path, *pairs):
    code = path.read_text()
    for a, b in pairs:
        code = replace(code, a, b)
    path.write_text(code)


def build(root, kind):
    live = kind == "resume"
    parent = U4 / "model" if live else REFERENCE
    assert digest(parent / BIN) == (
        "429e3f4c4bfbd3b8648fe9b920f53fb5d36d0ca8c620c87535c5eb746db6de58"
        if live
        else BINARY_HASH
    )
    model = root / kind / "model"
    shutil.copytree(parent, model)
    src = model / "src/continuous"
    update(
        src / "coupled_soil.rs",
        (
            "let from_input = if x < (60. * f64::EPSILON).cbrt() {",
            """static SERIES_LIMIT: std::sync::LazyLock<f64> =
                std::sync::LazyLock::new(|| (60. * f64::EPSILON).cbrt());
            let from_input = if x < *SERIES_LIMIT {""",
        ),
    )
    update(
        src / "wave.rs",
        (
            "pub(super) struct Steps {",
            """pub(super) struct Steps {
    pub faces: Vec<Face>,""",
        ),
        (
            """        self.intervals.len()
    }

    pub fn iter""",
            """        self.intervals.len() + self.faces.len()
    }

    pub fn iter(&self) -> impl ExactSizeIterator<Item = Step<'_>> + DoubleEndedIterator {
        assert!(self.faces.is_empty(), "strip consumer needs full recording");
        self.strip_records()
    }

    fn strip_records""",
        ),
    )
    with (src / "wave.rs").open("a") as out:
        out.write((HERE / "faces.rs").read_text())
    update(
        src / "erosion/timed.rs",
        (
            "let mut steps = history.steps.iter().peekable();",
            "let mut steps = history.steps.replay().peekable();",
        ),
        (
            "while let Some(step) = steps.next_if(|s| s.end <= end) {",
            "while let Some((step, full)) = steps.next_if(|(s, _)| s.end <= end) {",
        ),
        (
            "                        &step,\n                        source,",
            '                        &full.expect("strip sediment needs full steps"),\n                        source,',
        ),
        ("step.outlet_depth() * p.area", "step.depth * p.area"),
    )
    hourly = src / "hourly.rs"
    scheduler = src / "scheduled.rs"
    if live:
        update(
            scheduler,
            (
                "                        fixed_window);",
                "                        fixed_window, multiple_ofes);",
            ),
        )
        update(
            hourly,
            (
                "struct SurfaceDay { fixed:bool,",
                "struct SurfaceDay { fixed:bool, outlet_only:bool,",
            ),
            ("Self { fixed:false,", "Self { fixed:false, outlet_only:false,"),
            (
                "fixed: bool,\n    ) -> Self {",
                "fixed: bool,\n        multiple: bool,\n    ) -> Self {",
            ),
            (
                "day.fixed = fixed;",
                """day.fixed = fixed;
        day.outlet_only = multiple && !day.state.surface.track_runon;""",
            ),
            (
                "let out = self.day.trial(room, batch).commit();",
                "let mut out = self.day.trial(room, batch).commit();",
            ),
            (
                "for step in out.history.steps.iter() {",
                """self.history.steps.faces.append(&mut out.history.steps.faces);
        for step in out.history.steps.iter() {""",
            ),
        )
    else:
        update(
            scheduler,
            (
                "hourly::Recording::Sparse,post",
                "hourly::Recording::Sparse,multiple_ofes,post",
            ),
        )
        update(
            hourly,
            (
                "        mut post: impl AsyncFnMut(usize, f64) -> f64,",
                "        multiple: bool,\n        mut post: impl AsyncFnMut(usize, f64) -> f64,",
            ),
            (
                "        let mut incoming = read().peekable();",
                """        let mut incoming = read().peekable();
        let outlet_only = multiple && !surface.track_runon;""",
            ),
        )
    code = hourly.read_text()
    i = code.rindex("history.steps.push(Step {")
    k = code.index("});", i) + 3
    policy = "self.outlet_only" if live else "outlet_only"
    indent = " " * (i - code.rfind("\n", 0, i) - 1)
    block = code[i:k].replace("\n", "\n    ")
    insert = (
        "if "
        + policy
        + """ {
    history.steps.faces.push(super::wave::Face {
        start: now + offset,
        end: at_s,
        dt: step,
        depth,
    });
} else {
    """
    ).replace("\n", "\n" + indent)
    if live:
        insert = insert.replace("super::wave::Face", "super::super::wave::Face")
    hourly.write_text(code[:i] + insert + block + "\n" + indent + "}" + code[k:])
    with (root / kind / "build.log").open("xb") as log:
        subprocess.run(
            ["cargo", "build", "--offline", "--release", "--locked", "-j", "12"],
            cwd=model,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    (root / kind / "binary").write_text(digest(model / BIN) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), sys.argv[2])

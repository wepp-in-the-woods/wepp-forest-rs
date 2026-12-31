"""Build a separate, offline surface replay executable. Never edit the recorder."""

import shutil
import sys
import tempfile
from pathlib import Path

from record import HERE, compile_model, sources, sub
from window import shadow, variants


def instrument(src):
    p = src / "mod.rs"
    p.write_text(
        sub(
            sub(p.read_text(), "mod hourly;", "pub mod hourly;"),
            "mod soil;\n    mod tile;",
            "pub(crate) mod soil;\n    mod tile;",
        )
    )
    p = src / "coupled_soil.rs"
    p.write_text(p.read_text() + "\n" + (HERE / "prescribed.rs").read_text())
    for file, keys in [
        (
            "wave.rs",
            [
                "pub(super) struct Strip",
                "pub(super) struct Mixing",
                "pub(super) struct Step<'a>",
            ],
        ),
        ("../event.rs", ["pub struct Row"]),
        ("hourly.rs", ["pub(super) struct Minute"]),
    ]:
        p = src / file
        code = p.read_text()
        for k in keys:
            code = sub(code, k + " {", "#[derive(serde::Serialize)]\n" + k + " {")
        p.write_text(code)
    p = src / "wave.rs"
    code = sub(
        p.read_text(),
        "pub(super) struct Strip {",
        "pub(super) struct Strip { pub probe_entry:f64,",
    )
    code = sub(code, "*strip = Strip {", "*strip = Strip { probe_entry:f.entry,")
    p.write_text(
        shadow(code)
        + """
impl Wave {
    pub fn retain(&mut self,v:f64){for c in &mut self.cells{c.retained_m=v;}}
}
"""
    )
    for p in src.rglob("timed.rs"):
        if "water: Strip {" in p.read_text():
            p.write_text(
                p.read_text().replace(
                    "water: Strip {", "water: Strip { probe_entry:0.,"
                )
            )
    p = src / "hourly.rs"
    code = p.read_text() + "\n" + (HERE / "tape.rs").read_text() + "\nmod u3 {\n"
    resume = (HERE / "resume.rs").read_text()
    # Inspect all Sparse advances, including steps omitted from the consumer log.
    code = sub(
        code,
        "pub(super) struct History {",
        "pub(super) struct History { observed:super::wave::Steps,",
    )

    def observe(end):
        return (
            """if matches!(recording,Recording::Sparse) {
                history.observed.push(Step{start:now+offset,end:at_s,dt:step,rain_rate:water/dt,strips,mixing});
            }
            """
            + end
        )

    end = code.index("    pub async fn synchronized(")
    code = (
        sub(code[:end], "if !history.record(", observe("if !history.record("))
        + code[end:]
    )
    monitored = sub(resume, "if history.record(", observe("if history.record("))
    code += monitored + "\n" + (HERE / "check.rs").read_text() + variants(resume)
    p.write_text(code + "\n}\npub fn replay(){u3::run()}\n")
    (src.parent / "main.rs").write_text(
        "fn main(){wepp_forest_rs::continuous::hourly::replay()}\n"
    )


def build(w):
    dest = w / "bench/model"
    with tempfile.TemporaryDirectory(dir=w) as tmp:
        src = sources(Path(tmp))
        instrument(src)
        shutil.copytree(src.parent.parent, dest, dirs_exist_ok=True)
    compile_model(dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

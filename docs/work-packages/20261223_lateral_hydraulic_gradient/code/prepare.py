"""Append the experiment to the corresponding precision specialization in an archive."""

from pathlib import Path

src = Path("base/src/continuous/soil.rs").read_text()
part = src[
    src.index("    fn percolate_step") : src.index("    // Forest 86924d1f WATBAL")
]


def sub(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


part = sub(
    part,
    "fn percolate_step(&mut self, input: Depth, hourly: bool) -> Depth {",
    """fn timing(&mut self,input:Depth,kind:&str,n:usize) -> Depth {
    let hourly=true;""",
)
part = sub(
    part,
    "self.layers[0].st += top;",
    'let top=if kind=="surface"{input}else{top}; self.layers[0].st += top;',
)
part = sub(
    part,
    "for i in (0..self.layers.len()).rev() {",
    """for index in 0..self.layers.len() {
    let i=if kind=="forward" {index}else{self.layers.len()-1-index};""",
)
part = sub(
    part,
    "let sep = (86400. * fx * k).min(vv) / if hourly { 24. } else { 1. };",
    """let sep = if kind=="hourcap" || (kind=="internal" && !bottom) {
        (3600. * fx * k / n as Depth).min(vv)
    }else{ (86400. * fx * k).min(vv) / 24. / n as Depth };""",
)
start = src.index("    pub fn drain_hourly(")
chain = (
    src[start : src.index("\n}", start)]
    .replace("fn drain_hourly", "fn chain")
    .replace(
        "self.has_lateral_drainage_support(i)",
        "(i..self.layers.len()).all(|j| self.has_lateral_drainage_support(j))",
    )
)
assert chain.count("all(|j|") == 2
probe = Path("probe/src/continuous/soil.rs")
probe.write_text(
    src
    + "\n#[cfg(test)]\nimpl Column {\n"
    + part
    + "\n"
    + chain
    + "\n}\n#[cfg(test)]\nmod hydraulic_study {use super::*;\n"
    + "\n".join(
        Path("code/" + f + ".rs").read_text() for f in ["study", "more", "bench"]
    )
    + "\n}\n"
)

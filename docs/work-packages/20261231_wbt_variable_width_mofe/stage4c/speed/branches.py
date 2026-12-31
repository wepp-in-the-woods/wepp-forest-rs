"""Count branches and exact repeats within each wave step in a scratch bound build."""

import sys
from pathlib import Path

root = Path(sys.argv[1])
file = root / "src/continuous/wave.rs"
source = file.read_text()
marker = "let mut solve = reuse_ponded_depth(ponded_depth);"
assert source.count(marker) == 1
file.write_text(source.replace(marker, marker + "\n            crate::event::ponding::reset_key();"))

file = root / "src/event/ponding.rs"
source = file.read_text()
markers = [
    ("    if g >= limit", """
    PROBE.with(|p| {
        let mut stats = p.borrow_mut();
        let key = [front, suction, g, limit].map(f64::to_bits);
        stats.0[0] += 1;
        if stats.1 == Some(key) { stats.0[1] += 1; }
        stats.1 = Some(key);
    });"""),
    ("        return g.min(limit);", "        tick(2);"),
    ("        return limit;", "        tick(3);"),
    ("        return d;", "        tick(4);"),
    ("    let mut v = d;", "    tick(5);"),
    ("        let change =", "        tick(6);"),
    ("    let target = crate::infiltration", "    tick(7);"),
]
for marker, fragment in markers:
    assert source.count(marker) == 1
    source = source.replace(marker, fragment + "\n" + marker)
file.write_text(source + """
#[derive(Default)]
struct Stats([u64;8], Option<[u64;4]>);
impl Drop for Stats {
    fn drop(&mut self) { eprintln!("INCREMENTS {:?}", self.0); }
}
thread_local! { static PROBE: std::cell::RefCell<Stats> = Default::default(); }
fn tick(i: usize) { PROBE.with(|p| p.borrow_mut().0[i] += 1); }
pub(crate) fn reset_key() { PROBE.with(|p| p.borrow_mut().1 = None); }
""")

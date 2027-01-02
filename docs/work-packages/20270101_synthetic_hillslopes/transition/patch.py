"""Apply the experiment only to an extracted source tree."""

import sys
from pathlib import Path

base = Path("src/continuous")
release = sys.argv[1:] != []
driver = base / "driver.rs"
d6 = base / "d6.rs"
route = base / "hourly/connected.rs"


def replace(path, old, new):
    s = path.read_text()
    assert s.count(old) == 1, old
    path.write_text(s.replace(old, new))


replace(
    driver,
    "d6::Line::new(planes.len(), variable_width)",
    "d6::Line::new(planes.len(), variable_width || planes.len() > 1)",
)
rules = {
    "rain": "water > 0.",
    "flow": "mineral > 0. && partition.direct[h] > 0.",
    "entry": "soil > 0.",
    "room": "soil > 0. && soil * work.room.len() as f64 >= work.room.iter().sum::<f64>()",
}
rules["carry"] = rules["flow"]
rules["space"] = rules["room"]
if release:
    if sys.argv[1] in {"carry", "space"}:
        replace(d6, "r.0.set(0);", "r.0.set(r.0.get() >> 24);")
    condition = rules[sys.argv[1]]
else:
    condition = (
        "match crate::continuous::d6::TEST.0.as_str() {"
        + "".join(f'"{k}" => {v},' for k, v in rules.items())
        + "_ => false,}"
    )
replace(
    d6,
    "    pub fn trigger(&self, hour: usize) {",
    """    pub fn extend(&self, hour: usize) {
        self.0.set(self.0.get() | (1 << hour));
    }

    pub fn trigger(&self, hour: usize) {""",
)
replace(
    route,
    "clock.trigger(h + 1);\n                }",
    """clock.trigger(h + 1);
                } else if refined && ("""
    + condition
    + """) {
                    clock.extend(h + 1);
                }""",
)
if release:
    sys.exit()

replace(
    d6,
    "r.0.set(0);",
    'r.0.set(if matches!(TEST.0.as_str(), "carry" | "space") { r.0.get() >> 24 } else {0});',
)

replace(
    d6,
    "impl Refinement {",
    """
pub static TEST: std::sync::LazyLock<(String,usize,usize)> = std::sync::LazyLock::new(|| {
    let text = std::fs::read_to_string("experiment").unwrap();
    let mut fields = text.split_whitespace();
    (fields.next().unwrap().to_owned(),fields.next().unwrap().parse().unwrap(),fields.next().unwrap().parse().unwrap())
});
pub static DAY: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
pub fn selected() -> bool { DAY.load(std::sync::atomic::Ordering::Relaxed) == TEST.1 }
pub fn trial(hour:usize, name:&str) -> bool { selected() && hour == TEST.2 && TEST.0 == name }
impl Refinement {""",
)
replace(
    d6,
    "self.0.get() & (1 << hour) != 0",
    'self.0.get() & (1 << hour) != 0 || trial(hour, "force") || trial(hour,"freeze")',
)
replace(d6, "0b11 << hour", '(if TEST.0 == "extra" { 0b111 } else { 0b11 }) << hour')
replace(
    d6,
    "if exchanges == 1 { STEPS } else { 2 }",
    'if exchanges == 1 { if trial(hour,"steps") { 12 } else { STEPS } } else { 2 }',
)
replace(
    driver,
    "line.advance_day(&mut tasks)?;",
    """d6::DAY.store(day_index+1, std::sync::atomic::Ordering::Relaxed);
            line.advance_day(&mut tasks)?;
            let mask = (0..24).fold(0u32,|bits,h|bits | (u32::from(line.exchanges(h)>1)<<h));
            eprintln!("A,{day_index},{mask}");""",
)
replace(
    driver,
    "let event = volume > 0.;",
    """eprintln!("M,{day_index},{det},{dep},{mass}");
                    let event = volume > 0.;""",
)
replace(
    base / "hourly.rs",
    "struct SurfaceLink<'a> {",
    "struct SurfaceLink<'a> {\n    pub index: usize,",
)
replace(d6, "inbox: &self.arrivals[index],", "index, inbox: &self.arrivals[index],")
replace(
    route,
    "use crate::continuous::wave::Face;",
    "use crate::continuous::wave::Face;\nuse crate::continuous::d6::{selected,trial};",
)
replace(
    route,
    "            if active {",
    """            let room = || work.room.iter().sum::<f64>() / work.room.len() as f64 * area;
            let before = if selected() { room() } else {0.};
            let start_entry = soil;
            let start_q = partition.direct[h];
            if active {""",
)
replace(
    route,
    "let end_hour = j + 1 == STEPS;",
    """if selected() {
                let after = work.room.iter().sum::<f64>() / work.room.len() as f64 * area;
                let stored = surface.mean();
                eprintln!("S,{},{h},{j},{refined},{before},{after},{},{},{},{},{},{},{}",link.index,net*mineral*area,direct,clean/STEPS as f64,(soil-start_entry)*area,(partition.direct[h]-start_q)*area,(stored.mobile_m+stored.retained_m)*area,rock*area);
            }
            let end_hour = j + 1 == STEPS;""",
)
replace(
    route,
    "update_room(&mut work.room, room);",
    'if !trial(h,"freeze") {update_room(&mut work.room, room);}',
)
needle = "transfer.direct_m2 = partition.direct.map(|x| x * f64::from(length));"
replace(
    driver,
    needle,
    """if d6::selected() {
                    let trace = history.as_ref().unwrap();
                    let a = f64::from(area);
                    for h in 0..24 {
                        eprintln!("H,{index},{h},{},{},{},{}",trace.returns_m3[h],lateral_in[h],lateral_out[h],a);
                    }
                }
                """
    + needle,
)

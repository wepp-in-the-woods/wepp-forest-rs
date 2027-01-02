"""Apply only within the archived scratch build after I0 and I1 observations."""

from pathlib import Path

src = Path("src/continuous")


def change(name, a, b):
    p = src / name
    s = p.read_text()
    assert s.count(a) == 1, a
    p.write_text(s.replace(a, b))


# One six-element hillslope per process, one model thread. No production switches.
clock = """
use std::sync::{LazyLock, atomic::{AtomicUsize,Ordering}};
pub(super) static DAY: AtomicUsize = AtomicUsize::new(0);
pub(super) fn day() -> usize { DAY.load(Ordering::Relaxed) }
static RUN: LazyLock<[usize; 8]> = LazyLock::new(|| {
    let cfg=std::fs::read_to_string("experiment").unwrap();
    cfg.split_whitespace().map(|s|s.parse::<usize>().unwrap()).collect::<Vec<_>>().try_into().unwrap()
});
pub(super) fn inside(h:usize) -> bool {
    let t=24*(day()-1)+h;
    (RUN[0]..RUN[1]).contains(&t)
}
fn requested(h:usize) -> usize { if inside(h) { RUN[2] } else { RUN[3] } }
pub(super) fn faces() -> usize { if day()==7 { RUN[5] } else { 6 } }
pub(super) fn update(i:usize,h:usize) -> bool {
    !inside(h) || RUN[6] & (1<<i) != 0
}
"""
change("d6.rs", "const STEPS: usize = 8;", clock + "\nconst STEPS: usize = 8;")
change(
    "driver.rs",
    "            line.advance_day(&mut tasks)?;",
    """            d6::DAY.store(julian as usize, std::sync::atomic::Ordering::Relaxed);
            line.advance_day(&mut tasks)?;""",
)
change(
    "d6.rs",
    "    pub fn active(&self, hour: usize) -> bool {",
    """    pub fn count(&self,hour:usize)->usize {
        let forced=requested(hour);
        if forced!=0 { forced } else if self.active(hour) { 6 } else { 1 }
    }
    pub fn active(&self, hour: usize) -> bool {""",
)
change(
    "d6.rs",
    "refinement: variable_width.then(Refinement::default)",
    "refinement: Some(Refinement::default())",
)
change(
    "d6.rs",
    "fn new(count: usize, variable_width: bool)",
    "fn new(count: usize, _variable_width: bool)",
)
change("d6.rs", "self.refinement.is_some()", "RUN[7]!=0")
change(
    "d6.rs",
    """        if self.refinement.as_ref().is_some_and(|r| r.active(hour)) {
            crate::pass_day::PER_HOUR
        } else {
            1
        }""",
    """        self.refinement.as_ref().unwrap().count(hour)""",
)
change(
    "d6.rs",
    "let steps = if exchanges == 1 { STEPS } else { 2 };",
    """let steps = if inside(hour) && RUN[4]!=0 {
                assert_eq!(RUN[4]%exchanges,0);
                RUN[4]/exchanges
            } else if exchanges == 1 { STEPS } else { 2 };""",
)
change(
    "hourly.rs",
    "pub(super) struct SurfaceLink<'a> {",
    "pub(super) struct SurfaceLink<'a> {\n    pub index:usize,",
)
change("d6.rs", "inbox: &self.arrivals[index],", "index, inbox: &self.arrivals[index],")
# The existing supply and routing loops use equal finite-volume intervals.
# Only vary the count on Jan 7. Retain ten-minute pass bins and hourly erosion.
f = "hourly/connected.rs"
change(
    f,
    """const STEPS: usize = crate::pass_day::PER_HOUR;
const DT: f64 = HOUR / STEPS as f64;""",
    "use crate::continuous::d6;",
)
change(f, "dated: Option<[f64; STEPS]>", "dated: Option<Vec<f64>>")
change(f, "get_or_insert([0.; STEPS])", "get_or_insert_with(||vec![0.; STEPS])")
for anchor in [
    "let mut hours = std::array::from_fn(|_| Supply::default());",
    "let mut work = Workspace::new(vec![storage; surface.len()]);",
]:
    change(
        f,
        "\n    " + anchor,
        """
    #[allow(non_snake_case)] let STEPS=d6::faces();
    #[allow(non_snake_case)] let DT=HOUR/STEPS as f64;
    """
        + anchor,
    )
change(
    f,
    "let refined = link.refinement.is_some_and(|r| r.active(h));",
    """let exchanges=link.refinement.unwrap().count(h);
        assert_eq!(STEPS%exchanges,0);
        let refined = exchanges>1;""",
)
change(f, "if !refined && !end_hour {", "if (j+1) % (STEPS/exchanges)!=0 {")
change(
    f,
    "block + bypass * mineral / STEPS as f64",
    "block + bypass * mineral / exchanges as f64",
)
change(
    f,
    "            if active {",
    """            let trace=d6::day()==7 && (6..13).contains(&h);
            let volume=|r:&[f64]| area*r.iter().sum::<f64>()/r.len() as f64;
            let available=if trace {volume(&work.room)} else {0.};
            let before=soil;
            let out=partition.direct[h];
            if active {""",
)
change(
    f,
    "            let end_hour = j + 1 == STEPS;",
    """            if trace {
                eprintln!("B,{h},{j},{},{STEPS},{available},{},{},{},{},{}",link.index,net*area,
                    direct+clean/STEPS as f64,(soil-before)*area,(partition.direct[h]-out)*area,volume(&work.room));
            }
            let end_hour = j + 1 == STEPS;""",
)
change(
    f,
    "                    update_room(&mut work.room, room);",
    """                    if d6::update(link.index,h) {
                        update_room(&mut work.room, room);
                    }""",
)
change(
    f,
    "            block = 0.;",
    """            if trace {
                eprintln!("X,{h},{j},{},{}",link.index,volume(&work.room));
            }
            block = 0.;""",
)
change(
    "driver.rs",
    "                    pending.0 += lat;",
    """                    if julian==7 && (6..13).contains(&h) {
                        let space:f64=column.layers.iter().take(2).map(|l|
                          (f64::from(l.ul)-f64::from(l.ice)-f64::from(l.st)).max(0.)).sum();
                        eprintln!("T,{h},{index},{},{},{},{},{},{}",supply*a,space*a*mineral,
                            soil::stock(column)*a*mineral,f64::from(lat)*a,f64::from(ret)*a,b.deep*a*mineral);
                    }
                    pending.0 += lat;""",
)
# Restrict bulky diagnostics to the same 14-day evaluation window as H and E.
change(
    "erosion.rs",
    "    if DISTRIBUTED {\n        let scale=duration",
    "    if DISTRIBUTED && crate::continuous::d6::day()<=14 {\n        let scale=duration",
)
change(
    "erosion/timed/distributed.rs",
    'eprintln!("P,{},{},{h},{idx},{dt}",source.1,source.0);',
    'if source.1<=14 { eprintln!("P,{},{},{h},{idx},{dt}",source.1,source.0); }',
)

"""Generate the experimental standard hourly driver in scratch."""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from build import replace_span, sub
from panel import digest

ARCH = Path("/workdir/scratch/forest-coupled.JQmX9iGq")


def build(w):
    m = w / "model"
    if not m.exists():
        shutil.copytree(
            ARCH / "candidate/model", m, ignore=shutil.ignore_patterns("target")
        )
    folder = m / "src/continuous"
    src = ARCH / "candidate/model/src/continuous"
    assert (
        digest(src / "coupled_soil.rs")
        == "13c64a510cc0fdb5d9094728308bde37dc74b99913010e19ba1e7d1bcc4780ff"
    )
    for name, clones in {
        "daily_et": ["DailyEt"],
        "annual": ["Annual"],
        "perennial": ["TemperatureHistory", "Perennial"],
        "plant": ["Plant", "ResidueCover"],
        "winter": ["Snow"],
        "frost": ["Frost"],
        "tillage": ["TilledLayer", "SoilState"],
    }.items():
        p = folder / (name + ".rs")
        s = (src / p.name).read_text()
        for ident in clones:
            s = clone(s, "struct " + ident + " {")
        p.write_text(s)
    for rel, ident in [
        ("../event.rs", "struct Surface {"),
        ("wq/mod.rs", "enum Residue {"),
    ]:
        (folder / rel).write_text(clone((src / rel).read_text(), ident))
    s = (src / "coupled_soil.rs").read_text()
    for typ in ["struct Column {", "enum BottomBoundary {"]:
        s = clone(s, typ)
    s = (
        s.replace("l.st=b.state[i];", "l.st=b.state[i] as Depth;")
        .replace("self.early[i]=b.total[i];", "self.early[i]=b.total[i] as Depth;")
        .replace("        b.deep\n", "        b.deep as Depth\n")
    )
    s = sub(
        s,
        "assert!(input >= 0. && area > 0.);",
        "if input<0. {self.withdraw_hourly(-f64::from(input)).unwrap();} assert!(area>0.);",
    )
    s = sub(
        s, "    n: usize,\n    area: f64,", "    pub(super) n: usize,\n    area: f64,"
    )
    s = sub(
        s,
        "    total: Bin,\n    deep: f64,",
        "    pub(super) total: Bin,\n    pub(super) deep: f64,",
    )
    s = sub(
        s,
        "integrated: bool, flux:bool) -> f64",
        "integrated: bool, flux:bool, blocked:&[bool]) -> f64",
    )
    s = sub(
        s,
        "c.smooth[i]=integrated && allowed",
        "c.smooth[i]=integrated && !blocked[x] && allowed",
    )
    s = sub(
        s, "    area: f64,\n    dz: Bin,", "    pub(super) area: f64,\n    dz: Bin,"
    )
    (folder / "soil.rs").write_text(s)
    s = (src / "driver.rs").read_text()
    s = replace_span(
        s,
        "struct Link",
        "/// Depths in m",
        """use std::cell::RefCell;
#[derive(Default)]
struct Audit{rate:f64,worst:f64,net:f64,supply:f64,ret:f64,volume:f64}
"""
        + "async fn barrier"
        + (src / "scheduled.rs")
        .read_text()
        .split("async fn barrier")[1]
        .split("async fn exchange")[0],
    )
    s = clone(clone(s, "struct PlaneState {"), "struct PreparedDay<'a> {")
    s = sub(s, "let route = move |", "let route = async move |")
    s = replace_span(
        s,
        "                          transfer: &mut Transfer,",
        "            let PlaneState {",
        """                          early:&RefCell<Transfer>,late:&RefCell<(&mut Transfer,&mut f64)>,
                          station:&RefCell<soil::Batch>,guess:[f32;24],actual:&mut [f32;24],audit:&RefCell<Audit>|
              -> Result<Daily, Box<dyn Error>> {
            let mut front=early.take();
            let transfer=&mut front;
            let inverse_origin=&mut 0.;
""",
    )
    s = replace_span(
        s,
        "            let lateral_in =",
        "            // Only commit",
        """            let mut donors=[[0.;10];24];
            let entered=0.;
            let mut post=|_:usize,_:f64|->Result<f64,String>{ unreachable!() };
            assert!(!transfer.routed && contour.is_none() && !furrow_day && irrigation==0. && phase.pipe.is_none());
""",
    )
    s = replace_span(
        s,
        "            let substeps =",
        "                if hour + 1 == substeps",
        (HERE / "submit.rs").read_text(),
    )
    s = replace_span(
        s,
        "                if let Some((y,j,i))=link.day",
        "            let Drainage {",
        """                let evap=pre_et-column.layers.iter().map(|l|f64::from(l.st)).sum::<f64>();
                let flux=column.drain_link(&mut donors[hour],daily_fin,gradient,length,None);
                drainage.post(hour,flux,area,false);
                let closing=column.layers.iter().map(|l|f64::from(l.st)).sum::<f64>();
                let gap=opening_soil+f64::from(hour_input)+incoming/f64::from(area)-outgoing-basal-evap-f64::from(flux.1)-closing;
                let mut a=audit.borrow_mut();
                a.worst=a.worst.max(gap.abs());
                a.net+=gap*f64::from(area);
                a.supply+=f64::from(hour_input)*f64::from(area);
                a.ret+=f64::from(flux.1)*f64::from(area);
                a.volume+=outgoing*f64::from(area);
            }
            *actual=drainage.return_depths;
            let mut held=late.borrow_mut();
            let (transfer,inverse_origin)=&mut *held;
            let (transfer,inverse_origin)=(&mut **transfer,&mut **inverse_origin);
            let subsurface_runon=transfer.lateral_volume/area;
            let lateral_in=transfer.hourly_volume;
""",
    )
    s = replace_span(
        s,
        "                transfer.widths=",
        "                transfer.post_hourly(",
        "",
    )
    s = replace_span(s, "            let before_draw:", "            let water =", "")
    s = replace_span(
        s,
        '            {\n                use std::fmt::Write;\n                let mut row = format!("ROOT,',
        "            annual_state.carry =",
        "",
    )
    s = replace_span(
        s,
        "        let mut transfer = Transfer {",
        "        if let Some(opening) = opening {",
        (HERE / "day.rs").read_text(),
    )
    s = sub(
        s,
        "    let mut ledger = audit::Ledger::default();",
        '    let integrated=std::path::Path::new("discharge").exists();\n    let mut ledger = audit::Ledger::default();',
    )
    s = sub(
        s,
        "    let integrated=std::path",
        '    let fallback=Path::new("fallback").exists();\n    let integrated=std::path',
    )
    s = sub(
        s,
        "        let opening = distributed.then(|| {",
        "        let before:Vec<_>=planes.iter().map(|p|stock(&p.state,f64::from(p.area_m2))).collect();\n        let opening = distributed.then(|| {",
    )
    (folder / "driver.rs").write_text(s)


def clone(s, ident):
    idx = s.rindex("\n", 0, s.index(ident)) + 1
    return s[:idx] + "#[derive(Clone)]\n" + s[idx:]


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

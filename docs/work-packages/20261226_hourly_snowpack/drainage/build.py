"""Instrument the contact model in an isolated copy. Only these decks have been checked."""

import subprocess
import sys
from pathlib import Path
from shutil import copytree, ignore_patterns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "contacts"))
from observe import amend


def observe_roots(driver):
    source = driver.read_text()
    capture = "            let water = super::uptake::water_use("
    report = "            annual_state.carry = water.carry.into();"
    assert source.count(capture) == source.count(report) == 1
    source = source.replace(
        capture,
        """            let before_draw: Vec<_> = column.layers.iter().map(|l|l.st).collect();
"""
        + capture,
    )
    source = source.replace(
        report,
        """            {
                use std::fmt::Write;
                let mut row = format!("ROOT,{},{},{},{},{},{},{},{},{},{},{},{}",d.year,julian,index+1,
                    area, crop.residue_line[5],plant.root,plant.lai,ep,plant_int,water.et,water.carry,water.stress);
                for (l,pre) in column.layers.iter().zip(before_draw) {
                    write!(row,",{},{},{},{},{},{},{}",l.dz,pre,l.st,l.ice,l.fc,l.threshold,l.ul).unwrap();
                }
                eprintln!("{row}");
            }
"""
        + report,
    )
    driver.write_text(source)


def build(observer, work):
    root = work / "model"
    copytree(observer / "model", root, ignore=ignore_patterns("target"))
    src = root / "src/continuous"
    soil = src / "soil.rs"
    driver = src / "driver.rs"
    amend(
        soil,
        "pub struct Column {",
        (HERE / "flux.rs.in").read_text()
        + """
pub struct Column {
    geom: Depth,
    early: [Depth;10],""",
    )
    amend(
        soil,
        "            flows: None,",
        """            geom: 0.,
            early: [0.;10],
            flows: None,""",
    )
    amend(
        soil,
        "    pub fn percolate(&mut self, input:",
        """    pub(super) fn prepare_hour(&mut self, slope:f32, length:f32) {
        self.geom = 3600. * sin(atan(slope)) as Depth / length as Depth;
        self.early = [0.;10];
        assert!(self.flows.is_none());
    }
    pub fn percolate(&mut self, input:""",
    )
    amend(
        soil,
        "            if let Some(log) = &mut self.flows\n                && sep > 0.",
        """            let sep = if hourly && matches!(trial(), Trial::Joint | Trial::Power | Trial::Room) {
                let v = if bottom {sep} else if trial()==Trial::Room {
                    let lower=&self.layers[i+1];
                    (3600. * fx * k).min((lower.ul as Depth - lower.ice - lower.st).max(0.))
                } else {3600. * fx * k};
                let side = lateral_share(l,self.geom,v).min(vv);
                self.early[i] = side;
                self.layers[i].st -= side;
                v.min(vv-side)
            } else {sep};
            if let Some(log) = &mut self.flows
                && sep > 0.""",
    )
    text = soil.read_text()
    start = text.index(
        "        let mut transmissivity", text.index("pub fn drain_link(")
    )
    end = text.index("        let l = &mut self.layers[0];", start)
    amend(
        soil,
        text[start:end],
        """        assert!(pipe.is_none());
        let _ = (slope,length);
        let mut lateral = 0.;
        for i in 0..self.layers.len() {
            let side = match trial() {
                Trial::Local if !self.has_lateral_drainage_support(i) => 0.,
                Trial::Local | Trial::Open => {
                    let side=lateral_share(&self.layers[i],self.geom,0.);
                    self.layers[i].st -= side;
                    side
                }
                Trial::Joint | Trial::Power | Trial::Room => self.early[i],
            };
            draw_by_layer[i]=f64::from(side);
            lateral += side;
        }
""",
    )
    amend(soil, "(lateral - left, surface, tile)", "(lateral, surface, 0.)")
    for indent, idx in [(16, "h"), (20, "hour")]:
        key = " " * indent + f"deep += link.receive({idx},"
        amend(
            driver, key, " " * indent + "column.prepare_hour(gradient,length);\n" + key
        )
    observe_roots(driver)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "-j", "30"], cwd=root, check=True
    )


if __name__ == "__main__":
    build(*(Path(s).resolve() for s in sys.argv[1:]))

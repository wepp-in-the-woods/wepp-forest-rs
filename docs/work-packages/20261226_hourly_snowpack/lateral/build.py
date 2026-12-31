"""Apply the two observers to a fresh scratch source tree."""

import runpy
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
runpy.run_path(str(here.parent / "n5/instrument.py"))
subprocess.run(
    ["git", "apply", str(here.parent / "partial/profile.patch")],
    cwd=root,
    check=True,
)
src = root / "src/continuous"
mod = src / "mod.rs"
soil = src / "soil.rs"
driver = src / "driver.rs"


def edit(path, old, new):
    s = path.read_text()
    assert s.count(old) == 1, old
    path.write_text(s.replace(old, new))


edit(
    mod,
    "    hourly_volume: [f64; 24],",
    "    hourly_volume: [f64; 24],\n    donors: [[f64;10];24],",
)
edit(
    soil,
    "    pub fn drain_hourly(\n        &mut self,\n",
    """    pub fn drain_hourly(&mut self, daily_fin: Depth, slope: f32, length: f32, pipe: Option<&super::tile::Pipe>) -> (Depth,Depth,Depth) {
        self.drain_link(&mut [0.;10],daily_fin,slope,length,pipe)
    }

    pub fn drain_link(
        &mut self,
        draw_by_layer: &mut [f64;10],
""",
)
edit(
    soil,
    "            l.st -= draw;\n            left -= draw;",
    "            draw_by_layer[i]=f64::from(draw);\n            l.st -= draw;\n            left -= draw;",
)
edit(driver, "use super::*;", "use super::*;\n" + (here / "probe.rs").read_text())
edit(
    driver,
    "            let lateral_in = transfer.hourly_volume.map(|v| v as Depth);",
    """            let lateral_in = transfer.hourly_volume.map(|v| v as Depth);
            static MODE:std::sync::OnceLock<bool>=std::sync::OnceLock::new();
            let enabled=*MODE.get_or_init(||match std::fs::read_to_string("inflow").unwrap().trim(){
                "same"=>true, "top"=>false,_=>panic!("scratch treatment")});
            let mut donors=[[0.;10];24];
            let day=matches!((d.year,julian),(1994,299..=300)|(1999,329)|(1997,1)).then_some((d.year as i32,julian as i32,index+1));
            let link=Link{volumes:&transfer.donors,area:area as Depth,enabled,day};""",
)
edit(
    driver, "column.percolate(supply as Depth", "link.receive(h,column,supply as Depth"
)
edit(driver, "column.percolate(hour_input)", "link.receive(hour,column,hour_input)")
edit(
    driver, "column.drain_hourly(entered,", "column.drain_link(&mut donors[h],entered,"
)
edit(
    driver,
    "column.drain_hourly(daily_fin,",
    "column.drain_link(&mut donors[hour],daily_fin,",
)
edit(
    driver,
    "                drainage.post(h, flux,",
    "                link.record(h,column,&mut donors[h],flux);\n                drainage.post(h, flux,",
)
edit(
    driver,
    "                // Daily WATBAL posts return",
    "                assert!(hourly_balance);\n                link.record(hour,column,&mut donors[hour],flux);\n                // Daily WATBAL posts return",
)
edit(
    driver,
    "                transfer.post_hourly(",
    "                transfer.donors=donors;\n                transfer.post_hourly(",
)
subprocess.run(
    ["cargo", "build", "--locked", "--release", "-j", "24"], cwd=root, check=True
)

"""Instrument a private copy of the prior study executable."""

import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
soil = root / "src/continuous/soil.rs"
driver = root / "src/continuous/driver.rs"


def edit(path, old, new):
    s = path.read_text()
    assert s.count(old) == 1, old
    path.write_text(s.replace(old, new))


edit(
    driver,
    "        + s.event.transit.volume()",
    "        + s.event.transit.volume() + s.carry_link.iter().sum::<f64>()",
)
edit(
    soil,
    "        let mut conducting_depth = 0.;",
    "        let mut parts=[0. as Depth;10];\n        let mut conducting_depth = 0.;",
)
edit(
    soil,
    "                transmissivity += l.lateral_k as Depth",
    "                parts[i] = l.lateral_k as Depth",
)
edit(
    soil,
    "                    * l.dz as Depth;\n            }\n        }\n        let lateral = if conducting_depth",
    "                    * l.dz as Depth;\n                transmissivity+=parts[i];\n            }\n        }\n        let lateral = if conducting_depth",
)
s = soil.read_text()
start = s.index("        let mut left = lateral;", s.index("pub fn drain_link"))
end = s.index("            if let Some(log)", start)
soil.write_text(
    s[:start]
    + (here / "draw.rs.in").read_text()
    + s[end:]
    + "\n"
    + (here / "arms.rs").read_text()
)
edit(driver, "struct PlaneState {", "struct PlaneState {\n    carry_link: [f64;10],")
edit(
    driver,
    "        let state = PlaneState {",
    "        let state = PlaneState {\n            carry_link:[0.;10],",
)
edit(driver, "struct Link<'a> {", "struct Link<'a> {\n    sent: &'a [[f64;10];24],")
edit(
    driver,
    "let surface = if self.enabled && input > 0. {\n            combined - (input as Depth / self.area)",
    "let sent = self.sent[h].iter().sum::<f64>();\n        let surface = if self.enabled && sent > 0. {\n            combined - (sent as Depth / self.area)",
)
s = driver.read_text()
start = s.index("            static MODE:std::sync::OnceLock")
end = s.index("            let mut donors=", start)
driver.write_text(
    s[:start]
    + """            let enabled=true;
            let mut arrivals=transfer.donors;
            let start_link=state.carry_link.iter().sum::<f64>();
            if soil::treatment().1 {
                arrivals.rotate_right(1);
                std::mem::swap(&mut arrivals[0], &mut state.carry_link);
            }
            let end_link=state.carry_link.iter().sum::<f64>();
            if index>0 && soil::treatment().1 {
                let sent=transfer.donors.iter().flatten().sum::<f64>();
                let received=arrivals.iter().flatten().sum::<f64>();
                eprintln!("Q,{},{julian},{index},{start_link},{sent},{received},{end_link}",d.year);
            }
"""
    + s[end:]
)
edit(
    driver,
    "Link{volumes:&transfer.donors,",
    "Link{sent:&transfer.donors,volumes:&arrivals,",
)
edit(
    driver,
    "                    initial_soil,\n                    soil::stock(column),",
    "                    initial_soil + start_link / a,\n                    soil::stock(column) + end_link / a,",
)
subprocess.run(
    ["cargo", "build", "--locked", "--release", "-j", "28"], cwd=root, check=True
)

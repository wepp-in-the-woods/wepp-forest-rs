"""Call the archived synchronized wave with recorded replies at fixed morning states."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiment import GROUP, HERE, compile_model, launch, sub


def build(w, diagnostic=None):
    m = w / "probe/model"
    shutil.copytree(GROUP / "model", m, ignore=shutil.ignore_patterns("target"))
    src = m / "src/continuous"
    for file in ["supply", "matrix"]:
        with (src / "hourly.rs").open("a") as f:
            f.write("\n" + (HERE / (file + ".rs")).read_text())
    # Log intake alongside each strip's existing mobile and outgoing depths.
    p = src / "wave.rs"
    code = sub(
        p.read_text(),
        "pub(super) struct Strip {",
        "pub(super) struct Strip { pub probe_entry:f64,",
    )
    p.write_text(sub(code, "*strip = Strip {", "*strip = Strip { probe_entry:f.entry,"))
    for p in src.rglob("timed.rs"):
        if "water: Strip {" in p.read_text():
            p.write_text(
                p.read_text().replace(
                    "water: Strip {", "water: Strip { probe_entry:0.,"
                )
            )
    with (src / "wave.rs").open("a") as f:
        f.write(
            "\nimpl Wave {pub fn u12_retained(n:usize,v:f64)->Self{let mut w=Self::new(n);for c in &mut w.cells{c.retained_m=v;}w}}\n"
        )
    p = src / "scheduled.rs"
    code = sub(
        p.read_text(),
        "            let post=async |h:usize, supply:f64| -> f64 {",
        """            let mut rooms=[0.;24];
            let post=async |h:usize, supply:f64| -> f64 {""",
    )
    code = sub(
        code,
        """                column
                    .layers
                    .iter()
                    .take(2)
                    .map(|l| (f64::from(l.ul) - f64::from(l.ice) - f64::from(l.st)).max(0.))
                    .sum()
            };""",
        """                rooms[h]=column.layers.iter().take(2).map(|l| (f64::from(l.ul) - f64::from(l.ice) - f64::from(l.st)).max(0.)).sum();
                rooms[h]
            };""",
    )
    code = sub(
        code,
        "            let (rows,mut storm,mut q)=(rows,storm,q);",
        """            if d.year==1997 && julian==2 && (16..=18).contains(&(index+1)) {
                assert!(melt_event);
                let plane=event::ponding::Plane{ks:ks.into(),percolation:0.,suction:suction.max(0.).into(),depression:depression.into(),length:flow_length,alpha:flow_alpha};
                hourly::probe(index+1,state.event.surface.clone(),plane,capacity.into(),melt_rates,net.into(),area.into(),rooms).await;
            }
            let (rows,mut storm,mut q)=(rows,storm,q);""",
    )
    p.write_text(code)
    p = src / "driver.rs"
    code = sub(
        p.read_text(),
        "                let split = if let Some(day) = timed_day {",
        """                if d.year==1997 && julian==2 && (16..=18).contains(&(index+1)) && transfer.surface_volume==0. {
                    assert!(melt_event && fin>=0. && direct==0.);
                    hourly::standard_probe(index+1,&rows,&shape,duration,interception,fin,&hourly,melt_rates,throughfall,length,area);
                }
                let split = if let Some(day) = timed_day {""",
    )
    p.write_text(code)
    if diagnostic:
        diagnostic(src)
    compile_model(m)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    build(w)
    with ThreadPoolExecutor(2) as pool:
        codes = list(
            pool.map(lambda m: launch(w / "probe", "local", "blackwood", 101, m), "SD")
        )
        if any(codes):
            raise RuntimeError(codes)

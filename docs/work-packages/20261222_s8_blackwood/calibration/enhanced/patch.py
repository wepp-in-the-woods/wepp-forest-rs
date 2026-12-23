"""Make private, single-threaded event forks using the S8 scratch experiment."""

import subprocess
import sys
from pathlib import Path

ed = Path(__file__).resolve().parent
root = Path(sys.argv[2]).resolve()
target = root / "src/continuous"
subprocess.run([sys.executable, ed / "extract.py", sys.argv[1], target], check=True)
patch = (ed.parent / "mc4/hillslopes/friction.patch").read_text()
snapshot = patch.split("+++ b/src/continuous/snapshot.rs\n")[1].split(
    "--- a/src/continuous/driver.rs"
)[0]
s = "\n".join(line[1:] for line in snapshot.splitlines() if line.startswith("+"))
s = s[: s.index("pub(super) fn alpha")] + s[s.index("pub(super) fn branch") :]
s = (
    s.replace("branch()", "branch(year:i32)")
    .replace("[1,4,16]", "[1,10,20,60]")
    .replace(
        'eprintln!("BRANCH',
        'START.set(Some(std::time::Instant::now())); eprintln!("BRANCH',
    )
)
s = (
    s[: s.index("    // Everything after")]
    + """    if year==2018 { std::process::exit(0); }
    Ok(())
}
thread_local!{pub static START:std::cell::Cell<Option<std::time::Instant>>=const{std::cell::Cell::new(None)};}
"""
)
(target / "snapshot.rs").write_text(s)


def edit(file, changes):
    p = target / file
    s = p.read_text()
    for a, b in changes:
        assert s.count(a) == (2 if a.strip() == "mixing: Vec<Mixing>," else 1), (
            file,
            a,
        )
        s = s.replace(a, b, 1)
    p.write_text(s)


edit(
    "mod.rs",
    [
        (
            "mod solar;",
            "mod solar;\nmod snapshot;\n#[allow(dead_code)] mod friction;\n#[allow(dead_code)] mod hydraulics;",
        )
    ],
)
edit(
    "driver.rs",
    [
        (
            "        let d = &precipitation::weather(forcing_day, timed.as_ref());",
            """        let d = &precipitation::weather(forcing_day, timed.as_ref());
        if distributed && matches!((d.year,d.mon,d.day),(1996,12,29)|(2005,12,28)|(2018,4,4)){
            assert!(pass_id.is_some() && reports.is_none() && run.panel.is_empty());
            snapshot::branch(d.year)?;
        }""",
        ),
        (
            "                    let (day, rows, storm, q) = hourly::Timed::coupled(",
            """                    let factor=snapshot::factor();
                    hydraulics::set(gradient,plant.lai,plant.height,factor);
                    if factor>0 { eprintln!("SET {factor} {} {julian} {} {gradient} {} {} {flow_alpha}",d.year,index+1,plant.lai,plant.height); }
                    let (day, rows, storm, q) = hourly::Timed::coupled(""",
        ),
        (
            "            hill.completed(day_index + 1, final_day)?;\n        }",
            """            hill.completed(day_index + 1, final_day)?;
        }
        let m=snapshot::factor();
        if m>0 && matches!((d.year,d.mon,d.day),(1997,1,4)|(2006,1,3)|(2018,4,10)) {
            ledger.report();
            eprintln!("RESTARTS {} {m} {}",d.year,hydraulics::RESTARTS.get());
            std::fs::write(format!("done_{}_{m}",d.year),snapshot::START.get().unwrap().elapsed().as_secs_f64().to_string())?;
            return Ok(());
        }""",
        ),
    ],
)
edit("snapshot.rs", [("AtomicUsize::new(1)", "AtomicUsize::new(0)")])
edit(
    "hbp.rs",
    [
        (
            "        p.extend(state);",
            """        p.extend(state);
        let m=super::snapshot::factor();
        if m>0 && !padding {std::fs::write(format!("f{m}_{}_{slot}.bin",r.year),&p)?;}""",
        )
    ],
)
edit(
    "wave.rs",
    [
        ("    mixing: Vec<Mixing>,", "    mixing: Vec<Mixing>,\n    prior: Vec<f64>,"),
        (
            "            mixing: Vec::new(),",
            "            mixing: Vec::new(),\n            prior: Vec::new(),",
        ),
        (
            "            mixing,\n        } = work;",
            """            mixing, prior,
        } = work;
        let enhanced=super::hydraulics::current();
        let term=if enhanced.is_some(){prior.resize(self.len(),0.);super::friction::skin_rain_term(rain/dt)}else{0.};""",
        ),
        (
            "            let speed = 1.5 * alpha * (peak + rain * (left / dt)).sqrt();",
            """            let speed=if let Some(p)=enhanced {
                p.speed_limit(peak+rain*(left/dt),term)
            }else{1.5 * alpha * (peak + rain * (left / dt)).sqrt()};""",
        ),
        (
            "                    cell.retained_m = local;",
            "                    if enhanced.is_some(){prior[i]=0.;}\n                    cell.retained_m = local;",
        ),
        (
            "                let out = (alpha * mean_power(start, cell.mobile_m) * step / dx).min(cell.mobile_m);",
            """                let a=if let Some(p)=enhanced {
                    p.local(0.5*(start+cell.mobile_m),&mut prior[i],term,step/dx)
                }else{alpha};
                let out = (a * mean_power(start, cell.mobile_m) * step / dx).min(cell.mobile_m);""",
        ),
    ],
)

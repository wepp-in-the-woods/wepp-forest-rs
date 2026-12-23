"""Fork one generated history into paired four-day branches, in scratch only."""

import subprocess
import sys
from pathlib import Path

from schedule import old

w = Path(sys.argv[1]).resolve()
tree = w / "tree"
assert tree != Path.cwd().resolve() and (tree / "src/channel.rs").exists()
patch = (
    (old / "mc4/hillslopes/friction.patch")
    .read_text()
    .split("--- a/src/continuous/wave.rs")[0]
)
patch = patch.replace("[1,4,16]", "[2,3]").replace(
    "input / (factor as f32).sqrt()", "input"
)
subprocess.run(
    ["patch", "-p1", "--batch"], cwd=tree, input=patch, text=True, check=True
)


def edit(name, *pairs):
    f = tree / "src/continuous" / name
    s = f.read_text()
    for x, y in pairs:
        assert s.count(x) == 1, x
        s = s.replace(x, y)
    f.write_text(s)


edit(
    "snapshot.rs",
    (
        'if status!=0 {eprintln!("CHILD FAILED factor={m} status={status}");}',
        'assert_eq!(status,0,"child {m} failed");',
    ),
    (
        '// Everything after the shared lead is handled in three private children.\n    std::process::exit(if [2,3].iter().all(|m| std::path::Path::new(&format!("done_{m}")).is_file()){0}else{1});',
        "Ok(())",
    ),
)
with (tree / "src/continuous/snapshot.rs").open("a") as f:
    f.write(
        "pub fn event(y:i32,j:i32)->Option<(&'static str,usize,[f64;4])>{match(y,j){\n"
        + (w / "lookup").read_text()
        + """
    _=>None,
    }}
    pub fn parts(y:i32,j:i32)->Option<[f64;4]> {
        let (_,i,p)=event(y,j)?;
        if i>=2 || factor()==1 {return None;}
        let values=if factor()==2 {[1.;4]}else{p};
        let sum=values.iter().sum::<f64>();
        Some(values.map(|v|v/sum))
    }
"""
    )
edit(
    "driver.rs",
    (
        "let probe = distributed && d.year == 1997 && julian <= 4;",
        "let probe = distributed && snapshot::event(d.year,julian).is_some();",
    ),
    (
        'eprint!("PLANE,{factor},{julian},{}",index+1);',
        'eprint!("PLANE,{factor},{},{julian},{}",d.year,index+1);',
    ),
    (
        "if distributed && (d.year,d.mon,d.day) == (1997,1,1) {",
        "if distributed && matches!(snapshot::event(d.year,if (d.mon,d.day)==(1,1){1}else{julian+1}),Some((_,0,_))) {",
    ),
    (
        'if distributed && (d.year, julian)==(1997,4) {\n            ledger.report();\n            std::fs::write(format!("done_{}",snapshot::factor()),"ok")?;\n            return Ok(());',
        """if distributed && let Some((event,3,_))=snapshot::event(d.year,julian) {
            std::fs::write(format!("done_{event}_{}",snapshot::factor()),"ok")?;
            if snapshot::factor()!=1 || event=="oct21" {std::process::exit(0);}""",
    ),
    (
        "if frost.is_some() && !melt_event && overhead > 0. {",
        """let (shape,duration)=if !melt_event && natural>0. && let Some(parts)=snapshot::parts(d.year,julian) {
                let schedule=parts.into_iter().enumerate().map(|(i,f)|(((i+1)*21600) as f32,(f*f64::from(natural)/21600.) as f32)).collect::<Vec<_>>();
                (schedule,86400.)
            } else {(shape,duration)};
            if frost.is_some() && !melt_event && overhead > 0. {""",
    ),
)
edit(
    "winter.rs",
    (
        "        input\n    }\n\n    pub fn swe",
        """        if let Some(parts)=super::snapshot::parts(day.year,j) {
            // Preserve received depth including prior tails. Leave pending and trace alone.
            let total:Depth=input.hourly.iter().sum();
            for (hours,f) in input.hourly.chunks_exact_mut(6).zip(parts) {
                hours.fill(total*(f/6.) as Depth);
            }
        }
        input
    }

    pub fn swe""",
    ),
)
edit(
    "hbp.rs",
    (
        'if r.year == 1997 && slot <= 4 {\n            std::fs::write(format!("f{}_{}.bin",super::snapshot::factor(),slot),&p)?;',
        """if !padding && let Some((event,i,_))=super::snapshot::event(r.year,slot.into()) {
            std::fs::write(format!("{event}_{}_{i}.bin",super::snapshot::factor()),&p)?;""",
    ),
)

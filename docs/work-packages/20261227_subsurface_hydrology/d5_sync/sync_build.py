"""Generate the distributed-only synchronized scratch driver from D5c."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ARCHIVE = Path("/workdir/scratch/forest-subsurface.pMVG3G/d5c")
SOURCE = ARCHIVE / "0.5-8/model"


def replace(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


def span(s, a, b):
    i = s.index(a)
    return s[i : s.index(b, i + len(a))]


def block(s, a, b, new):
    return replace(s, span(s, a, b), new)


def hourly(s):
    p = span(s, "    pub fn coupled(", "\n}\n\n// Rain uses")
    p = replace(p, "pub fn coupled(", "pub async fn synchronized(")
    p = replace(
        p,
        "arrivals: &[Arrival],",
        """inbox: &std::cell::RefCell<Vec<Arrival>>,
        outlet: &std::cell::RefCell<Vec<Arrival>>,""",
    )
    p = replace(
        p,
        "mut update: Option<&mut dyn FnMut(usize, f64) -> Result<f64, String>>,",
        "mut post: impl AsyncFnMut(usize, f64) -> f64,",
    )
    p = replace(
        p,
        "let mut incoming = arrivals.iter().peekable();",
        """let read = || inbox.take().into_iter();
        let mut incoming = read().peekable();
        let mut sent=0;""",
    )
    p = replace(p, "update.is_some() && ", "")
    p = replace(p, "history.intake.push(*a);", "history.intake.push(a);")
    p = block(
        p,
        "                if end == boundary",
        "                t = end;",
        """                if end == boundary {
                    outlet.borrow_mut().extend_from_slice(&departures[sent..]);
                    sent = departures.len();
                    work.room.fill(post(h,soil[h]+bypass).await);
                    // Direct flow at this endpoint comes before soil return.
                    // The upstream task also provided the next hour's direct arrivals.
                    let mut pending:Vec<_> = incoming.collect();
                    assert!(pending.iter().all(|a|a.at_s==boundary));
                    pending.extend(read());
                    incoming=pending.into_iter().peekable();
                }
""",
    )
    return s + "\nimpl Timed {\n" + p + "\n}\n"


def soil(s):
    expected = replace(
        (BASE / "d5/column.rs").read_text(),
        "            rates[i] = [guard",
        "            self.opening[i]=l.st;\n            rates[i] = [guard",
    )
    assert s.endswith(expected)
    laws = span(
        s,
        "        let dz = self.widths();\n        let map = overlap(from, dz);",
        "        let mut carry = [0.; 10];",
    )
    laws = replace(laws, "        let map = overlap(from, dz);", "")
    return (
        s
        + "\n"
        + (BASE / "d5_integrated/integral.rs").read_text()
        + replace(
            (HERE / "sweep.rs").read_text(),
            "        // D5c geometry and layer laws inserted here.",
            laws,
        )
    )


def driver(s):
    s = block(
        s, "// Scratch only.", "/// Depths in m", (HERE / "driver.rs").read_text()
    )
    s = replace(
        s,
        "let target_m = distributed.then_some(wave::DISTRIBUTED_SPACING_M);",
        """let spec=std::fs::read_to_string("sync")?;
    let mut args=spec.split_whitespace();
    let target_m=Some(args.next().unwrap().parse::<f64>()?);
    let steps=args.next().unwrap().parse::<usize>()?;
    let integrated=match args.next().unwrap() {"cascade"=>false,"integrated"=>true,_=>panic!()};
    assert!(steps>0 && args.next().is_none() && distributed && hourly_balance);
    let mut max_courant=0_f64;""",
    ).replace("{STEPS}", "{steps}")
    s = replace(s, "let route = move |state:", "let route = async move |state:")
    s = block(
        s,
        "                          transfer: &mut Transfer,",
        "            let PlaneState {",
        """                          handoff: &RefCell<(&mut Transfer,&mut f64)>,
                          stations: &[Station]| -> Result<Daily,Box<dyn Error>> {
            let transfer=&mut Transfer{routed:true,..Default::default()};
            let station=&stations[index];
            let outlet=&stations[index+1].arrivals;
""",
    )
    s = block(
        s,
        "            let lateral_in = transfer.hourly_volume",
        "            let mut donors=",
        "",
    )
    s = block(
        s,
        "            let link=Link{",
        "                if let Some((y,j,i))=link.day",
        """            let mut entered=0.;
            let post=async |h:usize, supply:f64| -> f64 {
                entered+=supply;
                column.prepare_hour(gradient,length);
                deep+=exchange(station,column,supply,area as Depth,day,h).await;
                if h==23 {return 0.;}
""",
    )
    s = replace(
        s,
        "link.record(h,column,&mut donors[h],flux);",
        """record(day,h,column,&donors[h],flux);
                send_return(outlet,h,flux.1*area as Depth);""",
    )
    s = replace(
        s,
        "Ok(column\n                    .layers",
        "column\n                    .layers",
    )
    s = block(
        s,
        "                    .sum())\n            };\n            // Only commit",
        "                    let forcing = if melt_event",
        """                    .sum()
            };
            assert!(contour.is_none() && !furrow_day && irrigation==0.);
            *routing_spacing=spacing;
            let (flow_length,flow_alpha)=(length,alpha);
""",
    )
    s = replace(s, "hourly::Timed::coupled(", "hourly::Timed::synchronized(")
    s = block(
        s,
        "                        &transfer.arrivals,",
        "            let mut history = None;",
        """                        &station.arrivals, outlet, hourly::Recording::Sparse,post
                    ).await?;
            let (rows,mut storm,mut q)=(rows,storm,q);
            timed_day=Some(day);
            let mut handle=handoff.borrow_mut();
            let (transfer,inverse_origin)=&mut *handle;
            let inverse_origin=&mut **inverse_origin;
            let lateral_in=transfer.hourly_volume;
""",
    )
    s = replace(
        s,
        "let (day, rows, storm, q) = hourly::Timed::synchronized(",
        "let (wave_day, rows, storm, q) = hourly::Timed::synchronized(",
    )
    s = replace(s, "timed_day=Some(day);", "timed_day=Some(wave_day);")
    s = block(
        s,
        "                if hourly_balance {\n                    // Negative FIN",
        "                if hour + 1 == substeps {",
        "",
    )
    s = s.replace("link.day", "day")
    s = replace(
        s,
        "link.record(hour,column,&mut donors[hour],flux);",
        """record(day,hour,column,&donors[hour],flux);
                send_return(outlet,hour,flux.1*area as Depth);""",
    )
    s = block(
        s,
        "                transfer.widths=column.widths();",
        "                transfer.post_hourly(",
        "",
    )
    s = block(
        s,
        "        let mut days: Vec<Daily> =",
        "        if let Some(opening) = opening {",
        (HERE / "schedule.rs").read_text(),
    )
    swap = span(
        (BASE / "d5/swap.py").read_text(),
        "        if day_index==DAY {",
        '""".replace("DAY"',
    )
    from datetime import date

    swap = swap.replace(
        "==DAY",
        "=="
        + str((date(1997, 1, 1) - date(1980, 1, 1)).days)
        + ' && std::path::Path::new("stocks").exists()',
    )
    marker = "        let opening = distributed.then(|| {"
    return replace(s, marker, swap + marker)


def generate(model):
    root = model / "src/continuous"
    shutil.copytree(SOURCE, model)

    def original(name):
        return (SOURCE / "src/continuous" / name).read_text()

    (root / "mod.rs").write_text(
        replace(
            replace(
                original("mod.rs"),
                "    pub(super) mod driver;",
                '    #[path="scheduled.rs"] pub(super) mod driver;',
            ),
            "    mod soil;",
            '    #[path="coupled_soil.rs"] mod soil;',
        )
    )
    for name, src in [
        ("scheduled", driver(original("driver.rs"))),
        ("coupled_soil", soil(original("soil.rs"))),
        ("hourly", hourly(original("hourly.rs"))),
    ]:
        (root / f"{name}.rs").write_text(src)


if __name__ == "__main__":
    model = Path(sys.argv[1]).resolve() / "model"
    generate(model)
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "-j", "10"], cwd=model, check=True
    )
    print(
        hashlib.sha256(
            (model / "target/release/wepp-forest-rs").read_bytes()
        ).hexdigest()
    )

"""Build clean or instrumented scratch sources without altering the working tree."""

import argparse
import shutil
import subprocess
from pathlib import Path

from plan import HERE


def change(file, old, new):
    text = file.read_text()
    if text.count(old) != 1:
        raise ValueError((file, old, text.count(old)))
    file.write_text(text.replace(old, new))


def probe(src):
    mod = src / "mod.rs"
    wave = src / "wave.rs"
    hourly = src / "hourly.rs"
    timed = src / "erosion/timed.rs"
    shutil.copy(HERE / "probe.rs", src / "probe.rs")
    change(mod, "mod audit;", "mod audit; mod probe;")
    for token, i in [
        ("let hourly_balance = run.", 0),
        ("let (day, rows, storm, q) = hourly", 1),
        ("entered += supply;", 2),
        ("for hour in (if distributed", 3),
        ("(state.rill_width_m, sediment, boundary) = timed_chain", 4),
        ("timed_chain.exchange.closing_water_m3 =", 5),
        ("let estimate = if report_peak", 6),
    ]:
        change(mod, token, f"let _t{i}=probe::time({i}); " + token)
    change(
        mod,
        "for (hour, overflow) in return_depths",
        "drop(_t3); for (hour, overflow) in return_depths",
    )
    change(
        wave,
        "let mut incoming = 0.;",
        "super::probe::count(7, usize::from(step < left)); let mut incoming = 0.;",
    )
    change(
        hourly,
        "let seconds = next - now;",
        "super::probe::count(8,usize::from(next < end)); let seconds = next - now;",
    )
    change(
        mod,
        "transfer.audit.plane(",
        """
        probe::count(9, h.steps.len());
        for s in &h.steps {
            probe::count(10,s.strips.len());
            probe::count(11,s.strips.iter().filter(|x| x.mobile>0.).count());
        }
        eprintln!("FLOW {} {} {} {} {} {} {} {} {} {} {} {:?} {} {}",
          d.year,julian,index+1,a,to_m3(entry)+to_m3(bypass),
          surface_stock.mobile_m*a,surface_stock.retained_m*a,state.event.transit.volume(),
          h.intake.first().map_or(-1.,|x| x.at_s),h.steps.len(),
          h.steps.iter().map(|s|s.dt).sum::<f64>(),flow.water.map(|v|v*a),
          h.returns_m3.iter().sum::<f64>(),h.steps.iter().map(|s|
            std::mem::size_of_val(s) + s.mixing.as_ref().map_or(0,|m|std::mem::size_of_val(&**m))
            + if std::mem::size_of_val(&s.strips)==std::mem::size_of::<Box<[wave::Strip]>>() {std::mem::size_of_val(&s.strips[..])} else {0}
          ).sum::<usize>());
        transfer.audit.plane(""",
    )
    change(
        mod,
        "ledger.external(",
        """
        eprintln!("WATER {} {} {} {} {} {} {}",d.year,julian,i+1,
          opening[i],audit::stock(&p.state,a),rain*a,loss*a);
        ledger.external(""",
    )
    change(
        src / "audit.rs",
        "self.hill.record(",
        """
        eprintln!("EXIT {} {} {} {}",date.0,date.1,self.outlet,self.subsurface);
        self.hill.record(""",
    )
    change(
        timed,
        "let (opening, before) = self.class_stock();",
        """
        let (opening, before) = self.class_stock();
        crate::continuous::probe::count(12,before);""",
    )
    change(
        timed,
        "self.opening_kg +=",
        """
        let old=(mobile,pending,state.deposits());
        self.opening_kg +=""",
    )
    change(
        timed,
        "self.closing_kg +=",
        """
        eprintln!("MASS {} {} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {} {} {}",
          source.1,source.0,old.0,old.1,old.2,mobile,pending,state.deposits(),
          daily.interrill,daily.rill,daily.deposited,daily.exported,daily.accepted,
          daily.shear,p.critical,p.slopes.len());
        self.closing_kg +=""",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("name")
    p.add_argument("revision")
    p.add_argument("--probe", action="store_true")
    p.add_argument("--mesh", action="store_true")
    args = p.parse_args()
    dest = args.work.resolve() / (args.name + "-src")
    dest.mkdir()
    with subprocess.Popen(
        [
            "git",
            "archive",
            args.revision,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "examples",
            "tests",
            "docs",
        ],
        stdout=subprocess.PIPE,
    ) as git:
        subprocess.run(["tar", "-xC", dest], stdin=git.stdout, check=True)
        assert git.wait() == 0
    src = dest / "src/continuous"
    if args.mesh:
        change(
            src / "mod.rs",
            "let target_m = None;",
            """
        let target_m = std::env::var("WEPP_TEST_DX").ok().map(|v| v.parse::<f64>().unwrap());
        if let Some(dx)=target_m {
            assert!(distributed && [1.,2.,5.,10.,20.].contains(&dx));
            eprintln!("target_m={dx} diagnostic");
        }""",
        )
    if args.probe:
        probe(src)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", dest / "target"],
        cwd=dest,
        check=True,
    )
    shutil.copy(dest / "target/release/wepp-forest-rs", dest.parent / args.name)


if __name__ == "__main__":
    main()

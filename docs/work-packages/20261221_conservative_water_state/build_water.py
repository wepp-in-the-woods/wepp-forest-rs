"""Archive one exact Git object per target. Observation and spacing are scratch only."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
H08 = HERE.parent / "20261221_hydrology_hardening"
A05 = HERE.parent / "20261221_hydrology_architecture"
sys.path.insert(0, str(A05))
from build import change


def instrument(src):
    # Reuse the frozen class observer, excluding its allocator counter.
    patch = (H08 / "observe.patch").read_text()
    patch = patch[
        patch.index("--- a/src/continuous/erosion") : patch.index(
            "--- a/src/continuous/hourly"
        )
    ]
    patch = patch.replace("+        crate::continuous::probe::count(12, before);", "+")
    subprocess.run(
        ["git", "apply", "-"], input=patch, text=True, cwd=src.parents[1], check=True
    )
    driver = src / "driver.rs"
    change(
        driver,
        "let cells = wave::cell_count(plane.slplen, target_m);",
        """let cells = wave::cell_count(plane.slplen, target_m);
        eprintln!("GRID {} {} {}",index+1,plane.slplen,cells);""",
    )
    change(
        driver,
        "let wave = s.event.surface.mean();",
        """let wave = s.event.surface.mean();
    eprintln!("STATE {} {:?} {:?} {}",area,
        s.column.layers.iter().map(|l|[f64::from(l.st),f64::from(l.ice),f64::from(l.wp)*f64::from(l.dz)]).collect::<Vec<_>>(),
        [wave.mobile_m,wave.retained_m,s.annual_state.carry,f64::from(s.pack.swe()),s.pack.pending_m(),
         s.event.pending_m(),s.frost.as_ref().map_or(0.,|f|f64::from(f.thaw_storage()))],
        s.event.transit.volume());""",
    )
    change(
        driver,
        "transfer.audit.plane(",
        """eprintln!("FLOW {} {} {} {} {} {} {} {} {} {} {} {:?} {} {}",
        d.year,julian,index+1,a,to_m3(entered),surface_stock.mobile_m*a,
        surface_stock.retained_m*a,state.event.transit.volume(),h.intake.first().map_or(-1.,|x|x.at_s),
        h.steps.len(),h.steps.iter().map(|s|s.dt).sum::<f64>(),flow.water.map(|v|v*a),
        h.returns_m3.iter().sum::<f64>(),h.water_steps);
    eprintln!("SINK {:?} {}",[tile,deep,ep,es,er,winter_trace], to_m3(lateral));
    transfer.audit.plane(""",
    )
    change(
        driver,
        "ledger.external(opening[i], stock(&p.state, a), rain * a, loss * a);",
        """let end=stock(&p.state,a);
    eprintln!("WATER {} {} {} {} {} {} {}",d.year,julian,i+1,opening[i],end,rain*a,loss*a);
    ledger.external(opening[i],end,rain*a,loss*a);""",
    )
    change(
        driver, "ledger.report();", 'ledger.report(); eprintln!("PROFILE complete");'
    )
    change(
        src / "audit.rs",
        "self.hill.record(",
        """eprintln!("EXIT {} {} {} {}", date.0,date.1,self.outlet,self.subsurface);
        self.hill.record(""",
    )


def build(work, name, revision):
    dest = work / (name + "-src")
    dest.mkdir()
    paths = "Cargo.toml Cargo.lock src third_party docs examples tests".split()
    with subprocess.Popen(
        ["git", "archive", revision, *paths], stdout=subprocess.PIPE
    ) as git:
        subprocess.run(["tar", "-xC", dest], stdin=git.stdout, check=True)
        assert git.wait() == 0
    src = dest / "src/continuous"
    if name in ("candidate", "audited"):
        mesh = (H08 / "mesh.patch").read_text().splitlines()
        change(
            src / "driver.rs",
            "    let target_m = None;",
            "\n".join(
                l[1:] for l in mesh if l.startswith("+") and not l.startswith("+++")
            ),
        )
    if name == "paired":
        import pair

        pair.instrument(src / "driver.rs", change)
    if name == "audited":
        instrument(src)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", dest / "target"],
        cwd=dest,
        check=True,
    )
    shutil.copy(dest / "target/release/wepp-forest-rs", work / name)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), *sys.argv[2:])

"""Manual S0 source projections. All writes are to archived source trees."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "03112549cd545465a3acf4496863b7c715babaa3"


def sub(f, a, b):
    s = f.read_text()
    assert a in s, (f, a)
    f.write_text(s.replace(a, b, 1))


def cut(f, a, b, new=""):
    s = f.read_text()
    i = s.index(a)
    j = s.index(b, i)
    f.write_text(s[:i] + new + s[j:])


def project(src):
    # Preserve the writer's rounding, states, day directory and compression.
    # Remove mineral payloads and use a private magic and suffix.
    paths = src / "parquet/batch/paths.rs"
    paths.write_text(paths.read_text().replace(".hbp", ".s0"))
    f = src / "hbp.rs"
    cut(
        f,
        "            if surface == 0 && r.flux.surface",
        "        }\n        // If rounding",
    )
    cut(
        f,
        "            put!(p, r.peak() * ratio,",
        "        // openWEPP ADR",
        """            put!(p, r.peak() * ratio);
        }
""",
    )
    sub(f, "[(water, ratio), (sediment, 1.)]", "[(water, ratio)]")
    sub(f, "(rows.len() * 6) as u32", "rows.len() as u32")
    cut(
        f,
        "                for &m in &row[1..]",
        "            }\n        }\n        // The common-year",
    )
    cut(
        f,
        "        let [surface, lateral, tile, base] = self.omitted_m3;",
        "\n    }\n}",
        """        out.write_all(b"S0WATER1")?;
        out.write_all(&self.directory)?;
        for (data, size, checksum) in self.blocks {
            out.write_all(&size.to_le_bytes())?;
            out.write_all(&checksum.to_le_bytes())?;
            out.write_all(&(data.len() as u32).to_le_bytes())?;
            out.write_all(&data)?;
        }
        Ok(())""",
    )
    sub(
        src.parent / "interchange/mod.rs", 'format!("H{id}.hbp")', 'format!("H{id}.s0")'
    )


def observe(src):
    # Untimed only. Hash values in their original order, without Debug rounding.
    f = src / "wave.rs"
    with f.open("a") as out:
        out.write((HERE / "trace.rs").read_text())
    sub(
        f,
        "            let start = elapsed;",
        """            watch(&self.cells, strips, room, step, incoming);
            let start = elapsed;""",
    )
    sub(
        src.parent / "event.rs",
        "pub struct Surface {",
        "#[derive(Debug)] pub struct Surface {",
    )
    f = src / "hourly.rs"
    sub(
        f,
        "        let mut work = Workspace::new",
        """        super::wave::packets(opening,arrivals);
        let mut work = Workspace::new""",
    )
    sub(
        f,
        "        Ok((\n            Self {\n                history,",
        """        let expected=std::iter::once(&opening).filter(|a|a.volume()>0.)
            .chain(arrivals.iter().filter(|a|a.at_s<DAY));
        assert!(expected.eq(history.intake.iter()));
        assert!(arrivals.iter().all(|a|(0.0..=DAY).contains(&a.at_s)));
        let closing=arrivals.iter().filter(|a|a.at_s==DAY);
        assert_eq!(closing.clone().map(|a|a.direct_m3).sum::<f64>(),transit.direct_m3);
        assert_eq!(closing.map(|a|a.return_m3).sum::<f64>(),transit.return_m3);
        super::wave::packets(transit,&departures);
        super::wave::packets(Arrival::default(),&history.intake);
        eprintln!("HOURS {:?} {:?} {:?} {:?} {:?}",partition.soil,partition.rain,partition.direct,partition.excess,[accepted_m3,reinfiltration,capture]);
        Ok((
            Self {
                history,""",
    )
    sub(
        f,
        "                                if depth > 0. {",
        """                                super::wave::values(&[now+offset,at_s,step,depth]);
                                if depth > 0. {""",
    )
    f = src / "driver.rs"
    sub(
        f,
        "                transfer.audit.plane(",
        """                eprintln!("DAY {} {} {} {} {:?} {:?} {:?} {:?} {:?} {:?}",
                    d.year,julian,index+1,h.water_steps,flow.water,flow.rain,flow.excess,h.returns_m3,lateral_in,lateral_out);
                transfer.audit.plane(""",
    )
    sub(
        f,
        "            let area_m2 = geometry.slplen",
        """            eprintln!("MGMT {} {} {} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?}",
              d.year,julian,index+1,day.surface,day.water,day.harvest,
              [day.lai,day.canopy_cover,day.live_biomass,day.dead_biomass,day.post_growth_canopy_height_m,day.irrigation,state.rill_width_m,peak],
              [day.root,day.dead_root,day.buried_residue,day.age,day.ridge_height,state.top_width_m],estimate,
              state.event.surface.mean(),state.event.transit,day.storage_change);
            let area_m2 = geometry.slplen""",
    )
    sub(
        f,
        "    let wave = s.event.surface.mean();",
        """    let wave = s.event.surface.mean();
    let stores=[wave.mobile_m,wave.retained_m,s.annual_state.carry,f64::from(s.pack.swe()),s.pack.pending_m(),s.event.pending_m(),
        s.frost.as_ref().map_or(0.,|f|f64::from(f.thaw_storage())),s.event.transit.volume()];
    eprintln!("STORE {} {:?} {:?}",area,stores,s.column.layers.iter().map(|l|[f64::from(l.st),f64::from(l.ice),f64::from(l.wp)*f64::from(l.dz)]).collect::<Vec<_>>());""",
    )
    sub(
        f,
        "ledger.external(opening[i], stock(&p.state, a), rain * a, loss * a);",
        """let close=stock(&p.state,a);
    eprintln!("WATER {} {} {} {} {} {} {}",d.year,julian,i+1,opening[i],close,rain*a,loss*a);
    ledger.external(opening[i],close,rain*a,loss*a);""",
    )
    sub(
        f,
        "    if let Some(sim) = quality {",
        "    wave::finish();\n    if let Some(sim) = quality {",
    )
    sub(
        src / "audit.rs",
        "        self.hill.record(",
        """        eprintln!("EXIT {} {} {} {}",date.0,date.1,self.outlet,self.subsurface);
        self.hill.record(""",
    )
    for path, marker, k in [
        ("erosion/timed.rs", "let cells = state.mobile.len();", 0),
        ("wq/mod.rs", "pub fn advance(", 1),
        ("wave.rs", "pub fn push(&mut self, step: Step", 2),
        ("hbp.rs", "pub fn append(&mut self, r: &Record", 3),
    ]:
        path = src / path
        s = path.read_text()
        i = s.index(marker)
        if k == 0:
            i = s.index(marker, s.index("pub fn route<const DISTRIBUTED"))
        else:
            i = s.index("{", i) + 1
        path.write_text(s[:i] + f" crate::continuous::wave::bump({k}); " + s[i:])


def build(root, mode, pin):
    dst = root / mode
    if not dst.exists():
        dst.mkdir()
        (dst / "target").mkdir()
        shutil.copytree("target/release", dst / "target/release")
    with subprocess.Popen(
        [
            "git",
            "archive",
            PIN if pin == "storage" else pin,
            "Cargo.toml",
            "Cargo.lock",
            "src",
            "third_party",
            "docs",
            "tests",
            "examples",
        ],
        stdout=subprocess.PIPE,
    ) as git:
        subprocess.run(["tar", "-xC", dst], stdin=git.stdout, check=True)
        assert git.wait() == 0
    if pin == "storage":
        subprocess.run(["git", "apply", HERE / "storage.patch"], cwd=dst, check=True)
    src = dst / "src/continuous"
    project(src)
    if mode != "ref":
        from isolate import isolate

        isolate(src)
    if mode == "cost":
        from cost import instrument

        instrument(src)
    if mode in ("ref", "probe"):
        observe(src)
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--offline", "-j", "6"],
        cwd=dst,
        check=True,
    )
    shutil.copy2(dst / "target/release/wepp-forest-rs", dst / "model")


if __name__ == "__main__":
    build(
        Path(sys.argv[1]).resolve(),
        sys.argv[2],
        sys.argv[3] if len(sys.argv) > 3 else PIN,
    )

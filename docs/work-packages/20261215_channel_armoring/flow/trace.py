"""Observe final capacity and active routing decisions in a private Rust build."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[4]
work = Path(sys.argv[1]).resolve()
b = work / "build"
b.mkdir()
for p in ["Cargo.lock", "Cargo.toml"]:
    shutil.copyfile(root / p, b / p)
for p in ["third_party", "src", "examples"]:
    shutil.copytree(root / p, b / p)
file = b / "src/channel.rs"
s = file.read_text()


def insert(p, q, n=1):
    global s
    assert s.count(p) == n, p
    s = s.replace(p, q)


insert("    export_kg: f64,", "    export_kg: f64,\n    audit: [f64; 24],")
insert(
    "let mut detached = 0.;", "let mut audit = [0_f64;24];\n    let mut detached = 0.;"
)
insert(
    "let rate = bed.rate(\n            0,",
    """audit[0]=1.;
        audit[1]=f64::from(excess <= 0.);
        audit[2]=f64::from(excess < 1. && shear>critical);
        let rate = bed.rate(
            0,""",
)
insert(
    "let upper_x = f64::from(x[i - 1]);",
    """let before_det = detached;
        let mut limit = false;
        let upper_x = f64::from(x[i - 1]);""",
)
insert(
    "let all_at_capacity = previous",
    """audit[4]+=1.;
            let all_at_capacity = previous""",
)
insert(
    "// openWEPP ce22bcd ws27_case4_enddet_bracket_closure.",
    """limit=true;
                audit[5]+=1.;""",
)
insert(
    "potential[k] > capacity[k]) {",
    """potential[k] > capacity[k]) {
                limit=true;
                audit[6]+=1.;""",
)
insert(
    "previous = downstream;",
    """audit[3]+=1.;
        let total=flux.iter().sum::<f64>();
        let capsum=lower_capacity.iter().sum::<f64>();
        let saturated = total>0. && total>=capsum;
        let by_class=(0..5).any(|k|flux[k]>0. && flux[k]>=lower_capacity[k]);
        let gain=detached-before_det;
        if limit {audit[7]+=gain;}
        if saturated {audit[8]+=1.;}
        if by_class {audit[9]+=1.;audit[10]+=gain;}
        if gain>0. {audit[11]+=1.;}
        if i==10 {
            audit[12]=f64::from(limit);
            audit[13]=f64::from(by_class);
            audit[14..19].copy_from_slice(&lower_capacity);
        }
        previous = downstream;""",
)
insert("exchange: exchange_kg,", "audit, exchange: exchange_kg,", 2)
insert(
    "Ok(ReachSediment {\n        audit,",
    """for k in 0..5 {
        audit[14+k]=report_mass(upper_capacity[k]);
        audit[19+k]=report_mass(flux[k]);
    }
    Ok(ReachSediment {
        audit,""",
)
insert(
    "for (day_index,",
    """let mut caplog=BufWriter::new(fs::File::create(std::env::var("CAPLOG")?)?);
    for (day_index,""",
)
insert(
    "let year = d.year;\n            if let (Some(log)",
    """let year = d.year;
            assert!(intervals.is_none());
            for x in [day_index as f64,element as f64,volume as f64,peak as f64,sediment.export_kg,sediment.detached_kg,sediment.deposited_kg].into_iter().chain(sediment.audit) {
                caplog.write_all(&x.to_le_bytes())?;
            }
            if let (Some(log)""",
)
insert(
    "if let Some(log) = diagnostics {",
    "caplog.flush()?;\n    if let Some(log) = diagnostics {",
)
file.write_text(s)
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
env.update(CARGO_TARGET_DIR=str(work / "target"), CAPLOG=str(work / "audit.bin"))
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=b, env=env, check=True)
src = Path(sys.argv[2]).resolve()
subprocess.run(
    [
        work / "target/release/wepp-forest-rs",
        "watershed",
        src / "runs/pw0.run",
        work / "out",
        "--threads",
        "4",
    ],
    env=env,
    check=True,
)
for f in ["chanwb.out", "chan.out", "water_events.csv"]:
    assert (src / "routed" / f).read_bytes() == (work / "out" / f).read_bytes()
print("All production outputs matched")

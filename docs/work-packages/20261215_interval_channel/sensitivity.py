"""Run scratch-only grid and suspended carry checks against existing passes."""
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
trial = root / "sensitivity"
trial.mkdir()
build = trial / "build"
build.mkdir()
for item in ("Cargo.lock", "Cargo.toml"):
    shutil.copyfile(item, build / item)
for item in ("src", "examples", "third_party"):
    shutil.copytree(item, build / item)

def replace(s, a, b):
    assert a in s, a
    return s.replace(a, b)

def source(name):
    return (Path("src") / name).read_text()

def write(name, s):
    (build / "src" / name).write_text(s)

def run(deck, out, threads):
    subprocess.run(["cargo", "build", "--locked", "--release"], cwd=build, check=True)
    binary = build / "target/release/wepp-forest-rs"
    subprocess.run([binary, "watershed", deck, out, "--sediment", "hourly",
                    "--threads", str(threads)], check=True)

# Hold the dry arrivals in their respective source slots. Put them back on
# the first wet step. Track opening and closing stocks per class across days.
s = source("channel.rs")
s = replace(s, "struct Bed {", "struct Bed {\n    held:[[f64;5];2],")
s = replace(s, "depth_ft: [f64::from(depth_m", "held:[[0.;5];2],depth_ft: [f64::from(depth_m")
s = replace(s, "passes.start_day(day_index)?;", "if d.year>1980 {break;} passes.start_day(day_index)?;")
write("channel.rs",s)
s = source("channel_interval.rs")
s = replace(s,"let mut incoming = [0.; 5];", "let opening=bed.held; let mut incoming = [0.; 5];")
s = replace(s,"let input: Mass =", """
            let mut sides=sides;
            if q==0. {
                for k in 0..5 {bed.held[0][k]+=head[k];bed.held[1][k]+=sides[k];}
                continue;
            }
            for k in 0..5 {head[k]+=bed.held[0][k];sides[k]+=bed.held[1][k];}
            bed.held=[[0.;5];2];
            let input: Mass =""")
s = replace(s,"let expected = local", "let expected = opening[0][k]+opening[1][k]+local")
s = replace(s,"day.export_by_class_kg[k],\n            N *", "day.export_by_class_kg[k]+bed.held[0][k]+bed.held[1][k],\n            N *")
s = replace(s,".max((expected - incoming[k]).abs())", ".max((expected-incoming[k]-bed.held[0][k]-bed.held[1][k]).abs())")
s = replace(s,"Ok((day, steps))", "steps.dry=bed.held.iter().flatten().sum(); Ok((day, steps))")
s = replace(s,"dry_deposit_kg","closing_suspended_kg")
write("channel_interval.rs",s)
run(root / "bw/runs/pw0.run",trial / "carry",12)

write("channel_interval.rs",source("channel_interval.rs"))
for dt, segments in [(600,10),(300,10),(150,10), (75,10), (60,10),(600,20),(600,40),(150,40)]:
    # Recompute MC4 for each temporal resolution. Keep its spatial selection
    # independent of the CHNRT profile refinement.
    s = source("channel.rs")
    s = replace(s,"const DT: f32 = 600.;", f"const DT: f32 = {dt}.;")
    s = replace(s,"const N: usize = 144;",f"const N: usize = {86400 // dt};")
    before, s = s.split("struct Bed {")
    for a, b in [("; 11]", f"; {segments+1}]"), ("length_m / 10.",f"length_m / {segments}."),
                 ("1..10 {", f"1..{segments} {{"), ("[10]", f"[{segments}]"),
                 ("1..=10 {",f"1..={segments} {{"), ("i == 10)",f"i == {segments})")]:
        s = replace(s,a,b)
    write("channel.rs",before+"struct Bed {"+s)
    folder = trial / f"dt{dt}_n{segments}"
    shutil.copytree(root / "m4/runs", folder / "runs")
    (folder / "output").symlink_to(root / "m4/output")
    (folder / "runs/chan.inp").write_text(f"3 {dt}\n0\n1\n4\n")
    run(folder / "runs/pw0.run",folder / "routed",1)

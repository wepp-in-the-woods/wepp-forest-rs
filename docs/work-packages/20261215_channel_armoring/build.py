"""Build an instrumented scratch copy. No production model changes."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
work = Path(sys.argv[1]).resolve()
build = work / "build"
build.mkdir(parents=True)
for name in ["Cargo.toml", "Cargo.lock"]:
    shutil.copyfile(root / name, build / name)
for name in ["src", "third_party", "examples"]:
    shutil.copytree(root / name, build / name)
file = build / "src/channel.rs"
source = file.read_text()


def replace(a, b, n=1):
    global source
    assert source.count(a) == n, a
    source = source.replace(a, b)


replace("impl Bed {", (here / "factor.rs").read_text() + "\nimpl Bed {")
replace(
    "let incision = excess * self.erodibility * (shear - critical);",
    """let effective = self.erodibility * armor(shear,critical, *ALPHA.get().unwrap_or(&0.));
        let incision = excess * effective * (shear - critical);""",
)
replace(
    "excess * 2. * self.erodibility * side_shear",
    "excess * 2. * effective * side_shear",
)
replace("    export_kg: f64,", "    export_kg: f64,\n    trace: [(f64,f64);10],")
replace(
    "let mut detached = 0.;",
    "let mut trace = [(0.,0.);10];\n    let mut detached = 0.;",
)
replace(
    "let upper_x = f64::from(x[i - 1]);",
    "let before = detached;\n        let upper_x = f64::from(x[i - 1]);",
)
replace(
    "previous = downstream;",
    "trace[i-1]=(shear/critical,detached-before);\n        previous = downstream;",
)
replace("exchange: exchange_kg,", "trace, exchange: exchange_kg,", 2)
replace("struct RoutedDay {", "struct RoutedDay {\n    diagnostic: [f64; 5],")
replace(
    "Ok(RoutedDay {",
    """let mut residual=0_f64;
        for k in 0..5 {
            let supplied = incoming_classes[k]+h.iter().map(|v|v.classes[k]).sum::<f64>();
            let err=supplied + sediment.exchange.det[k]-sediment.exchange.dep[k]-sediment.export_by_class_kg[k];
            assert!(err.is_finite() && sediment.downstream_mass_kg[k]>=0. && sediment.export_by_class_kg[k]>=0.);
            residual=residual.max(err.abs());
        }
        let diagnostic = [h.iter().map(|v|v.surface as f64).sum(),local as f64,
            h.iter().flat_map(|v|v.classes).sum(),residual,
            sediment.downstream_mass_kg.iter().sum::<f64>()-sediment.export_kg];
        Ok(RoutedDay { diagnostic,""",
)
replace("let RoutedDay {", "let RoutedDay { diagnostic,")
replace(
    "for (day_index,",
    """ALPHA.set(std::env::var("ARMOR")?.parse::<f64>()?).unwrap();
    let mut log = BufWriter::new(fs::File::create(std::env::var("AUDIT")?)?);
    let mut trace = std::env::var("STRESS").ok().map(|p|fs::File::create(p).map(BufWriter::new)).transpose()?;
    for (day_index,""",
)
replace(
    "passes.start_day(day_index)?;",
    """let mut metrics = [0_f64;14];
        passes.start_day(day_index)?;""",
)
key = "let year = d.year;\n            if let (Some(log)"
replace(
    key,
    """let year = d.year;
            if let Some(ref mut t) = trace {
                for (ratio,mass) in sediment.trace {
                    if mass>0. {
                        for val in [day_index as f64,index as f64,ratio,mass] {
                            t.write_all(&val.to_le_bytes())?;
                        }
                    }
                }
            }
            let [surface,channel,hills,error,transfer] = diagnostic;
            metrics[0]+=surface;
            metrics[1]+=channel;
            metrics[2]+=hills;
            metrics[3]+=sediment.detached_kg;
            metrics[4]+=sediment.deposited_kg;
            metrics[5]=metrics[5].max(error);
            if channel_id<channels.len() {metrics[6]+=transfer;}
            else {
                metrics[7]=sediment.export_kg;
                metrics[8]=volume as f64;
                for k in 0..5 { metrics[9+k]=sediment.export_by_class_kg[k]; }
            }
            if let (Some(log)""",
)
replace(
    "tables.loss.end_day(Date::new(d, j, day_index)?, d.prcp)?;\n        }",
    """tables.loss.end_day(Date::new(d, j, day_index)?, d.prcp)?;
        }
        for v in metrics {log.write_all(&v.to_le_bytes())?;}""",
)
replace(
    "if let Some(log) = diagnostics {",
    """log.flush()?;
    if let Some(mut t) = trace {t.flush()?;}
    if let Some(log) = diagnostics {""",
)
file.write_text(source)
p = build / "src/channel_interval.rs"
p.write_text(
    p.read_text()
    .replace("    det: Mass", "    pub(super) det: Mass")
    .replace("    dep: Mass", "    pub(super) dep: Mass")
)
env = dict(os.environ, CARGO_TARGET_DIR=str(work / "target"))
subprocess.run(
    ["cargo", "build", "--release", "--locked"], cwd=build, env=env, check=True
)

"""Instrument a private copy of the daily channel solver."""

import shutil
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
build = Path(sys.argv[1]).resolve() / "build"
build.mkdir(parents=True)
for name in ["Cargo.toml", "Cargo.lock"]:
    shutil.copyfile(root / name, build / name)
for name in ["src", "third_party", "examples"]:
    shutil.copytree(root / name, build / name)
file = build / "src/channel.rs"
source = file.read_text()


def replace(a, b):
    global source
    assert source.count(a) == 1, a
    source = source.replace(a, b)


replace(
    "struct RoutedDay {",
    """static EXPERIMENT: OnceLock<(f64,String)> = OnceLock::new();
struct RoutedDay {
    fraction: f64,
    surface_input: f64,
    diagnostic: [f64; 9],""",
)
replace("Ok(RoutedDay {", "Ok(RoutedDay { fraction, surface_input, diagnostic,")
replace("let RoutedDay {", "let RoutedDay { fraction: _, surface_input: _, diagnostic,")
first = source.index("let (sediment, intervals) = if let Some(grid)")
last = source.index("let balance = inlet", first)
replace(source[first:last], (here / "experiment.rs").read_text())
replace(
    "for (day_index,",
    """let mut record = BufWriter::new(fs::File::create(std::env::var("REACH_TRACE")?)?);
    for (day_index,""",
)
key = "let year = d.year;\n            if let (Some(log)"
replace(
    key,
    """let year = d.year;
            for v in [year as f64,j as f64,element as f64,volume as f64,peak as f64,inlet_sediment,
              sediment.detached_kg,sediment.deposited_kg,sediment.export_kg,
              sediment.downstream_mass_kg.iter().sum::<f64>(),loss as f64,balance as f64]
              .into_iter().chain(diagnostic){
                record.write_all(&v.to_le_bytes())?;
            }
            if let (Some(log)""",
)
replace(
    "passes.start_day(day_index)?;",
    """passes.start_day(day_index)?;
        // Diagnostic reset, once, without changing any water state.
        if j == 1 && d.year == 1991 && std::env::var("MODE")? == "renew400" {
            for (state, section) in channels.iter_mut().zip(&params.channels) {
                state.bed = Bed::new(section.chnedm, section.chneds, section.chnk,
                                     f64::from(state.geometry.width)*3.281);
            }
        }""",
)
file.write_text(source)
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=build, check=True)

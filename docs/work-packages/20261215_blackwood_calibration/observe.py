"""Build a private daily observer for network budgets and the May diagnostic."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

work = Path(sys.argv[1]).resolve()
build = work / "observer"
build.mkdir()
for item in ("Cargo.toml", "Cargo.lock"):
    shutil.copyfile(item, build / item)
for folder in ("src", "third_party", "examples"):
    shutil.copytree(folder, build / folder)
path = build / "src/channel.rs"
source = path.read_text()


def replace(old, new):
    global source
    assert source.count(old) == 1, old
    source = source.replace(old, new)


replace(
    "struct ReachSediment {",
    """struct ReachSediment {
    max_shear: f64,
    max_width: f64,""",
)
replace(
    "let mut upper_width = 0.;",
    """let mut upper_width = 0.;
    let mut max_shear = 0.0_f64;
    let mut max_width = 0.0_f64;""",
)
for index in ("0", "i"):
    key = f"""bed.depth_ft[{index}] <= 1e-4,
        );"""
    replace(
        key,
        key
        + """
        max_shear = max_shear.max(shear);
        max_width = max_width.max(w);""",
    )
assert source.count("exchange: exchange_kg,") == 2
source = source.replace("exchange: exchange_kg,", "max_shear, max_width, exchange: exchange_kg,")
replace(
    "let (sediment, intervals) = if",
    """let before = state.bed.depth_ft.iter().copied().fold(f64::INFINITY,f64::min);
        let (sediment, intervals) = if""",
)
replace(
    "Ok(RoutedDay {",
    """if year == 1987 && j == 121 {
            let lateral = h.iter().map(|v| v.lateral).sum::<f32>();
            let base = h.iter().map(|v| v.base).sum::<f32>();
            eprintln!("{element},{},{},{lateral},{base},{local},{volume},{peak},{inlet_sediment},{},{},{},{before},{},{}",
                state.geometry.length,state.geometry.slope,sediment.detached_kg,sediment.deposited_kg,
                sediment.export_kg,sediment.max_shear,sediment.max_width);
        }
        Ok(RoutedDay {""",
)
replace(
    "paths.clear();",
    """paths.clear();
        let (mut gross,mut settled,mut transfer)=(0.,0.,0.);
        let mut minimum = f64::INFINITY;""",
)
replace(
    "let year = d.year;\n            if let (Some(log)",
    """let year = d.year;
            minimum = minimum.min(state.bed.depth_ft.iter().copied().fold(f64::INFINITY,f64::min));
            gross += sediment.detached_kg;
            settled += sediment.deposited_kg;
            if channel_id != channels.len() {
                transfer += sediment.downstream_mass_kg.iter().sum::<f64>() - sediment.export_kg;
            } else {
                let export = sediment.export_kg;
                println!("{year},{j},{gross},{settled},{transfer},{export},{minimum}");
            }
            if let (Some(log)""",
)
path.write_text(source)
subprocess.run(["cargo", "build", "--release", "--locked"], cwd=build, check=True)


def run(trial):
    src = work / "daily" / trial
    out = build / trial
    out.mkdir()
    with (out / "budget").open("wb") as daily, (out / "sample").open("wb") as sample:
        subprocess.run(
            [
                build / "target/release/wepp-forest-rs",
                "watershed",
                src / "runs/pw0.run",
                out / "routed",
                "--threads",
                "3",
            ],
            stdout=daily,
            stderr=sample,
            check=True,
        )
    subprocess.run(["diff", "-rq", src / "routed", out / "routed"], check=True)
    print(trial, flush=True)


with ThreadPoolExecutor(3) as pool:
    list(pool.map(run, ["k1_s19", *(work / "daily_selection.txt").read_text().splitlines()]))

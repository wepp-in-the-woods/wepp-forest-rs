"""Recover prepared states and all trials on the Blackwood switch day."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiment import GROUP, HERE, compile_model, launch, sub

TRIALS = ["local", "localwide", "localtwo", "localall", "localfree", "history"]


def build(w):
    home = w / "detail"
    m = home / "model"
    shutil.copytree(GROUP / "trace/model", m, ignore=shutil.ignore_patterns("target"))
    src = m / "src/continuous"
    for name, fields in [
        ("winter", ["pub struct Snow"]),
        ("frost", ["pub(super) struct Frost", "struct FrostSeasonalTemperatureCurve"]),
    ]:
        p = src / (name + ".rs")
        code = p.read_text()
        for k in fields:
            code = sub(code, k + " {", "#[derive(Debug)]\n" + k + " {")
        p.write_text(code)
    with (src / "hourly.rs").open("a") as f:
        f.write("\n" + (HERE / "supply.rs").read_text())
    p = src / "driver.rs"
    code = sub(
        p.read_text(),
        "        let mut blocked=vec![false;n];",
        """        let mut blocked=vec![false;n];
        if d.year==1997 && julian==2 {
            if Path::new("localtwo").exists() { blocked[15..17].fill(true); }
            if Path::new("localall").exists() { blocked.fill(true); }
        }""",
    )
    code = sub(
        code,
        "            let prior_length = if !distributed",
        """            let capture=d.year==1997 && julian==2;
            let schedule=melt_event.then(||hourly::local_winter(melt_rates,f64::from(throughfall)));
            if capture {
                let i=index+1;
                if (16..=18).contains(&i) {eprintln!("STATE,{i},{pack:?},{frost:?},{layers:?}");}
                eprintln!("DAY,{i},{area_m2},{length},{natural_m},{carry},{plant_int},{residue_int},{throughfall},{kinetic_energy},{},{},{},{},{}",pack.swe(),pack.pending_m(),frost.as_ref().map_or(0., frost::Frost::thaw_storage),transfer.surface_volume,transfer.length);
                for h in 0..24 {
                    eprintln!("SRC,{i},{},{},{},{},{},{}",h+1,hourly[h],melt_rates[h],schedule.as_ref().unwrap().rain[h],transfer.direct_m2[h],transfer.hourly_return_volume[h]);
                }
            }
            let prior_length = if !distributed""",
    )
    code = sub(
        code,
        "                let split = if let Some(day) = timed_day {",
        """                let split = if melt_event && Path::new("../../../../../history").is_file() {
                    connect(schedule.unwrap(),duration,hourly::Clock::Melt(&transfer.melt_volume))
                } else if capture && (["localtwo","localall"].iter().any(|v|Path::new(v).exists()) || Path::new("../../../../../localfree").is_file()) {
                    assert!(melt_event && direct==0. && transfer.storm_volume==0. && fin>=0.);
                    connect(schedule.unwrap(),duration,hourly::Clock::Melt(&transfer.melt_volume))
                } else if let Some(day) = timed_day {""",
    )
    code = sub(
        code,
        "                a.worst=a.worst.max(gap.abs());",
        """                if capture {
                    eprintln!("SOIL,{},{},{opening_soil},{hour_input},{incoming},{outgoing},{basal},{evap},{},{closing},{}",index+1,hour+1,flux.1,partition.as_ref().unwrap().rain[hour]);
                }
                a.worst=a.worst.max(gap.abs());""",
    )
    code = sub(
        code,
        "            let input = winter.then(|| {",
        """            if d.year==1997 && julian==2 && (16..=18).contains(&(index+1)) {
                eprintln!("OPEN,{},{pack:?},{frost:?},{},{},{},{},{}",index+1,annual_state.carry,d.tmin,d.tmax,d.prcp,*kinetic_energy);
            }
            let input = winter.then(|| {""",
    )
    p.write_text(code)
    compile_model(m)


def run(w):
    home = w / "detail"

    def replay(g):
        # Use a separate driver working directory for the unconstrained arm.
        root = home
        if g in ("localfree", "history"):
            root = home / g
            root.mkdir()
            (root / g).touch()
            (root / "model").symlink_to(home / "model")
            g = "local"
        return launch(root, g, "blackwood", 101, "S")

    with ThreadPoolExecutor(5) as pool:
        assert not any(list(pool.map(replay, TRIALS)))


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    build(w)
    run(w)

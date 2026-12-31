// Replaces src/main.rs only in the scratch build. The caller supplies a fresh cwd.
mod channel;
mod channel_capacity;
mod pass_boundary;
mod pass_store;

use openwepp_input_contract::parsers::hbp::HbpLatestEventState;
use std::{env, error::Error, fs, io::Write, path::Path};
use wepp_forest_rs::{continuous, pass_day::STEP_SECONDS, runfile};

fn run() -> Result<(), Box<dyn Error>> {
    let mut args = env::args().skip(1);
    let file = args.next().ok_or("missing watershed file")?;
    let deck = Path::new(&file);
    let watershed = runfile::Watershed::read(deck)?;
    if watershed.recharge()
        || watershed.inputs.pass_layout == Some(runfile::PassLayout::ForestSources)
        || watershed.outputs.format != runfile::Format::Parquet
        || !matches!(
            watershed.routing.sediment_mode.unwrap_or_default(),
            runfile::SedimentMode::Auto | runfile::SedimentMode::Hourly
        )
    {
        return Err("short-storm comparisons require standard hourly passes, automatic or hourly sediment and Parquet output".into());
    }
    let paths = args.collect::<Vec<_>>();
    let mut jobs = Vec::new();
    for name in &paths {
        let path = Path::new(name);
        let hill = runfile::Hillslope::read(path)?;
        if hill.water_quality.is_some()
            || hill.recharge()
            || hill.outputs.pass_layout.unwrap_or_default() != runfile::HillLayout::Standard
        {
            return Err(
                format!("expected a standard hillslope without water_quality in {name}").into(),
            );
        }
        if hill.water_balance != runfile::Balance::Hourly || hill.years != watershed.years {
            return Err(format!("expected hourly balance and matching years in {name}").into());
        }
        jobs.push((hill.hillslope_id, path));
    }
    jobs.sort_by_key(|j| j.0);
    if !jobs.iter().map(|j| j.0).eq(watershed
        .inputs
        .hillslopes_block
        .iter()
        .map(|h| h.hillslope_id))
    {
        return Err("supply exactly one hillslope run file for each watershed ID".into());
    }
    let hills = Path::new("hills");
    continuous::run_parquet(hills, jobs, true)?;
    let network = pass_boundary::Network::open(deck, &watershed.inputs)?;
    let mut bins = std::io::BufWriter::new(fs::File::create("arrivals.csv")?);
    writeln!(bins, "hill,year,day,end_s,m3,k1_kg,k2_kg,k3_kg,k4_kg,k5_kg")?;
    for h in &watershed.inputs.hillslopes_block {
        let id = h.hillslope_id;
        for day in network.shard(id)? {
            if let HbpLatestEventState::EventPayload(event) = day {
                let rows = event.intervals.ok_or("missing arrivals")?;
                for (i, [v, a, b, c, d, e]) in rows.iter().enumerate() {
                    if *v > 0. {
                        writeln!(
                            bins,
                            "{id},{},{},{},{v},{a},{b},{c},{d},{e}",
                            event.calendar_year,
                            event.julian_day,
                            (i + 1) * STEP_SECONDS
                        )?;
                    }
                }
            }
        }
    }
    bins.flush()?;
    println!(
        "year,day,peak_m3_s,peak_s,volume_m3,loss_m3,storage_m3,water_residual_m3,sediment_kg"
    );
    channel::run(
        deck,
        Path::new("watershed"),
        1,
        pass_store::DEFAULT_MIB,
        false,
    )?;
    for hill in watershed.inputs.hillslopes_block {
        fs::remove_file(hills.join(format!("H{}.hbp", hill.hillslope_id)))?;
    }
    Ok(())
}

fn main() -> Result<(), String> {
    // The daily arrays scale with the selected grid. Use the same enlarged
    // worker stack as Rayon, independently of the shell's main-thread limit.
    std::thread::spawn(|| run().map_err(|e| e.to_string()))
        .join()
        .expect("short-storm worker panicked")
}

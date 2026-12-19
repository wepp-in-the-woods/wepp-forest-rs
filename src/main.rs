use openwepp_climate_runtime_adapter::{SharedClimateDailyForcing, build_climate_runtime_request};
use openwepp_input_contract::parsers::{climate, slope, soil};
use std::{env, error::Error, fs, path::Path, process::ExitCode};
mod channel;
mod channel_capacity;
mod hillslopes;
mod pass_boundary;
mod pass_store;
use wepp_forest_rs::infiltration::cumulative_infiltration_m;

fn worker_count(args: &[String]) -> Result<usize, Box<dyn Error>> {
    match args {
        [] => Ok(std::thread::available_parallelism().map_or(1, |n| n.get().min(8))),
        [flag, value] if flag == "--threads" => value
            .parse::<usize>()
            .ok()
            .filter(|n| (1..=16).contains(n))
            .ok_or_else(|| "--threads requires an integer from 1 to 16".into()),
        _ => Err(USAGE.into()),
    }
}

const USAGE: &str = "wepp-forest-rs run DECK.run.toml [--trace YEAR JULIAN_DAY]
wepp-forest-rs --help | --version
wepp-forest-rs capabilities --json
wepp-forest-rs hillslopes OUTPUT_DIR DECK.run.toml ... [--threads N] [--progress-json]
  1-16 workers, default available CPUs capped at 8. Progress v1 JSON Lines on stdout.
  Set outputs.totalwatsed3=true in every control for inline aggregation.
wepp-forest-rs totalwatsed3 OUTPUT_DIR [SUBSET.toml DEST.parquet] [--progress-json]
  One CPU. Subsets require a fresh file outside interchange.
wepp-forest-rs write-pass DECK.run.toml > HILL.hbp
wepp-forest-rs watershed pw0.run.toml OUTPUT_DIR [--threads N]
wepp-forest-rs pass-boundary pw0.run.toml
wepp-forest-rs inputs SLOPE.slp CLIMATE.cli SOIL.sol MANAGEMENT.man
wepp-forest-rs forcing CLIMATE.cli
wepp-forest-rs infiltration EFFECTIVE_TIME_S PREVIOUS_M KS_M_S SUCTION_M
wepp-forest-rs event";

fn run() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = env::args().skip(1).collect();
    if matches!(args.as_slice(), [flag] if flag == "--version" || flag == "-V") {
        println!("wepp-forest-rs {}", env!("CARGO_PKG_VERSION"));
        return Ok(());
    }
    // Never interpret an obsolete flag as a deck or output directory.
    match args.as_slice() {
        [cmd, deck, ..]
            if matches!(
                cmd.as_str(),
                "run" | "write-pass" | "pass-boundary" | "watershed" | "hillslopes"
            ) && deck.starts_with('-') =>
        {
            return Err(USAGE.into());
        }
        [cmd, _, out, ..] if cmd == "watershed" && out.starts_with('-') => return Err(USAGE.into()),
        [cmd, flag] if cmd == "capabilities" && flag == "--json" => {
            use openwepp_input_contract::parsers::hbp::POLLUTANT_MINOR;
            use wepp_forest_rs::runfile::{HILLSLOPE, VERSION, WATERSHED};
            println!(
                r#"{{
  "run_file_format": "toml",
  "run_file_version": {VERSION},
  "run_file_schemas": {{"hillslope":"{HILLSLOPE}", "watershed":"{WATERSHED}"}},
  "hillslopes_threads_max": 16,
  "hillslopes_progress": "jsonl-v1",
  "hillslopes_attempt_all": true,
  "hillslope_watbal_aggregation": "mofe-water-v2",
  "hillslope_watbal_file": "H.wat.annual.parquet",
  "reporting_generation": "H.reporting.json",
  "totalwatsed3_schema": "wepp-forest-totalwatsed3-v1",
  "totalwatsed3_inline": true,
  "totalwatsed3_standalone": true,
  "totalwatsed3_subset": "wepp-forest-totalwatsed3-subset-v1",
  "parquet_field_definitions": 1,
  "mofe_supported": true,
  "wq_supported": true,
  "wq_daily_schema": "wepp-forest-wq-daily-v2",
  "single_user_defined_inputs_supported": false,
  "pollutants_supported": true,
  "pollutants_version": 1,
  "pollutants_hbp_schema": "2.{POLLUTANT_MINOR}",
  "phosphorus_txt_supported": false,
  "hbp_supported": true,
  "hbp_schema_major": 2,
  "hbp_schema_minor": 2,
  "hbp_pass_family": "H*.hbp",
  "hbp_calendar_policy": "wepp-gregorian-v1"
}}"#
            );
        }
        [cmd, output, rest @ ..] if cmd == "totalwatsed3" && !output.starts_with('-') => {
            hillslopes::summarize(output, rest)?;
        }
        [cmd, output, files @ ..] if cmd == "hillslopes" && !files.is_empty() => {
            hillslopes::run(output, files)?;
        }
        [cmd, deck, out, rest @ ..] if cmd == "watershed" => {
            channel::run(Path::new(deck), Path::new(out), worker_count(rest)?)?;
        }
        [cmd, deck] if cmd == "write-pass" => {
            wepp_forest_rs::continuous::write_pass(Path::new(deck), &mut std::io::stdout().lock())?;
        }
        [cmd, deck] if cmd == "pass-boundary" => {
            pass_boundary::read(Path::new(deck), &mut std::io::stdout().lock())?;
        }
        [cmd, deck, rest @ ..] if cmd == "run" => {
            let trace = match rest {
                [] => None,
                [flag, y, j] if flag == "--trace" => Some((y.parse()?, j.parse()?)),
                _ => return Err(USAGE.into()),
            };
            wepp_forest_rs::continuous::run(Path::new(deck), trace, &mut std::io::stdout().lock())?;
        }
        [cmd] if cmd == "event" => {
            let (rows, storm, runoff) = wepp_forest_rs::event::replay()?;
            println!("time_s,liquid_m,infiltration_m,excess_m");
            for row in rows {
                println!(
                    "{},{},{},{}",
                    row.time, row.liquid, row.infiltration, row.excess
                );
            }
            println!("storm_mm,wat_q_mm");
            println!("{},{}", storm * 1000., runoff * 1000.);
        }
        [cmd] if cmd == "--help" || cmd == "-h" => println!("{USAGE}"),
        [cmd, slp, cli, sol, man] if cmd == "inputs" => {
            let slope = slope::parse_slope_file(
                Path::new(slp),
                slope::SlopeParserOptions::compatibility(),
            )?;
            let climate = climate::parse_climate_file(
                cli,
                climate::ParserMode::Compatibility(Default::default()),
            )?;
            let soil = soil::parse_soil(
                &fs::read_to_string(sol)?,
                soil::SoilParserOptions {
                    mode: soil::ParserMode::Compatibility,
                    allow_legacy_aliases: true,
                    ..Default::default()
                },
            )?;
            let management = wepp_forest_rs::continuous::read_management(Path::new(man))?;
            println!(
                "slope_ofes={} climate_days={} soil_profiles={} management_ofes={}",
                slope.ofe_count,
                climate.daily_records.len(),
                soil.ofes.len(),
                management.topology_count
            );
        }
        [cmd, cli] if cmd == "forcing" => {
            let climate = climate::parse_climate_file(
                cli,
                climate::ParserMode::Compatibility(Default::default()),
            )?;
            let forcing = build_climate_runtime_request(&climate)?;
            let stdout = std::io::stdout();
            let mut out = stdout.lock();
            use std::io::Write;
            writeln!(out, "year,month,day,precip_m,duration_s,peak_intensity_m_s")?;
            for day in forcing.daily_forcing {
                let (year, month, day, precip, duration, peak) = match day {
                    SharedClimateDailyForcing::NoBreakpoint(d) => {
                        (d.year, d.mon, d.day, d.prcp, d.stmdur, d.mxint)
                    }
                    SharedClimateDailyForcing::Breakpoint(d) => {
                        (d.year, d.mon, d.day, d.prcp, d.stmdur, d.mxint)
                    }
                };
                writeln!(out, "{year},{month},{day},{precip},{duration},{peak}")?;
            }
        }
        [cmd, time, previous, ks, suction] if cmd == "infiltration" => {
            let depth = cumulative_infiltration_m(
                time.parse()?,
                previous.parse()?,
                ks.parse()?,
                suction.parse()?,
            );
            println!("{depth}");
        }
        _ => return Err(USAGE.into()),
    }
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("{err}");
            ExitCode::FAILURE
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn watershed_accepts_only_one_bounded_thread_count() {
        assert!((1..=8).contains(&worker_count(&[]).unwrap()));
        for n in [1, 8, 16] {
            assert_eq!(
                worker_count(&["--threads".into(), n.to_string()]).unwrap(),
                n
            );
        }
        for flags in [
            "--threads",
            "--threads 0",
            "--threads 17",
            "--threads bad",
            "--sediment hourly",
            "--parquet",
            "--forest-sources",
            "--interval-average",
            "--threads 8 --threads 1",
        ] {
            let args = flags
                .split_whitespace()
                .map(String::from)
                .collect::<Vec<_>>();
            assert!(worker_count(&args).is_err());
        }
    }
}

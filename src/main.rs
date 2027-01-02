use openwepp_climate_runtime_adapter::{SharedClimateDailyForcing, build_climate_runtime_request};
use openwepp_input_contract::parsers::slope;
use std::{env, error::Error, fs, path::Path, process::ExitCode};
use wepp_forest_rs::continuous::climate_input;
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

fn watershed_options(args: &[String]) -> Result<(usize, usize, bool), Box<dyn Error>> {
    let mut threads = None;
    let mut memory = None;
    let mut read_ahead = false;
    let mut rest = args;
    while let Some((flag, tail)) = rest.split_first() {
        if flag == "--pass-read-ahead" && !read_ahead {
            read_ahead = true;
            rest = tail;
            continue;
        }
        let (value, next) = tail.split_first().ok_or(USAGE)?;
        let pair = &rest[..2];
        rest = next;
        match flag.as_str() {
            "--threads" if threads.is_none() => {
                threads = Some(worker_count(pair)?);
            }
            "--pass-memory-mib" if memory.is_none() => {
                let allowed = pass_store::MIN_MIB..=usize::MAX / pass_store::MIB;
                let mib = value.parse::<usize>().ok()
                    .filter(|n| allowed.contains(n) && !value.starts_with('+'))
                    .ok_or("--pass-memory-mib requires an integer of at least 512 MiB that fits in bytes")?;
                memory = Some(mib);
            }
            _ => return Err(USAGE.into()),
        }
    }
    Ok((
        threads.unwrap_or(worker_count(&[])?),
        memory.unwrap_or(pass_store::DEFAULT_MIB),
        read_ahead,
    ))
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
wepp-forest-rs watershed pw0.run.toml OUTPUT_DIR [--threads N] [--pass-memory-mib N] [--pass-read-ahead]
  Nominal pass buffer target in MiB, default 1024, minimum 512.
wepp-forest-rs watershed-resume pw0.run.toml CHECKPOINT OUTPUT_DIR [--threads N] [--pass-memory-mib N] [--pass-read-ahead]
wepp-forest-rs pass-boundary pw0.run.toml
wepp-forest-rs inputs SLOPE.slp CLIMATE.cli[.parquet] SOIL MANAGEMENT.man
wepp-forest-rs export-soil SOIL.yaml
wepp-forest-rs export-soil -  (JSON batch on stdin)
wepp-forest-rs forcing CLIMATE.cli[.parquet]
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
  "soil_yaml_schema": "wepp-forest-soil-v1",
  "soil_yaml_schemas": ["wepp-forest-soil-v1", "wepp-forest-soil-v2"],
  "soil_export_format": "7778",
  "climate_parquet_version": 2,
  "climate_parquet_versions": [2, 3],
  "climate_hourly_air": ["bounded_smooth_v1"],
  "hourly_temperature_methods": ["smoothed", "legacy_hrtmp"],
  "default_hourly_temperature": "smoothed",
  "climate_hourly_humidity": ["melodist_h4_v1", "linear_vpd_v1"],
  "snow_albedo_supported": true,
  "snowpack_models": ["legacy_forest", "single_layer_hourly"],
  "default_distributed_hydrology": true,
  "subsurface_solvers": ["d6", "hsb_semi_implicit"],
  "default_subsurface_solver": "d6",
  "rock_fragment_porosity_supported": true,
  "rock_fragment_porosity_defaults": {{"distributed": true, "standard": false}},
  "default_snowpack_model": "single_layer_hourly",
  "default_snow_precipitation_phase": "harder_pomeroy_hourly",
  "harder_pomeroy_hourly_requires": "single_layer_hourly",
  "snow_precipitation_phases": ["legacy_rst", "harder_pomeroy_hourly"],
  "wq_supported": true,
  "wq_daily_schema": "wepp-forest-wq-daily-v2",
  "channel_sediment_daily_supported": true,
  "hillslope_sediment_tracing_supported": true,
  "hillslope_sediment_tracing_version": 1,
  "hillslope_sediment_event_threshold_supported": true,
  "single_user_defined_inputs_supported": false,
  "pollutants_supported": true,
  "pollutants_version": 1,
  "pollutants_hbp_schema": "2.{POLLUTANT_MINOR}",
  "phosphorus_txt_supported": false,
  "default_hbp_profile": "interval_recharge",
  "hbp_write_profiles": [
    {{
      "major": 3,
      "minor": 0,
      "producer": "wepp-forest-rs/interval-recharge-v1",
      "day_minor": 0
    }}
  ],
  "hbp_read_profiles": [
    {{
      "major": 3,
      "minor": 0,
      "producer": "wepp-forest-rs/interval-recharge-v1",
      "day_minor": 0
    }}
  ],
  "recharge_schemas": {{
    "hill": "wepp-forest-hillslope-runfile-v2",
    "watershed": "wepp-forest-watershed-runfile-v3",
    "channel": "wepp-forest-channel-groundwater-v2",
    "projection": "wepp-forest-hill-recharge-v1",
    "ledger": "wepp-forest-reach-groundwater-v1",
    "gauge": "wepp-forest-gauge-groundwater-v2",
    "interval": "wepp-forest-gauge-interval-v2",
    "restart": "wepp-forest-recharge-restart-v2"
  }},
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
        [cmd, deck, checkpoint, out, rest @ ..] if cmd == "watershed-resume" => {
            let (threads, memory, read_ahead) = watershed_options(rest)?;
            channel::replay(
                Path::new(deck),
                Path::new(out),
                threads,
                memory,
                read_ahead,
                Some(Path::new(checkpoint)),
            )?;
        }
        [cmd, deck, out, rest @ ..] if cmd == "watershed" => {
            let (threads, memory, read_ahead) = watershed_options(rest)?;
            channel::run(Path::new(deck), Path::new(out), threads, memory, read_ahead)?;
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
        [cmd, path] if cmd == "export-soil" && path == "-" => {
            let jobs: Vec<(String, String)> = serde_json::from_reader(std::io::stdin().lock())?;
            let mut results = Vec::with_capacity(jobs.len());
            let mut seen = std::collections::HashSet::new();
            for (key, yaml) in &jobs {
                if key.is_empty() || !seen.insert(key) {
                    return Err("expected unique soil identities".into());
                }
                let text = wepp_forest_rs::soil_input::export(yaml)
                    .map_err(|e| format!("soil {key}: {e}"))?;
                results.push((key, text));
            }
            serde_json::to_writer(std::io::stdout().lock(), &results)?;
        }
        [cmd, path] if cmd == "export-soil" && !path.starts_with('-') => {
            let text = wepp_forest_rs::soil_input::export(&fs::read_to_string(path)?)?;
            print!("{text}");
        }
        [cmd, slp, cli, sol, man] if cmd == "inputs" => {
            let slope = slope::parse_slope_file(
                Path::new(slp),
                slope::SlopeParserOptions::compatibility(),
            )?;
            let climate = climate_input::read(Path::new(cli))?.climate;
            let soil = wepp_forest_rs::soil_input::read(Path::new(sol))?;
            let management = wepp_forest_rs::continuous::read_management(Path::new(man))?;
            println!(
                "slope_ofes={} climate_days={} soil_profiles={} management_ofes={}",
                slope.ofe_count,
                climate.daily_records.len(),
                soil.profile.ofes.len(),
                management.topology_count
            );
        }
        [cmd, cli] if cmd == "forcing" => {
            let input = climate_input::read(Path::new(cli))?;
            // Preserve the historical text diagnostic. For v2 show the
            // same unadjusted CLIGEN peak used in both Forest runners.
            let forcing = if input.days.is_some() {
                openwepp_climate_runtime_adapter::build_forest_climate_runtime_request(
                    &input.climate,
                )?
            } else {
                build_climate_runtime_request(&input.climate)?
            };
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
    fn watershed_accepts_one_thread_count_and_one_pass_target_in_either_order() {
        assert!((1..=8).contains(&watershed_options(&[]).unwrap().0));
        for n in [1, 8, 16] {
            assert_eq!(
                watershed_options(&["--threads".into(), n.to_string()])
                    .unwrap()
                    .0,
                n
            );
        }
        assert_eq!(watershed_options(&[]).unwrap().1, 1024);
        for n in [512, 513, 1024, 4096] {
            let mut args = [
                "--threads".into(),
                "3".into(),
                "--pass-memory-mib".into(),
                n.to_string(),
            ];
            for _ in 0..2 {
                assert_eq!(watershed_options(&args).unwrap(), (3, n, false));
                for pos in [0, 2, 4] {
                    let mut flags = args.to_vec();
                    flags.insert(pos, "--pass-read-ahead".into());
                    assert_eq!(watershed_options(&flags).unwrap(), (3, n, true));
                }
                args.rotate_left(2);
            }
        }
        assert!(!watershed_options(&[]).unwrap().2);
        let (_, mib, enabled) = watershed_options(&["--pass-read-ahead".into()]).unwrap();
        assert!(enabled && mib == 1024);
        for flags in [
            "--pass-read-ahead --pass-read-ahead",
            "--pass-read-ahead false",
            "--pass-read-ahead=1",
            "--pass-memory-mib --pass-read-ahead",
            "--pass-memory-mib",
            "--pass-memory-mib 511",
            "--pass-memory-mib 512 --pass-memory-mib 512",
            "--pass-memory-mib 18446744073709551615",
            "--pass-memory-mib +512",
            "--pass-memory-mib -1",
            "--pass-memory-mib 1024.0",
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
            assert!(watershed_options(&args).is_err());
        }
    }
}

use openwepp_climate_runtime_adapter::{SharedClimateDailyForcing, build_climate_runtime_request};
use openwepp_input_contract::parsers::{climate, management, slope, soil};
use std::{env, error::Error, fs, path::Path, process::ExitCode};
mod channel;
mod channel_capacity;
mod pass_boundary;
mod pass_store;
use channel::SedimentMode;
use openwepp_input_contract::parsers::hbp::EventLayout;
use wepp_forest_rs::infiltration::cumulative_infiltration_m;

fn event_layout(args: &[String]) -> Result<EventLayout, Box<dyn Error>> {
    match args {
        [] => Ok(EventLayout::HourlySurfaces),
        [flag] if flag == "--forest-sources" => Ok(EventLayout::ForestSources),
        _ => Err("expected optional --forest-sources".into()),
    }
}

struct WatershedOptions {
    layout: EventLayout,
    sampling: channel::SourceSampling,
    parquet: bool,
    threads: usize,
    sediment: SedimentMode,
}

fn watershed_options(args: &[String]) -> Result<WatershedOptions, Box<dyn Error>> {
    let mut layout = EventLayout::HourlySurfaces;
    let mut parquet = false;
    let mut sediment = None;
    let mut sampling = channel::SourceSampling::Point;
    const MAX_THREADS: usize = 16;
    let mut threads = None;
    let mut args = args.iter();
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--forest-sources" => layout = EventLayout::ForestSources,
            "--parquet" => parquet = true,
            "--threads" => {
                if threads.is_some() {
                    return Err("duplicate --threads".into());
                }
                let n = args
                    .next()
                    .and_then(|arg| arg.parse::<usize>().ok())
                    .filter(|n| (1..=MAX_THREADS).contains(n))
                    .ok_or("--threads requires an integer from 1 to 16")?;
                threads = Some(n);
            }
            "--sediment" => {
                if sediment.is_some() {
                    return Err("duplicate --sediment".into());
                }
                sediment = Some(match args.next().map(String::as_str) {
                    Some("daily") => SedimentMode::Daily,
                    Some("runoff") => SedimentMode::Runoff,
                    Some("hourly") => SedimentMode::Hourly,
                    _ => return Err("--sediment requires daily, runoff or hourly".into()),
                });
            }
            "--interval-average" => sampling = channel::SourceSampling::IntervalAverage,
            _ => return Err(format!("unknown watershed option {arg}").into()),
        }
    }
    let threads = threads
        .unwrap_or_else(|| std::thread::available_parallelism().map_or(1, |n| n.get().min(8)));
    let sediment = sediment.unwrap_or(if layout == EventLayout::ForestSources {
        SedimentMode::Daily
    } else {
        SedimentMode::Auto
    });
    if sediment != SedimentMode::Daily && layout == EventLayout::ForestSources {
        return Err("interval sediment requires hourly HBP passes".into());
    }
    Ok(WatershedOptions {
        layout,
        sampling,
        parquet,
        threads,
        sediment,
    })
}

const USAGE: &str = "wepp-forest-rs run DECK.run.toml [--output daily|element|outlet|boundary|harvest] [--trace YEAR JULIAN_DAY]
wepp-forest-rs run DECK.run.toml --parquet OUTPUT_DIR HILL_ID
wepp-forest-rs --version
wepp-forest-rs capabilities --json
wepp-forest-rs hillslopes OUTPUT_DIR [--forest-sources] DECK.run.toml ...
wepp-forest-rs hillslopes OUTPUT_DIR [--write-pass [--forest-sources]] HILL_ID DECK.run.toml [HILL_ID DECK.run.toml ...]
wepp-forest-rs write-pass DECK.run.toml HILL_ID [--forest-sources] > HILL.hbp
wepp-forest-rs watershed pw0.run.toml OUTPUT_DIR [--threads N] [--forest-sources] [--interval-average] [--sediment daily|runoff|hourly] [--parquet]
wepp-forest-rs pass-boundary pw0.run.toml [--forest-sources]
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
    if (env::var_os("WEPP_WQ_CONFIG").is_some()
        || env::var_os("WEPP_WQ_BUDGET_FILE").is_some()
        || env::var_os("WEPP_WQ_CARBON_FILE").is_some()
        || env::var_os("WEPP_WQ_SURFACE_FILE").is_some()
        || env::var_os("WEPP_WQ_LAYER_FILE").is_some())
        && !matches!(
            args.first().map(String::as_str),
            Some("run" | "write-pass" | "capabilities")
        )
    {
        return Err("WEPP-WQ requires a continuous hillslope run or write-pass".into());
    }
    match args.as_slice() {
        [cmd, flag] if cmd == "capabilities" && flag == "--json" => {
            use openwepp_input_contract::parsers::hbp::POLLUTANT_MINOR;
            use wepp_forest_rs::runfile::{HILLSLOPE, VERSION, WATERSHED};
            println!(
                r#"{{
  "run_file_format": "toml",
  "run_file_version": {VERSION},
  "run_file_schemas": {{"hillslope":"{HILLSLOPE}", "watershed":"{WATERSHED}"}},
  "mofe_supported": true,
  "single_user_defined_inputs_supported": false,
  "pollutants_supported": true,
  "pollutants_version": 1,
  "pollutants_hbp_schema": "2.{POLLUTANT_MINOR}",
  "phosphorus_txt_supported": false,
  "hbp_supported": true,
  "hbp_schema_major": 2,
  "hbp_schema_minor": 1,
  "hbp_pass_family": "H*.hbp",
  "hbp_calendar_policy": "wepp-gregorian-v1"
}}"#
            );
        }
        [cmd, deck, flag, output, id] if cmd == "run" && flag == "--parquet" => {
            wepp_forest_rs::continuous::run_parquet(
                Path::new(output),
                vec![(id.parse()?, Path::new(deck))],
                false,
            )?;
        }
        [cmd, output, pairs @ ..] if cmd == "hillslopes" => {
            if !pairs
                .first()
                .is_some_and(|s| s == "--write-pass" || s.parse::<i32>().is_ok())
            {
                let forest = pairs.first().is_some_and(|s| s == "--forest-sources");
                return wepp_forest_rs::continuous::run_hillslopes(
                    Path::new(output),
                    &pairs[usize::from(forest)..],
                    forest,
                );
            }
            let write_pass = pairs.first().is_some_and(|flag| flag == "--write-pass");
            let forest_sources =
                write_pass && pairs.get(1).is_some_and(|s| s == "--forest-sources");
            let pairs = &pairs[usize::from(write_pass) + usize::from(forest_sources)..];
            if pairs.len() % 2 != 0 {
                return Err(USAGE.into());
            }
            let decks = pairs
                .chunks_exact(2)
                .map(|pair| pair[0].parse::<i32>().map(|id| (id, Path::new(&pair[1]))))
                .collect::<Result<Vec<_>, _>>()?;
            wepp_forest_rs::continuous::run_parquet_with_sources(
                Path::new(output),
                decks,
                write_pass,
                forest_sources,
            )?;
        }
        [cmd, deck, out, rest @ ..] if cmd == "watershed" => {
            let options = watershed_options(rest)?;
            channel::run(
                Path::new(deck),
                Path::new(out),
                options.layout,
                options.sampling,
                options.sediment,
                options.parquet,
                options.threads,
            )?
        }
        [cmd, deck, id, rest @ ..] if cmd == "write-pass" => {
            use wepp_forest_rs::continuous::Output;
            let mode = match event_layout(rest)? {
                EventLayout::HourlySurfaces => Output::Pass(id.parse()?),
                EventLayout::ForestSources => Output::ForestPass(id.parse()?),
            };
            wepp_forest_rs::continuous::run_output(
                Path::new(deck),
                None,
                mode,
                &mut std::io::stdout().lock(),
            )?;
        }
        [cmd, deck, rest @ ..] if cmd == "pass-boundary" => {
            pass_boundary::read(
                Path::new(deck),
                &mut std::io::stdout().lock(),
                event_layout(rest)?,
            )?;
        }
        [cmd, deck, rest @ ..] if cmd == "run" => {
            let (mode, rest) = match rest {
                [flag, view, tail @ ..] if flag == "--output" => (
                    match view.as_str() {
                        "boundary" => wepp_forest_rs::continuous::Output::Boundary,
                        "harvest" => wepp_forest_rs::continuous::Output::Harvest,
                        "element" => wepp_forest_rs::continuous::Output::Element,
                        "outlet" => wepp_forest_rs::continuous::Output::Outlet,
                        "daily" => wepp_forest_rs::continuous::Output::Daily,
                        _ => {
                            return Err(
                                "expected daily, element, outlet, boundary or harvest".into()
                            );
                        }
                    },
                    tail,
                ),
                tail => (wepp_forest_rs::continuous::Output::Daily, tail),
            };
            let trace = match rest {
                [] => None,
                [flag, y, j] if flag == "--trace" => Some((y.parse()?, j.parse()?)),
                _ => return Err(USAGE.into()),
            };
            wepp_forest_rs::continuous::run_output(
                Path::new(deck),
                trace,
                mode,
                &mut std::io::stdout().lock(),
            )?;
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
            let management =
                management::parse_management_from_path(man, management::ParseMode::Compatibility)?;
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
    fn watershed_threads_are_bounded_and_independent_of_report_flags() {
        for n in [1, 8, 16] {
            let args = [
                "--interval-average".into(),
                "--threads".into(),
                n.to_string(),
                "--parquet".into(),
                "--forest-sources".into(),
            ];
            let options = watershed_options(&args).unwrap();
            assert_eq!(options.sediment, SedimentMode::Daily);
            assert_eq!(options.threads, n);
            assert!(options.parquet && options.layout == EventLayout::ForestSources);
            assert!(options.sampling == channel::SourceSampling::IntervalAverage);
        }
        assert!((1..=8).contains(&watershed_options(&[]).unwrap().threads));
        assert_eq!(watershed_options(&[]).unwrap().sediment, SedimentMode::Auto);
        for (flag, expected) in [
            ("daily", SedimentMode::Daily),
            ("runoff", SedimentMode::Runoff),
            ("hourly", SedimentMode::Hourly),
        ] {
            let options = watershed_options(&["--sediment".into(), flag.into()]).unwrap();
            assert_eq!(options.sediment, expected);
            assert!(options.sampling == channel::SourceSampling::Point);
        }
        for flags in [
            "--threads",
            "--threads 0",
            "--threads 17",
            "--threads bad",
            "--sediment",
            "--sediment bad",
            "--sediment storage --parquet",
            "--forest-sources --sediment storage",
            "--forest-sources --sediment hourly",
            "--sediment runoff --forest-sources",
            "--sediment daily --sediment hourly",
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

// Scratch-only snow replay for the fixed S12 CLIGEN decks. Compiled by partition.py.
#![allow(dead_code, unused_mut)]
use openwepp_climate_runtime_adapter::{
    SharedClimateDailyForcing, build_forest_climate_runtime_request,
};
use openwepp_input_contract::parsers::{climate, slope, soil};
use std::{
    io::{self, BufRead, Read, Write},
    path::Path,
};

macro_rules! control_tests {
    ($($item:item)*) => {};
}
mod phase;
mod portable;
mod solar;
mod winter;
type Depth = f64;
mod standard {
    use super::{phase, precipitation, solar};
    type Depth = f32;
    #[path = "../winter.rs"]
    pub(super) mod winter;
}
mod precipitation {
    // These decks have no external rain clock. receive() always gets None.
    pub struct TimedRain {
        pub omitted_m: f64,
        pub hourly_m: [f64; 24],
    }
}
mod runfile {
    pub enum PrecipitationPhase {
        LegacyRst,
        HarderPomeroyHourly,
    }
    pub struct Snow {
        pub precipitation_phase: PrecipitationPhase,
        pub hp_phase_temperature_offset_c: f64,
        pub newsnw: f64,
        pub rst: f64,
        pub ssd: f64,
    }
    impl Snow {
        pub fn solar_ratio(&self) -> f32 {
            1.0
        }
    }
}
fn main() {
    let args = std::env::args().collect::<Vec<_>>();
    let stem = Path::new(&args[1]);
    let climate = climate::parse_climate_file(
        stem.with_extension("cli"),
        climate::ParserMode::Compatibility(Default::default()),
    )
    .unwrap();
    let forcing = build_forest_climate_runtime_request(&climate).unwrap();
    let slope = slope::parse_slope_file(
        &stem.with_extension("slp"),
        slope::SlopeParserOptions::compatibility(),
    )
    .unwrap();
    let profile = soil::parse_soil(
        &std::fs::read_to_string(stem.with_extension("sol")).unwrap(),
        soil::SoilParserOptions {
            mode: soil::ParserMode::Compatibility,
            allow_legacy_aliases: true,
            ..Default::default()
        },
    )
    .unwrap();
    assert!(!profile.ksflag && profile.datver != soil::SoilDatver::V2006_2);
    assert_eq!(climate.metadata.ibyear, 1980);
    let mut presence = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    assert_eq!(args.len(), slope.ofes.len() + 4);
    // The station search starts from a bare pack and evolves its own
    // opening state. Only the basin diagnostic reads archived presence.
    let station = matches!(args[2].as_str(), "RST" | "HP");
    loop {
        let mut line = String::new();
        let (rst, offset) = if station {
            if presence.read_line(&mut line).unwrap() == 0 {
                break;
            }
            let value = line.trim().parse::<f64>().unwrap();
            if args[2] == "RST" {
                (value, 0.)
            } else {
                (-1.5, value)
            }
        } else {
            (args[2].parse().unwrap(), args[3].parse().unwrap())
        };
        let mut next = f32::INFINITY;
        for (i, plane) in slope.ofes.iter().enumerate() {
            let cover = args[4 + i].parse::<f32>().unwrap();
            let rise: f32 = plane
                .points
                .windows(2)
                .rev()
                .map(|p| {
                    (p[1].xinput as f32 - p[0].xinput as f32)
                        * (p[0].slpinp as f32 + p[1].slpinp as f32)
                        / 2.
                })
                .sum();
            let gradient = rise / plane.points.last().unwrap().xinput as f32;
            assert!(gradient > 0.);
            let geo = solar::geometry(climate.metadata.deglat as f32, gradient, plane.azm as f32);
            // Run the same Forest branches with the two production water precisions.
            macro_rules! history {
                ($pack:ty,$depth:ty,$hp:expr,$distributed:expr) => {{
                    let mut pack = <$pack>::default();
                    pack.density = 100.;
                    let params = runfile::Snow {
                        precipitation_phase: if $hp {
                            runfile::PrecipitationPhase::HarderPomeroyHourly
                        } else {
                            runfile::PrecipitationPhase::LegacyRst
                        },
                        newsnw: 100.,
                        hp_phase_temperature_offset_c: offset,
                        rst,
                        ssd: 250.,
                    };
                    let mut opening = [0u8; 16_802];
                    if !station {
                        presence.read_exact(&mut opening).unwrap();
                    }
                    let mut j = 0;
                    for (idx, day) in forcing.daily_forcing.iter().take(opening.len()).enumerate() {
                        let SharedClimateDailyForcing::NoBreakpoint(d) = day else {
                            panic!("unexpected breakpoint")
                        };
                        if (d.mon, d.day) == (1, 1) {
                            j = 0;
                        }
                        j += 1;
                        let mut p = (d.prcp * 1000.) as f32;
                        let mut snow = 0.;
                        let mut rain = d.prcp * 1000.;
                        let mut trace = 0.;
                        let mut rm = if $distributed {
                            d.prcp as $depth
                        } else {
                            (p * 0.001) as $depth
                        };
                        // With frost and external clocks disabled, only the presence
                        // of a pack affects dispatch. Cover enters after the split.
                        let has_snow = if station {
                            pack.depth > 0.
                        } else {
                            opening[idx] != 0
                        };
                        if d.tmin <= 0. || has_snow || pack.pending() {
                            let input = pack.receive(d, j, None);
                            p = input.precip_mm as f32;
                            trace = f64::from(input.omitted_m) * 1000.;
                            let sky = solar::sunmap(d.rad as f32, j, geo);
                            let r = pack
                                .step(
                                    d,
                                    j,
                                    sky,
                                    geo.radlat,
                                    cover,
                                    &params,
                                    input,
                                    false,
                                    idx == 0,
                                    |_, _, _, _, _| {},
                                )
                                .unwrap();
                            next = next.min(r.next_rst);
                            snow = r.snow_mm;
                            rain = r.rain_mm;
                            rm = if !r.bare_rain {
                                r.hourly.iter().sum::<$depth>()
                            } else if $distributed {
                                d.prcp as $depth
                            } else {
                                (p * 0.001) as $depth
                            };
                        } else {
                            pack.end_winter();
                        }
                        if station {
                            out.write_all(&((pack.swe() * 1000.) as f32).to_le_bytes())
                                .unwrap();
                            continue;
                        }
                        for v in [
                            f64::from(p),
                            f64::from((pack.swe() * 1000.) as f32),
                            f64::from((rm * 1000.) as f32),
                            snow,
                            rain,
                            trace,
                        ] {
                            out.write_all(&v.to_le_bytes()).unwrap();
                        }
                    }
                }};
            }
            match (args[2].as_str(), args[3].as_str()) {
                ("RST", "D") => history!(winter::Snow, f64, false, true),
                ("HP", "D") => history!(winter::Snow, f64, true, true),
                ("RST", "S") => history!(standard::winter::Snow, f32, false, false),
                ("HP", "S") => history!(standard::winter::Snow, f32, true, false),
                _ => {
                    history!(winter::Snow, f64, false, true);
                    history!(winter::Snow, f64, true, true);
                    history!(standard::winter::Snow, f32, false, false);
                    history!(standard::winter::Snow, f32, true, false);
                }
            }
        }
        if !station {
            break;
        }
        out.write_all(&next.to_le_bytes()).unwrap();
        out.flush().unwrap();
    }
}

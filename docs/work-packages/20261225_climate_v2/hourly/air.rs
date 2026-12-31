// Scratch probe. Use production readers, hourly selection and phase solver
// with observed wet-hour scoring outside the winter activation gate.
use openwepp_climate_runtime_adapter::{
    SharedClimateDailyForcing::NoBreakpoint, build_forest_climate_runtime_request,
};
use std::io::{self, Write};
use wepp_forest_rs::continuous::{climate_input, temperature};
mod phase;

fn main() {
    let mut out = io::BufWriter::new(io::stdout().lock());
    let file = std::env::args_os().nth(1).unwrap();
    let input = climate_input::read(std::path::Path::new(&file)).unwrap();
    let forcing = build_forest_climate_runtime_request(&input.climate).unwrap();
    let air = temperature::resolve(
        None,
        input.hourly_air,
        input.climate.metadata.deglat,
        &forcing.daily_forcing,
        &[],
    )
    .unwrap()
    .unwrap();
    for ((row, aux), x) in forcing
        .daily_forcing
        .iter()
        .zip(input.days.unwrap())
        .zip(air)
    {
        let NoBreakpoint(d) = row else { unreachable!() };
        let pair = match aux.humidity {
            climate_input::Humidity::RelativePct { min, max } => {
                phase::Humidity::RelativePct { min, max }
            }
            _ => panic!("expected H4"),
        };
        for t in x {
            let t = f64::from(t);
            let td = pair.dew_point(t, d.tmin, d.tmax).unwrap();
            let snow = phase::snow_fraction(t, td, 0.).unwrap();
            writeln!(out, "{t},{snow},{}", u8::from(aux.source_observed)).unwrap();
        }
    }
}

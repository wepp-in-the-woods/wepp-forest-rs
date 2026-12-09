//! P23 single-plane melt path from Forest b96bfced DISAG, IDAT, IRS,
//! GRNA, REID, RDAT and QINF (Stone, Meyer and Forest contributors).
use crate::infiltration::cumulative_infiltration_m;
use openwepp_climate_runtime_adapter::{SharedClimateDailyForcing, build_climate_runtime_request};
use openwepp_input_contract::parsers::climate;
use std::error::Error;
#[path = "../examples/p23-day94/state.rs"]
mod state;
use state::*;

#[derive(Default, Clone, Copy)]
pub struct Row {
    pub time: f32,
    pub liquid: f32,
    pub infiltration: f32,
    pub excess: f32,
}

fn equivalent_friction() -> f32 {
    let relative_roughness = (ROUGHNESS_M / INITIAL_ROUGHNESS_M).min(1.);
    let initial = (3.024 - 5.042 * (-161. * INITIAL_ROUGHNESS_M).exp()).exp();
    let rough = 0.5 * initial.powf(1.128) * (-3.088 * (1. - relative_roughness)).exp();
    let live = CANOPY_HEIGHT_M / MAX_HEIGHT_M * MAX_LIVE_FRICTION;
    let interrill = rough.max(4.07) - 4.07 + 14.5 * INTERRILL_COVER.powf(1.5544) + 4.07 + live;
    let rill = 4.5 * RILL_COVER.powf(1.5544) + live + 1.11;
    interrill + RILL_WIDTH_M / RILL_SPACING_M * (rill - interrill)
}

pub fn replay() -> Result<(Vec<Row>, f32, f32), Box<dyn Error>> {
    let deck = climate::parse_climate_from_str(
        include_str!("../examples/p23-day94/p23.cli"),
        climate::ParserMode::Compatibility(Default::default()),
    )?;
    let forcing = build_climate_runtime_request(&deck)?;
    let [SharedClimateDailyForcing::NoBreakpoint(day)] = forcing.daily_forcing.as_slice() else {
        return Err("expected one CLIGEN day".into());
    };
    let melt: f32 = HOURLY_MELT_M.iter().sum();
    if (day.year, day.mon, day.day) != (1, 4, 4) || (day.prcp - melt as f64).abs() > 1e-9 {
        return Err("winter capture and climate day differ".into());
    }
    let duration = 3600. * HOURLY_MELT_M.iter().filter(|depth| **depth > 0.).count() as f32;
    let intensity = melt / duration;
    let average = |value: f32| value * LENGTH_M / LENGTH_M;
    let ks = average(KS_M_S);
    let suction = average(SUCTION_M);
    let depression = average(
        (0.112 * ROUGHNESS_M + 3.1 * ROUGHNESS_M * ROUGHNESS_M - 1.2 * ROUGHNESS_M * SLOPE).max(0.),
    );
    if depression > 0. || intensity <= ks {
        return Err("outside the captured IRS branch".into());
    }
    let mut storage = average(
        LAYERS_UL_FROZEN_ST_M
            .iter()
            .map(|[limit, ice, water]| ((limit - ice).max(0.) - water).max(0.))
            .sum(),
    );
    let mut times = vec![0.];
    let mut grid = 300.;
    let mut fraction = 0.;
    for _ in 0..10 {
        fraction += 0.1;
        let boundary = fraction * duration;
        while grid < boundary - 54. {
            times.push(grid);
            grid += 300.;
        }
        if (grid - boundary).abs() <= 54. {
            grid += 300.;
        }
        times.push(boundary);
    }
    let mut rows = vec![Row::default()];
    let dead_mass = (RESIDUE_KG_M2 * 10000.).min(8000.);
    let mut remaining =
        (RESIDUE_COVER * ((0.000627 * dead_mass - 3.73349e-8 * dead_mass.powi(2)) / 1000.)) as f64;
    let mut pond = None;
    let mut wet_duration = 0.;
    let mut terminal_rate = 0.;
    for (index, interval) in times.windows(2).enumerate() {
        let start = interval[0];
        let end = interval[1];
        let dt = end - start;
        let mut rate = intensity;
        if remaining > 0. {
            let input = (rate * dt) as f64;
            rate = ((input - remaining).max(0.) as f32) / dt;
            remaining = (remaining - input).max(0.);
        }
        let mut prev = *rows.last().unwrap();
        let liquid = prev.liquid + rate * dt;
        storage += average(MIN_PERC_M_S) * dt;
        let was_ponded = pond.is_some();
        if !was_ponded && rate > ks {
            let threshold = ks * suction / (rate - ks);
            if liquid - prev.excess - threshold > 0.0001 {
                let onset = ((threshold - prev.liquid + prev.excess) / rate + start).max(start);
                if onset > start {
                    let infiltration = (prev.infiltration + rate * (onset - start)).min(storage);
                    prev = Row {
                        time: onset,
                        liquid: prev.liquid + infiltration - prev.infiltration,
                        infiltration,
                        excess: prev.excess,
                    };
                    rows.push(prev);
                }
                let ratio = ((prev.liquid - rows[index].excess) / suction) as f64;
                let shift = ((suction / ks) as f64 * (ratio - (1. + ratio).ln())) as f32;
                pond = Some((onset, shift));
            }
        }
        let mut infiltration = liquid - prev.excess;
        if let Some((onset, shift)) = pond {
            infiltration =
                cumulative_infiltration_m(end - onset + shift, prev.infiltration, ks, suction);
            if was_ponded && liquid - infiltration - prev.excess < 0.0001 {
                infiltration = liquid - prev.excess;
                pond = None;
            }
        }
        infiltration = infiltration.min(storage);
        let excess = if pond.is_some() || infiltration >= storage {
            liquid - infiltration
        } else {
            prev.excess
        };
        if excess > prev.excess {
            wet_duration = wet_duration + end - prev.time;
            terminal_rate = ((infiltration - prev.infiltration) / (end - prev.time)).max(0.);
        }
        rows.push(Row {
            time: end,
            liquid,
            infiltration,
            excess,
        });
    }
    let last = rows.last_mut().unwrap();
    let storm = if last.excess < 0.0001 {
        0.
    } else {
        last.excess
    };
    last.infiltration = last.liquid - last.excess;
    let mut runoff = storm;
    if storm > 0. && terminal_rate > 0. {
        let exponent = 1.5;
        let alpha = (SLOPE * 8. * 9.807 / equivalent_friction()).sqrt();
        let velocity = storm / wet_duration;
        let relative_time =
            (LENGTH_M / (alpha * velocity.powf(exponent - 1.))).powf(1. / exponent) / wet_duration;
        let relative_rate = terminal_rate / velocity;
        let ratio = (relative_rate + 1.) / relative_rate;
        let factor = if relative_time >= ratio.powf(1. / exponent) {
            1. / (exponent + 1.) * (relative_rate + 1.) / relative_rate
                * relative_time.powf(-exponent)
        } else {
            1. - exponent / (exponent + 1.)
                * (relative_rate / (relative_rate + 1.)).powf(1. / exponent)
                * relative_time
        };
        runoff *= factor;
    }
    Ok((rows, storm, runoff))
}

#[cfg(test)]
mod tests {
    #[test]
    fn p23_recession() {
        let (rows, storm, q) = super::replay().unwrap();
        assert_eq!(rows.len(), 61);
        assert!((storm * 1000. - 0.239420682).abs() < 0.00005);
        assert!((q * 1000. - 0.04380913).abs() < 0.00005);
    }
}

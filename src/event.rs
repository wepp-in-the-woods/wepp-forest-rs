//! Single-plane rainfall and melt paths from Forest b96bfced DISAG, IDAT, IRS,
//! GRNA, REID, RDAT and QINF (Stone, Meyer and Forest contributors).
use crate::infiltration::cumulative_infiltration_m;
use openwepp_climate_runtime_adapter::{SharedClimateDailyForcing, build_climate_runtime_request};
use openwepp_input_contract::parsers::climate;
use std::error::Error;
pub(crate) mod ponding;
#[path = "../examples/p23-day94/state.rs"]
mod state;
use state::*;

#[derive(Default, Clone, Copy)]
pub struct Row {
    pub ponding_periods: usize,
    pub time: f32,
    pub liquid: f32,
    /// GRNA RRATE at this endpoint, used by REID on the following interval (m/s).
    pub rainfall_rate: f32,
    pub infiltration: f32,
    pub excess: f32,
}

pub struct Surface {
    pub canopy_height_m: f32,
    pub initial_roughness_m: f32,
    pub interrill_cover: f32,
    pub max_height_m: f32,
    pub max_live_friction: f32,
    pub rill_cover: f32,
    pub rill_spacing_m: f32,
    pub rill_width_m: f32,
    pub roughness_m: f32,
    pub length_m: f32,
    pub slope: f32,
}

fn live_friction(surface: &Surface) -> f32 {
    if surface.max_height_m > 0. {
        surface.canopy_height_m / surface.max_height_m * surface.max_live_friction
    } else {
        0.
    }
}

pub(crate) fn rill_friction(surface: &Surface) -> f32 {
    4.5 * surface.rill_cover.powf(1.5544) + live_friction(surface) + 1.11
}

fn equivalent_friction(surface: &Surface) -> f32 {
    let relative_roughness = (surface.roughness_m / surface.initial_roughness_m).min(1.);
    let initial = (3.024 - 5.042 * (-161. * surface.initial_roughness_m).exp()).exp();
    let rough = 0.5 * initial.powf(1.128) * (-3.088 * (1. - relative_roughness)).exp();
    let live = live_friction(surface);
    let interrill =
        rough.max(4.07) - 4.07 + 14.5 * surface.interrill_cover.powf(1.5544) + 4.07 + live;
    let rill = rill_friction(surface);
    let fraction = surface.rill_width_m / surface.rill_spacing_m;
    if fraction < 1. {
        interrill + fraction * (rill - interrill)
    } else {
        interrill
    }
}

pub fn alpha(surface: &Surface) -> f32 {
    (surface.slope * 8. * 9.807 / equivalent_friction(surface)).sqrt()
}
// MIXPEAK adds the maximum hourly return to the physical rainfall peak.
pub fn mixed_peak(surface: &Surface, rows: &[Row], rain_depth: f32, max_hourly_return: f32) -> f32 {
    mixed_peak_from_origin(surface, rows, rain_depth, max_hourly_return, 0.).0
}

pub(crate) fn mixed_peak_from_origin(
    surface: &Surface,
    rows: &[Row],
    rain_depth: f32,
    max_hourly_return: f32,
    mut origin: f64,
) -> (f32, f32) {
    // MIXPEAK saves and restores PSIINV state around the rain-only calculation.
    let (rain_peak, _) = PeakForcing {
        alpha: alpha(surface),
        length: surface.length_m,
        local_length: surface.length_m,
        storm: rain_depth,
        surplus: 0.,
        rain_duration: 0.,
    }
    .solve(rows, multiple_ponds(rows), 0., &mut origin);
    let combined = irs_peak(rain_peak + max_hourly_return / 3600.);
    // Forest MIXPEAK also retains the storm-only peak for MIXPASS.
    let storm = if rain_depth > 0. {
        rain_depth / (rain_depth / irs_peak(rain_peak)).min(86400.)
    } else {
        0.
    };
    (combined, storm)
}

// Forest src/irs.for:733 and src/mixpeak.for:86 guard the divisor in
// depth / peak. The higher replacement has no documented physical basis.
// Preserve the discontinuity for parity. See archive parity roads.md, 1602.
fn irs_peak(peak_m_s: f32) -> f32 {
    const LEGACY_CUTOFF_M_S: f32 = 3.6e-8;
    const LEGACY_REPLACEMENT_M_S: f32 = 3.63e-8;
    if peak_m_s < LEGACY_CUTOFF_M_S {
        LEGACY_REPLACEMENT_M_S
    } else {
        peak_m_s
    }
}

// Forest IRS: daily WATBAL surplus augments positive excess intervals before
// HDRIVE. APPMTH receives total runoff and the original maximum excess rate.
pub fn peak_with_return(
    alpha: f32,
    length: f32,
    rows: &[Row],
    storm: f32,
    surplus: f32,
    rain_duration: f32,
    floor: f32,
) -> (f32, f32) {
    let (peak, excess) = PeakForcing {
        alpha,
        length,
        local_length: length,
        storm,
        surplus,
        rain_duration,
    }
    .solve(rows, multiple_ponds(rows), floor, &mut 0.);
    (peak, excess.duration)
}

#[derive(Clone, Copy, Default)]
pub(crate) struct ExcessProfile {
    pub duration: f32,
    end: f32,
    maximum: f32,
}

impl ExcessProfile {
    // IRS case 3 retains the upstream time axis and scales its rates
    // by the new runoff depth divided by the upstream runoff depth.
    pub fn runon(self, upstream: f32, runoff: f32, length: f32, alpha: f32) -> (f32, Self) {
        let maximum = self.maximum / upstream * runoff;
        let profile = Self {
            maximum,
            duration: 0.,
            end: self.end,
        };
        let peak = if self.end > 0. && maximum > 0. {
            irs_peak(approximate_rate(runoff, self.end, maximum, length, alpha))
        } else {
            0.
        };
        (peak, profile)
    }
}

#[derive(Clone, Copy)]
pub(crate) struct PeakForcing {
    pub alpha: f32,
    pub length: f32,
    pub local_length: f32,
    pub storm: f32,
    pub surplus: f32,
    pub rain_duration: f32,
}
pub(crate) fn multiple_ponds(rows: &[Row]) -> bool {
    rows.last().is_some_and(|row| row.ponding_periods > 1)
}
impl PeakForcing {
    pub fn solve_irs(
        self,
        rows: &[Row],
        use_characteristics: bool,
        origin: &mut f64,
    ) -> (f32, ExcessProfile) {
        let (peak, profile) = self.solve(rows, use_characteristics, 0., origin);
        // An empty profile has no event and must retain its zero peak.
        if profile.duration > 0. {
            (irs_peak(peak), profile)
        } else {
            (peak, profile)
        }
    }

    pub fn solve(
        self,
        rows: &[Row],
        use_characteristics: bool,
        floor: f32,
        origin: &mut f64,
    ) -> (f32, ExcessProfile) {
        let Self {
            alpha,
            length,
            local_length,
            storm,
            surplus,
            rain_duration,
        } = self;
        let runoff = storm + surplus;
        if runoff < 1e-8 {
            return (0., ExcessProfile::default());
        }
        let mut duration = 0.;
        let mut maximum = 0f32;
        let mut end = 0.;
        for interval in rows.windows(2) {
            let excess = interval[1].excess - interval[0].excess;
            let step = interval[1].time - interval[0].time;
            if excess > 0. && step > 0. {
                end = interval[1].time;
                duration += step;
                maximum = maximum.max(excess / step);
            }
        }
        // IRS augments intervals above its active-rate threshold. Keep
        // the maximum used by APPMTH and subsequent runon in that frame.
        if duration > 0. && storm > 0. && surplus > 1e-6 && maximum > 1e-10 {
            maximum += surplus / duration;
        }
        if duration == 0. || storm == 0. {
            if surplus <= 1e-6 {
                return (0., ExcessProfile::default());
            }
            duration = if rain_duration > 0. {
                rain_duration
            } else {
                86400.
            };
            maximum = surplus / duration;
            end = duration;
        } else if use_characteristics {
            return (
                characteristic_peak(
                    rows,
                    alpha,
                    length,
                    local_length,
                    runoff,
                    surplus / duration,
                    origin,
                )
                .max(floor),
                ExcessProfile {
                    duration,
                    maximum,
                    end,
                },
            );
        }
        (
            approximate_rate(runoff, duration, maximum, length, alpha).max(floor),
            ExcessProfile {
                duration,
                maximum,
                end,
            },
        )
    }
}

fn approximate_rate(runoff: f32, duration: f32, maximum: f32, length: f32, alpha: f32) -> f32 {
    let mean = runoff / duration;
    let time = (length / (alpha * mean.sqrt())).powf(2. / 3.) / duration;
    let ratio = mean / maximum;
    let factor = if time >= 1. {
        time.powf(-1.5)
    } else if ratio < 1. {
        let coeff = 0.6 * (1. - ratio);
        let dividing_time = (1. - (1. - 4. * coeff * ratio).sqrt()) / (2. * coeff);
        if time > dividing_time {
            1. / time
        } else {
            (1. - coeff * time) / ratio
        }
    } else {
        1.
    };
    mean * factor
}

fn characteristic_peak(
    rows: &[Row],
    alpha: f32,
    length: f32,
    local_length: f32,
    storm: f32,
    surplus_rate: f32,
    prior_origin: &mut f64,
) -> f32 {
    let last = rows
        .windows(2)
        .rposition(|pair| pair[1].excess > pair[0].excess)
        .map_or(0, |i| i + 1);
    let mut times = vec![0f64];
    let mut cumulative = vec![0f64];
    let mut rates = Vec::new();
    for pair in rows[..=last].windows(2) {
        let dt = pair[1].time - pair[0].time;
        if dt <= 0. {
            continue;
        }
        let excess_rate = (pair[1].excess - pair[0].excess) / dt;
        let rate = if excess_rate > 1e-10 {
            excess_rate + surplus_rate
        } else {
            1e-10
        };
        rates.push(f64::from(rate));
        times.push(pair[1].time.into());
        cumulative.push(cumulative.last().unwrap() + f64::from(rate * dt));
    }
    let mut maximum = 0f64;
    let mut volume = 0.;
    let mut previous = 0.;
    let end_of_excess = *times.last().unwrap();
    let depth_at = |time: f64, length: f32, prior_origin: &mut f64| {
        let upper_time = time.min(end_of_excess);
        let index = times
            .partition_point(|t| *t < upper_time)
            .min(times.len() - 1);
        let recession = (time - end_of_excess).max(0.);
        let end_integral = cumulative[index] - rates[index - 1] * (times[index] - upper_time);
        let mut lower = 0.;
        let mut upper = upper_time;
        let mut origin = 0.;
        let mut depth = end_integral;
        for iteration in 0..64 {
            let start = times[..index]
                .partition_point(|time| *time <= origin)
                .saturating_sub(1);
            let from = cumulative[start] + rates[start] * (origin - times[start]);
            let mut integral = 0.;
            let mut derivative = 0.;
            let mut previous_depth = 0f64;
            for step in start..index {
                let total = if step + 1 == index {
                    end_integral
                } else {
                    cumulative[step + 1]
                };
                let next = (total - from).max(0.);
                integral += (next.powf(1.5) - previous_depth.powf(1.5)) / rates[step];
                derivative += (next.sqrt() - previous_depth.sqrt()) / rates[step];
                previous_depth = next;
            }
            depth = previous_depth;
            let travel = f64::from(alpha) * (integral + 1.5 * recession * depth.sqrt());
            let residual = travel - f64::from(length);
            if iteration == 0 && residual <= 0. {
                break;
            }
            if iteration == 0 {
                origin = if *prior_origin > 0. && *prior_origin < upper {
                    *prior_origin
                } else {
                    0.5 * upper
                };
                continue;
            }
            if residual.abs() < 0.005 * f64::from(length) || upper - lower < 1e-5 {
                break;
            }
            if residual > 0. {
                lower = origin;
            } else {
                upper = origin;
            }
            let slope = 1.5
                * f64::from(alpha)
                * rates[start]
                * (derivative
                    + if depth > 0. {
                        0.5 * recession / depth.sqrt()
                    } else {
                        0.
                    });
            let next = origin + residual / slope;
            origin = if next <= lower {
                (lower + origin) * 0.5
            } else if next < upper {
                next
            } else {
                (upper + origin) * 0.5
            };
        }
        // PHI can resolve a characteristic from the divide without calling
        // PSIINV. Its previous inverse origin survives those samples.
        if origin > 0. {
            *prior_origin = origin;
        }
        depth
    };
    for end in 1..times.len() + 199 {
        let index = end.min(times.len() - 1);
        let time = times[index] + (end - index) as f64 * 60.;
        let depth = depth_at(time, length, prior_origin);
        let discharge = f64::from(alpha / length) * depth.powf(1.5);
        maximum = maximum.max(discharge);
        let dt = if end > index {
            60.
        } else {
            times[index] - times[index - 1]
        };
        volume += 0.5 * (previous + discharge) * dt;
        if volume >= 0.95 * f64::from(storm) || end + 1 == times.len() + 199 {
            // HDRIVE probes at RDAT's local LEN after the volume cutoff.
            depth_at(time + 60., local_length, prior_origin);
            break;
        }
        previous = discharge;
    }
    maximum as f32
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
    let surface = Surface {
        canopy_height_m: CANOPY_HEIGHT_M,
        initial_roughness_m: INITIAL_ROUGHNESS_M,
        interrill_cover: INTERRILL_COVER,
        max_height_m: MAX_HEIGHT_M,
        max_live_friction: MAX_LIVE_FRICTION,
        rill_cover: RILL_COVER,
        rill_spacing_m: RILL_SPACING_M,
        rill_width_m: RILL_WIDTH_M,
        roughness_m: ROUGHNESS_M,
        length_m: LENGTH_M,
        slope: SLOPE,
    };
    let shape = melt_shape(&HOURLY_MELT_M)?;
    solve(
        &surface,
        &shape,
        HOURLY_MELT_M.iter().filter(|v| **v > 0.).count() as f32 * 3600.,
        KS_M_S,
        SUCTION_M,
        &LAYERS_UL_FROZEN_ST_M,
        MIN_PERC_M_S,
        interception(RESIDUE_KG_M2, RESIDUE_COVER),
    )
}

pub fn interception(mass: f32, cover: f32) -> f32 {
    let dead = (mass * 10000.).min(8000.);
    cover * ((0.000627 * dead - 3.73349e-8 * dead.powi(2)) / 1000.)
}

/// DISAG counts wet hours and locates the first peak within that support.
pub fn melt_shape(hourly: &[f32; 24]) -> Result<Vec<(f32, f32)>, Box<dyn Error>> {
    Ok(melt_event(hourly)?.0)
}

// Return the DISAG peak fraction used by WSHDRV along with the IDAT profile.
pub(crate) fn melt_event(hourly: &[f32; 24]) -> Result<(Vec<(f32, f32)>, f32), Box<dyn Error>> {
    let wet: Vec<_> = hourly.iter().copied().filter(|v| *v > 0.).collect();
    if wet.is_empty() {
        return Ok((vec![], 0.));
    }
    let count = wet.len() as f32;
    let duration = count * 3600.;
    let depth: f32 = wet.iter().sum();
    let peak = wet.iter().copied().fold(0., f32::max);
    let index = wet.iter().position(|&v| v == peak).unwrap() + 1;
    // DISAG fits only the positive hours. Repeated REAL addition can
    // put the computed mean below every identical sample.
    let ratio = if wet.iter().all(|&v| v == peak) {
        1.
    } else {
        peak / (depth / count)
    };
    let timep = index as f32 / count;
    let shape =
        openwepp_climate_runtime_adapter::forest_event_shape(depth, duration, timep, ratio)?;
    // CONST uses the full duration. DBLEX caps the peak at 99% to
    // retain a nonzero falling limb (Forest dblex.for:93).
    let reported = if ratio <= 1. { 1. } else { timep.min(0.99) };
    Ok((shape, reported))
}

/// IDAT, GRNA, REID and QINF for a single OFE. The hyetograph gives each
/// interval's ending second and its intensity in metres per second.
pub fn solve(
    surface: &Surface,
    shape: &[(f32, f32)],
    duration: f32,
    ks: f32,
    suction: f32,
    layers: &[[f32; 3]],
    min_perc: f32,
    interception_m: f32,
) -> Result<(Vec<Row>, f32, f32), Box<dyn Error>> {
    let average = |value: f32| value * surface.length_m / surface.length_m;
    let ks = average(ks);
    let suction = average(suction);
    let rough = surface.roughness_m;
    let depression = (0.112 * rough + 3.1 * rough * rough - 1.2 * rough * surface.slope).max(0.);
    let storage = average(
        layers
            .iter()
            .take(2)
            .map(|[limit, ice, water]| ((limit - ice).max(0.) - water).max(0.))
            .sum(),
    );
    solve_plane(
        shape,
        duration,
        ks,
        suction,
        storage,
        average(min_perc),
        interception_m,
        depression,
        surface.length_m,
        alpha(surface),
    )
}
pub fn solve_plane(
    shape: &[(f32, f32)],
    duration: f32,
    ks: f32,
    suction: f32,
    storage: f32,
    min_perc: f32,
    interception_m: f32,
    depression: f32,
    length: f32,
    alpha: f32,
) -> Result<(Vec<Row>, f32, f32), Box<dyn Error>> {
    solve_plane_with_runon(
        shape,
        duration,
        ks,
        suction,
        storage,
        min_perc,
        interception_m,
        depression,
        length,
        alpha,
        0.,
    )
}
pub(crate) fn solve_plane_with_runon(
    shape: &[(f32, f32)],
    duration: f32,
    ks: f32,
    suction: f32,
    mut storage: f32,
    min_perc: f32,
    interception_m: f32,
    depression: f32,
    length: f32,
    alpha: f32,
    runon: f32,
) -> Result<(Vec<Row>, f32, f32), Box<dyn Error>> {
    let mut times = vec![0.];
    let mut rates = Vec::new();

    let grid_step = if duration <= 1800. {
        60.
    } else if duration <= 3600. {
        120.
    } else if duration <= 7200. {
        180.
    } else if duration <= 21600. {
        300.
    } else {
        600.
    };
    let mut grid = grid_step;
    for &(boundary, rate) in shape {
        while grid < boundary - 54. {
            times.push(grid);
            rates.push(rate);
            grid += grid_step;
        }
        if (grid - boundary).abs() <= 54. {
            grid += grid_step;
        }
        times.push(boundary);
        rates.push(rate);
    }
    let mut rows = vec![Row::default()];
    let mut remaining = interception_m as f64;
    let mut pond = None;
    let mut ponding_periods = 0;
    for (index, interval) in times.windows(2).enumerate() {
        let start = interval[0];
        let end = interval[1];
        let dt = end - start;
        let mut rate = rates[index];
        if remaining > 0. {
            let input = (rate * dt) as f64;
            rate = ((input - remaining).max(0.) as f32) / dt;
            remaining = (remaining - input).max(0.);
        }
        rows.last_mut().unwrap().rainfall_rate = rate;
        let mut prev = *rows.last().unwrap();
        let liquid = prev.liquid + rate * dt;
        storage += min_perc * dt;
        let was_ponded = pond.is_some();
        if !was_ponded && rate > ks {
            let threshold = ks * suction / (rate - ks);
            if liquid - prev.excess - threshold > 0.0001 {
                ponding_periods += 1;
                let onset = ((threshold - prev.liquid + prev.excess) / rate + start).max(start);
                if onset > start {
                    let infiltration = (prev.infiltration + rate * (onset - start)).min(storage);
                    prev = Row {
                        ponding_periods,
                        time: onset,
                        // GRNA copies R(I), the next forcing rate, at the extra
                        // ponding endpoint even inside the current interval.
                        rainfall_rate: rates.get(index + 1).copied().unwrap_or(0.),
                        liquid: prev.liquid + infiltration - prev.infiltration,
                        infiltration,
                        excess: prev.excess,
                    };
                    rows.push(prev);
                }
                let shift = if suction > 0. {
                    let ratio = ((prev.liquid - prev.excess) / suction) as f64;
                    ((suction / ks) as f64 * (ratio - (1. + ratio).ln())) as f32
                } else {
                    0.
                };
                pond = Some((onset, shift));
            }
        }
        let mut infiltration = liquid - prev.excess;
        if let Some((onset, shift)) = pond {
            infiltration =
                cumulative_infiltration_m(end - onset + shift, prev.infiltration, ks, suction);
            if was_ponded && liquid - infiltration - prev.excess < 0. {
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
        rows.push(Row {
            ponding_periods,
            time: end,
            rainfall_rate: 0.,
            liquid,
            infiltration,
            excess,
        });
    }
    let (storm, wet_duration, terminal_rate) = surface_excess(&mut rows, depression, times.len());
    let runoff = if storm > 0. {
        if runon > 0. && std::env::var_os("WEPP_CHANNEL_RECESSION_TRACE").is_some() {
            eprintln!(
                "QINF {alpha} {length} {ks} {wet_duration} {terminal_rate} {}",
                storm + runon
            );
        }
        recession_runoff(storm + runon, wet_duration, terminal_rate, length, alpha)
    } else {
        runon
    };
    Ok((rows, storm, runoff))
}

fn recession_runoff(
    mut runoff: f32,
    wet_duration: f32,
    terminal_rate: f32,
    length: f32,
    alpha: f32,
) -> f32 {
    // Forest src/qinf.for and src/portable_math.c evaluate each power in
    // double precision, then round to REAL before the next operation.
    use crate::continuous::real_pow;
    if terminal_rate > 0. {
        let exponent = 1.5;
        let velocity = runoff / wet_duration;
        let te = real_pow(
            length / (alpha * real_pow(velocity, exponent - 1.)),
            1. / exponent,
        );
        let relative_time = te / wet_duration;
        let relative_rate = terminal_rate / velocity;
        let ratio = (relative_rate + 1.) / relative_rate;
        let factor = if relative_time >= real_pow(ratio, 1. / exponent) {
            1. / (exponent + 1.) * (relative_rate + 1.) / relative_rate
                * real_pow(relative_time, -exponent)
        } else {
            1. - exponent / (exponent + 1.)
                * real_pow(relative_rate / (relative_rate + 1.), 1. / exponent)
                * relative_time
        };
        runoff *= factor;
    }
    runoff
}

/// DEPSTO retains and infiltrates water in depressions between bursts of
/// excess. REID counts intervals with positive surface excess after storage.
fn surface_excess(rows: &mut [Row], depression: f32, forcing_points: usize) -> (f32, f32, f32) {
    // GRNA's gate is indexed by the original forcing grid even when ponding
    // inserted an extra endpoint.
    if rows[forcing_points - 1].excess <= 0. {
        return (0., 0., 0.);
    }
    let final_excess = rows.last().unwrap().excess;
    let mut depth = 0.;
    let mut filled = false;
    let mut first_dry = true;
    let mut capacity_count = 0.;
    let mut last_raw = 0.;
    let mut retained_rate = 0.;
    let mut previous_rate = 0.;
    let mut previous_raw = 0.;
    let mut wet_duration = 0.;
    let mut terminal_rate = 0.;
    let mut storm = 0.;
    for i in 1..rows.len() {
        let prev = rows[i - 1];
        let r = &mut rows[i];
        let dt = r.time - prev.time;
        let rate = ((r.infiltration - prev.infiltration) / dt).max(0.);
        let raw = r.excess;
        if depression > 0. && raw > 0. {
            if depression >= final_excess {
                r.excess = 0.;
            } else if !filled {
                let stored = raw - last_raw + depth;
                if stored <= depression {
                    r.excess = prev.excess;
                    if raw > previous_raw {
                        first_dry = true;
                    } else {
                        if first_dry {
                            capacity_count += (stored - depth) / depression;
                            depth = stored;
                            retained_rate = previous_rate;
                            first_dry = false;
                        }
                        depth = (depth - retained_rate * dt).max(0.);
                        last_raw = raw;
                    }
                } else {
                    capacity_count += (depression - depth) / depression;
                    r.excess = raw - depression * capacity_count;
                    filled = true;
                    first_dry = false;
                }
            } else if raw > previous_raw {
                r.excess = raw - depression * capacity_count;
            } else {
                retained_rate = previous_rate;
                depth = (depression - retained_rate * dt).max(0.);
                filled = false;
                r.excess = prev.excess;
                last_raw = raw;
            }
        }
        // GRNA updates NSTEMP for raw excess before DEPSTO. REID
        // counts only intervals with excess left after depression storage.
        if raw > previous_raw || r.excess > prev.excess {
            terminal_rate = rate;
        }
        if r.excess > prev.excess {
            wet_duration = wet_duration + r.time - prev.time;
            storm = r.excess;
        }
        previous_raw = raw;
        previous_rate = rate;
    }
    let last = rows.last_mut().unwrap();
    last.infiltration = last.liquid - storm;
    (
        if storm < 0.0001 { 0. } else { storm },
        wet_duration,
        terminal_rate,
    )
}

#[cfg(test)]
mod tests {
    use super::ponding::{Plane, Ponding};

    fn plane(suction: f64, depression: f64) -> Plane {
        Plane {
            ks: 1e-6,
            suction,
            depression,
            length: 1.,
            alpha: 1.,
        }
    }

    #[test]
    fn midnight_ponding_and_storage_match_uninterrupted_grna() {
        // The historical full solve is independent of the streaming kernel.
        // Compare excess before GRNA rewrites the terminal infiltration.
        let shape: Vec<_> = (1..=60).map(|i| (i as f32 * 60., 0.080 / 3600.)).collect();
        for (s, d) in [(0.01, 0.), (0., 0.), (0., 0.001)] {
            let p = plane(s, d);
            let (full, _, q) =
                super::solve_plane(&shape, 3600., 1e-6, s as f32, 2., 0., 0., d as f32, 1., 1.)
                    .unwrap();
            let mut state = Ponding::default();
            let (mut excess, mut runoff, mut recession) = (0., 0., 0.);
            let r = 0.080 / 3600.;
            let fp = p.ks * s / (r - p.ks);
            let mut max_loss = 0_f64;
            for i in 1..=60 {
                let t = f64::from(i) * 60.;
                let flux = state.step(p, 60., r * 60., false, 2.);
                excess += flux.excess;
                runoff += flux.runoff;
                recession += flux.excess - flux.runoff;
                let row = full.iter().find(|row| row.time == t as f32).unwrap();
                // REAL products and cumulative sums plus two subtractions.
                let tol = (2. * f64::from(i) + 2.) * f64::from(f32::EPSILON) * r * t;
                assert!((f64::from(row.excess) - excess).abs() <= tol);
                assert_eq!(state.ponded, row.ponding_periods > 0);
                // Independent implicit solution, or constant capacity at S=0.
                let f = state.front_m;
                let lhs = if s == 0. {
                    f
                } else {
                    f - fp - s * ((f + s) / (fp + s)).ln()
                };
                let rhs = p.ks * (t - fp / r);
                // One root bracket of relative width 1e-12 per step.
                assert!((lhs - rhs).abs() <= f64::from(i) * 1e-12 * f);
                assert!((r * t - f - d - runoff - recession).abs() <= tol);
                assert_eq!(state.retained_m, d);
                // Independent QINF reduction for unit length and alpha,
                // m=3/2. Loss cannot decrease after entering the soil.
                let wet = t - fp / r;
                let v = excess / wet;
                let terminal = if i == 1 {
                    (f - fp) / wet
                } else {
                    flux.entry / 60.
                };
                let ratio = (1. + v / terminal) * wet * excess.sqrt();
                let loss = if ratio <= 1. {
                    excess * (1. - 0.4 * ratio)
                } else {
                    0.6 * (v * terminal / (v + terminal)).powf(2. / 3.)
                };
                max_loss = max_loss.max(loss);
                // Two REAL powers and the products and divisions in QINF.
                assert!((recession - max_loss).abs() <= 16. * f64::from(f32::EPSILON) * excess);
                if i == 60 {
                    assert!((f64::from(q) - (excess - loss)).abs() < tol);
                }
                if [30, 31, 60].contains(&i) {
                    eprintln!(
                        "S={s} D={d} t={t} F={f} excess={excess} runoff={runoff} recession={recession} full_q={q}"
                    );
                }
            }
        }
    }

    #[test]
    fn onset_filling_and_conductivity_have_physical_limits() {
        // Exactly representable rates and times, onset at 32 s and filling
        // at 64 s with zero suction. A single ulp in time is too small to
        // resolve the quadratic excess at ponding, so bracket by one second.
        let k = 2f64.powi(-20);
        let p = Plane {
            ks: k,
            ..plane(64. * k, 0.)
        };
        for t in [31., 32., 33.] {
            let mut state = Ponding::default();
            let flow = state.step(p, t, 2. * k * t, false, 2.);
            assert_eq!(flow.excess > 0., t > 32.);
            assert_eq!(state.ponded, t > 32.);
        }
        let p = Plane {
            ks: k,
            ..plane(0., 64. * k)
        };
        for t in [64f64.next_down(), 64., 64f64.next_up()] {
            let mut state = Ponding::default();
            let flow = state.step(p, t, 2. * k * t, false, 2.);
            assert_eq!(flow.entry, k * t);
            assert_eq!(flow.excess, (k * t - p.depression).max(0.));
            assert_eq!(state.retained_m, (k * t).min(p.depression));
        }
        for rate in [k.next_down(), k, k.next_up()] {
            let mut state = Ponding::default();
            let flow = state.step(p, 1., rate, false, 2.);
            assert_eq!(flow.entry, rate.min(k));
            assert_eq!(state.ponded, rate > k);
        }
    }

    #[test]
    fn drainage_shares_capacity_with_light_rain_and_respects_soil_room() {
        let p = plane(0., 0.001);
        let mut state = Ponding::default();
        state.step(p, 60., 0.00056, false, 2.);
        let light = state.step(p, 60., 0.00003, false, 2.);
        assert!((light.entry - 0.00006).abs() < 4. * f64::EPSILON * 0.00056);
        assert!((state.retained_m - 0.00047).abs() < 4. * f64::EPSILON * 0.00056);
        let limited = state.step(p, 600., 0., true, 0.0001);
        assert_eq!(limited.entry, 0.0001);
        assert!((state.retained_m - 0.00037).abs() < 6. * f64::EPSILON * 0.00056);
        let empty = state.step(p, 600., 0., true, 2.);
        assert!((empty.entry - 0.00037).abs() < 6. * f64::EPSILON * 0.00056);
        assert_eq!(state, Ponding::default());
    }

    #[test]
    fn fallow_friction_uses_the_initialized_or_blended_surface() {
        // Same FRCFAC inputs as Forest's applied roughness probe.
        let mut surface = super::Surface {
            canopy_height_m: 0.,
            initial_roughness_m: 0.020,
            interrill_cover: 2.89505333e-5,
            max_height_m: 0.,
            max_live_friction: 0.,
            rill_cover: 2.89505333e-5,
            rill_spacing_m: 1.,
            rill_width_m: 0.15,
            roughness_m: 0.020,
            length_m: 135.9,
            slope: 0.09,
        };
        assert!((super::equivalent_friction(&surface) - 10.4256134).abs() < 2e-5);
        // A 10 mm implement disturbs half of the original 20 mm surface.
        surface.initial_roughness_m = 0.015;
        surface.roughness_m = 0.015;
        assert!((super::equivalent_friction(&surface) - 7.9122200).abs() < 2e-5);
    }

    #[test]
    fn reponding_uses_excess_at_the_latest_infiltration_endpoint() {
        // Two ponding insertions put the infiltration grid ahead of the
        // forcing grid before the final burst. Reference depths from GRNA.
        let shape = [
            (300., 8e-6),
            (600., 1e-6),
            (1500., 3.5e-6),
            (1800., 0.),
            (2100., 12e-6),
            (18000., 0.),
        ];
        let (rows, _, _) =
            super::solve_plane(&shape, 18000., 1e-6, 0.01, 2., 0., 0., 0., 1., 1.).unwrap();
        for (time, infiltration, excess) in [
            (1800., 0.00548392255, 0.000366077293),
            (2100., 0.00629366282, 0.00315633696),
        ] {
            let row = rows.iter().find(|r| r.time == time).unwrap();
            assert!((row.infiltration - infiltration).abs() < 5e-9, "at {time}");
            assert!((row.excess - excess).abs() < 5e-9, "at {time}");
        }
    }

    #[test]
    fn reporting_peak_uses_active_melt_hours() {
        let mut hourly = [0.; 24];
        hourly[6] = 0.001;
        hourly[10] = 0.001;
        assert_eq!(super::melt_event(&hourly).unwrap().1, 1.);
        hourly[10] = 0.002;
        assert_eq!(super::melt_event(&hourly).unwrap().1, 0.99);
        hourly[14] = 0.002;
        assert_eq!(super::melt_event(&hourly).unwrap().1, 2. / 3.);
    }

    #[test]
    fn equal_wet_hours_retain_uniform_melt() {
        // Barred Pro P22 (1986/118, 1993/073), Arcane P1 (1980/288).
        for (start, count, rate) in [
            (10, 11, 2.69230775e-4),
            (11, 9, 8.14285711e-4),
            (0, 8, 3.17500019e-3),
            (3, 1, 0.001),
        ] {
            let mut hourly = [0.; 24];
            hourly[start..start + count].fill(rate);
            let shape = super::melt_shape(&hourly).unwrap();
            let depth: f32 = hourly.iter().sum();
            let duration = count as f32 * 3600.;
            assert!(shape.iter().all(|&(_, r)| r == depth / duration));
            check_melt(&hourly, &shape);
        }
    }

    fn check_melt(hourly: &[f32; 24], shape: &[(f32, f32)]) {
        let depth: f64 = hourly.iter().copied().map(f64::from).sum();
        let peak = hourly.iter().copied().fold(0., f32::max) as f64 / 3600.;
        let wet = hourly.iter().filter(|&&x| x > 0.).count();
        // One REAL rounding per input addition, interval and terminal point.
        let relative = (wet + shape.len() + 1) as f64 * f64::from(f32::EPSILON);
        let mut start = 0.;
        let mut total = 0.;
        for &(end, rate) in shape {
            assert!(end > start && rate > 0.);
            assert!(f64::from(rate) <= peak * (1. + relative));
            total += (f64::from(end) - f64::from(start)) * f64::from(rate);
            start = end;
        }
        assert!((total - depth).abs() <= depth * relative);
    }

    #[test]
    fn neighboring_and_sharply_peaked_melt_hours_respect_input_peak() {
        let base = 0.001_f32;
        let mut hourly = [0.; 24];
        hourly[1] = base;
        for second in [base.next_down(), base, base.next_up()] {
            hourly[3] = second;
            check_melt(&hourly, &super::melt_shape(&hourly).unwrap());
        }
        hourly[..4].copy_from_slice(&[0.001, 0.004, 0.002, 0.001]);
        let shape = super::melt_shape(&hourly).unwrap();
        assert!(shape.iter().any(|&(_, r)| r > 0.002 / 3600.));
        check_melt(&hourly, &shape);
    }

    #[test]
    fn grand_lake_ponded_melt_retains_small_positive_excess() {
        // Forest GRNA on January 17, 2020. End the melt at 4200 s to
        // check that a genuinely supply-limited interval can still dry out.
        let rate = 6.48148202e-8;
        let (rows, _, _) = super::solve_plane(
            &[(4200., rate), (18000., 0.)],
            18000.,
            4.43301090e-10,
            2.12892909e-2,
            6.37010261e-2,
            3.02052938e-10,
            0.,
            0.,
            1.,
            1.,
        )
        .unwrap();
        for (time, infiltration, excess) in [
            (3900., 2.45297066e-4, 7.48073217e-6),
            (4200., 2.56709871e-4, 1.55123707e-5),
            (4500., 2.56709871e-4, 1.55123707e-5),
        ] {
            let row = rows.iter().find(|row| row.time == time).unwrap();
            assert!(
                (row.infiltration - infiltration).abs() < 1e-10,
                "time {time}"
            );
            assert!((row.excess - excess).abs() < 1e-10, "time {time}");
        }
    }

    #[test]
    fn irs_peak_replaces_only_rates_strictly_below_the_legacy_cutoff() {
        let cutoff = 3.6e-8_f32;
        let below = f32::from_bits(cutoff.to_bits() - 1);
        let above = f32::from_bits(cutoff.to_bits() + 1);
        assert_eq!(super::irs_peak(below), 3.63e-8);
        assert_eq!(super::irs_peak(cutoff), cutoff);
        assert_eq!(super::irs_peak(above), above);
    }

    #[test]
    fn roads_connected_peak_preserves_rates_above_the_irs_threshold() {
        // Forest roads-daily-erosion_road_cap, 1/256. The peak on OFE 3
        // sets the duration for the two upstream planes as well.
        let forcing = super::PeakForcing {
            alpha: 0.96060133,
            length: 105.149994,
            local_length: 39.62,
            storm: 6.746612e-6,
            surplus: 0.,
            rain_duration: 8352.,
        };
        let mut rows: Vec<_> = [
            0., 300., 600., 900., 1132.0228, 1200., 1412.0001, 1445.5503, 1500., 1535.8041,
            1811.4054, 2100., 2255.1567,
        ]
        .into_iter()
        .map(|time| super::Row {
            time,
            ..Default::default()
        })
        .collect();
        rows[11].excess = (rows[11].time - rows[10].time) * 3.0722117e-7;
        rows[12].excess = rows[11].excess + (rows[12].time - rows[11].time) * 1.0422376e-6;
        assert_eq!(forcing.solve_irs(&[], false, &mut 0.).0, 0.);
        let mut origin = 1436.329815154412;
        let (peak, _) = forcing.solve_irs(&rows, true, &mut origin);
        let duration = forcing.storm / peak;
        assert!((peak - 3.62314054e-8).abs() < 1e-13, "{peak}");
        assert!((duration - 186.208954).abs() < 0.0005, "{duration}");
        assert!((18.096792 * 3600. / duration - 349.867).abs() < 0.001);
    }

    #[test]
    fn roads_return_flow_updates_the_maximum_used_for_the_approximate_peak() {
        // Match native IRS runoff, active duration, maximum, and return
        // depth on OFE 3. APPMTH only needs these profile statistics.
        for (q, surplus, duration, maximum, alpha, expected) in [
            (
                0.0411759093,
                0.0381002016,
                2509.96777,
                1.6470608e-6,
                1.00535583,
                60.383237,
            ),
            (
                0.0671076626,
                0.0340547711,
                8665.39453,
                8.94400273e-6,
                1.44663787,
                45.6624870,
            ),
        ] {
            let storm = q - surplus;
            let rows = [
                super::Row::default(),
                super::Row {
                    time: duration * 0.25,
                    excess: maximum * duration * 0.25,
                    ..Default::default()
                },
                super::Row {
                    time: duration,
                    excess: storm,
                    ..Default::default()
                },
            ];
            let forcing = super::PeakForcing {
                alpha,
                length: 49.7900009,
                local_length: 39.62,
                storm,
                surplus,
                rain_duration: duration,
            };
            let (peak, profile) = forcing.solve_irs(&rows, false, &mut 0.);
            assert!((peak * 3.6e6 - expected).abs() < 2e-5, "{peak}");
            assert!((profile.maximum - (maximum + surplus / duration)).abs() < 1e-11);
        }
    }

    #[test]
    fn charleston_dry_receiver_inherits_upstream_excess_shape() {
        // Native ROCHEK/IRS, year 2/day 351, OFE2. A single upstream
        // return event lasts two hours. The dry receiver passes part of it.
        let incoming = super::ExcessProfile {
            duration: 7200.00098,
            end: 7200.00098,
            maximum: 3.05074337e-7,
        };
        let (peak, outgoing) =
            incoming.runon(0.00219653547, 0.000461218704, 65.5299988, 1.46573007);
        assert!((outgoing.maximum - 6.4058149e-8).abs() < 1e-14);
        assert!((peak * 3.6e6 - 0.23060936).abs() < 1e-6);
        assert_eq!(outgoing.duration, 0.);
        assert_eq!(outgoing.end, incoming.end);
    }

    #[test]
    fn p326_daily_return_flow_hdrive_peak() {
        // TF and RE at IRS on 2025/352 before adding WATBAL return flow.
        let ends = [
            600., 1200., 1800., 2400., 2463.9541, 3000., 3600., 4200., 4466.01904, 4800., 5400.,
            6000., 6600.,
        ];
        let rain_rates = [
            0.,
            0.,
            0.,
            0.,
            0.,
            3.13380582e-7,
            6.37524465e-7,
            8.53963797e-7,
            9.67490905e-7,
            0.,
            2.43783006e-7,
            3.27328848e-7,
            3.93763173e-7,
        ];
        let mut rows = vec![super::Row::default()];
        for (time, rate) in ends.into_iter().zip(rain_rates) {
            let previous = rows.last().unwrap();
            rows.push(super::Row {
                time,
                excess: previous.excess + (time - previous.time) * rate,
                ..Default::default()
            });
        }
        let peak = super::characteristic_peak(
            &rows,
            1.26862359,
            25.8999996,
            25.8999996,
            0.0171146989,
            0.0154834203 / 3802.06445,
            &mut 0.,
        );
        assert!((peak - 5.01891964e-6).abs() < 3e-10, "{peak}");
    }

    #[test]
    fn recession_uses_final_wet_interval_and_combined_depth() {
        // Four endpoints including a dry tail. A different infiltration
        // increment on each interval exposes endpoint/interval confusion.
        let mut rows: Vec<_> = [
            (0., 0., 0.),
            (10., 0.002, 0.),
            (20., 0.003, 0.004),
            (30., 0.0035, 0.004),
        ]
        .into_iter()
        .map(|(time, infiltration, excess)| super::Row {
            time,
            infiltration,
            excess,
            liquid: infiltration + excess,
            ..Default::default()
        })
        .collect();
        let (storm, wet, rate) = super::surface_excess(&mut rows, 0., 4);
        assert_eq!((storm, wet), (0.004, 10.));
        assert!((rate - 0.0001).abs() < 1e-10);
        // At unit velocity and terminal rate the dimensionless QINF
        // solutions for relative times 1 and 4 are 0.62202 and 0.1.
        assert!((super::recession_runoff(1., 1., 1., 1., 1.) - 0.6220237).abs() < 1e-6);
        assert!((super::recession_runoff(1., 1., 1., 8., 1.) - 0.1).abs() < 1e-7);
        assert_eq!(super::recession_runoff(1., 1., 0., 8., 1.), 1.);
    }

    #[test]
    fn grand_lake_channel_recession() {
        // Grand Lake, element 2, year 1 day 251. Forest QINF at identical
        // inputs returns 0.276048869 m³ over the 625.8 m² channel.
        let runoff =
            super::recession_runoff(0.0030864845, 1896.6934, 3.0247875e-7, 894., 0.4751413);
        assert_eq!(runoff, 0.00044111357);
        assert_eq!(runoff * 625.8, 0.27604887);
    }

    #[test]
    fn p23_recession() {
        let (rows, storm, q) = super::replay().unwrap();
        assert_eq!(rows.len(), 61);
        assert!((storm * 1000. - 0.438419163).abs() < 0.00005);
        assert!((q * 1000. - 0.200532362).abs() < 0.00005);
    }
}

//! Daily air reconstruction shared by hillslope OFEs and channel planes.
//! Fit, held-out evaluation and boundary rules: 20261225_climate_v2/daily.
mod coefficients;

use crate::runfile::HourlyTemperature;
use openwepp_climate_runtime_adapter::SharedClimateDailyForcing as Forcing;
use std::f64::consts::{PI, TAU};

struct Day {
    low: f64,
    high: f64,
    wet: bool,
    daylight: f64,
}

impl Day {
    fn midpoint(&self) -> f64 {
        (self.high + self.low) / 2.
    }
}

// FAO-56 equations 23, 25 and 34, matching the training predictors.
// The day angle uses 365 even in leap years. Clamp for polar day/night.
fn daylight_hours(latitude: f64, ordinal: usize) -> f64 {
    let declination = 0.409 * (TAU * ordinal as f64 / 365. - 1.39).sin();
    let cosine = -latitude.to_radians().tan() * declination.tan();
    24. * cosine.clamp(-1., 1.).acos() / PI
}

/// Build once for the requested calendar. Timed rain is classified by
/// receiving date. CLIGEN daily amounts retain their source date.
pub fn resolve(
    method: Option<HourlyTemperature>,
    embedded: Option<Vec<[f32; 24]>>,
    latitude: f64,
    records: &[Forcing],
    timed_wet: &[bool],
) -> Result<Option<Vec<[f32; 24]>>, String> {
    // V3 was solved over its entire artifact. Even a shorter simulation
    // must take its prefix unchanged, including the final midnight join.
    if let Some(mut air) = embedded {
        if method.is_some() {
            return Err(
                "climate Parquet v3 supplies hourly air. Remove inputs.hourly_temperature".into(),
            );
        }
        air.truncate(records.len());
        return Ok(Some(air));
    }
    if method.unwrap_or_default() == HourlyTemperature::LegacyHrtmp {
        return Ok(None);
    }
    let mut days = Vec::with_capacity(records.len());
    let mut ordinal = 0;
    for (i, record) in records.iter().enumerate() {
        let (year, mon, day, low, high, rain) = match record {
            Forcing::NoBreakpoint(d) => (d.year, d.mon, d.day, d.tmin, d.tmax, d.prcp),
            Forcing::Breakpoint(d) => (d.year, d.mon, d.day, d.tmin, d.tmax, 0.),
        };
        ordinal = if (mon, day) == (1, 1) { 1 } else { ordinal + 1 };
        if low > high {
            return Err(format!(
                "smoothed air on {year}-{mon:02}-{day:02}: Tmin {low} C exceeds Tmax {high} C. Check the climate file or choose inputs.hourly_temperature = 'legacy_hrtmp' for historical replay"
            ));
        }
        days.push(Day {
            low,
            high,
            wet: rain > 0. || timed_wet.get(i).copied().unwrap_or(false),
            daylight: daylight_hours(latitude, ordinal),
        });
    }
    Ok(Some(smooth(&days)))
}

struct Profile {
    base: [f64; 24],
    cold: usize,
    warm: usize,
}

fn profile(days: &[Day], i: usize) -> Profile {
    let d = &days[i];
    let mid = d.midpoint();
    let range = d.high - d.low;
    // Use zero change at the two open boundaries. Never wrap years.
    let previous = days[i.saturating_sub(1)].midpoint() - mid;
    let next = days.get(i + 1).unwrap_or(d).midpoint() - mid;
    let season = range * (d.daylight - 12.);
    let coefficients = if d.wet {
        coefficients::WET
    } else {
        coefficients::DRY
    };
    let raw =
        coefficients.map(|[r, p, n, s]| mid + (r * range + p * previous + n * next + s * season));
    let base = raw.map(|t| t.clamp(d.low, d.high));
    // First interior extrema, leaving midnight joins free. If clipping
    // flattens the whole interior, retain the ordering before clipping.
    let extrema = |x: &[f64; 24]| {
        let (mut cold, mut warm) = (1, 1);
        for h in 2..23 {
            if x[h] < x[cold] {
                cold = h;
            }
            if x[h] > x[warm] {
                warm = h;
            }
        }
        (cold, warm)
    };
    let (mut cold, mut warm) = extrema(&base);
    if cold == warm {
        (cold, warm) = extrema(&raw);
        if cold == warm {
            warm = 22;
        }
    }
    Profile { base, cold, warm }
}

// Minimize sum((air - base)^2) + sum((air[h] - air[h-1])^2) over
// the continuous record, fixing both extrema. Each coordinate minimizer
// is the mean of its reference and available neighbors, projected onto
// the daily bounds. A forward Gauss-Seidel sweep contracts max error by
// at least a factor of 2/3. Stop well below the precision of winter air.
fn smooth(days: &[Day]) -> Vec<[f32; 24]> {
    let curves: Vec<_> = (0..days.len()).map(|i| profile(days, i)).collect();
    let mut values: Vec<_> = curves.iter().map(|p| p.base).collect();
    let air = values.as_flattened_mut();
    for (i, (d, p)) in days.iter().zip(&curves).enumerate() {
        air[24 * i + p.cold] = d.low;
        air[24 * i + p.warm] = d.high;
    }
    // Two sweeps reduce the error by more than one bit. Cap the solve
    // even for extreme input magnitudes where absolute tolerance is tiny.
    const UPDATE_TOLERANCE_C: f64 = 1e-12;
    for _ in 0..2 * f64::MANTISSA_DIGITS {
        let mut change = 0_f64;
        for (i, (d, p)) in days.iter().zip(&curves).enumerate() {
            for h in 0..24 {
                if h == p.cold || h == p.warm {
                    continue;
                }
                let k = 24 * i + h;
                let value = if k == 0 {
                    (p.base[h] + air[1]) / 2.
                } else if k + 1 == air.len() {
                    (p.base[h] + air[k - 1]) / 2.
                } else {
                    (p.base[h] + air[k - 1] + air[k + 1]) / 3.
                }
                .clamp(d.low, d.high);
                change = change.max((value - air[k]).abs());
                air[k] = value;
            }
        }
        if change <= UPDATE_TOLERANCE_C {
            break;
        }
    }
    values.into_iter().map(|x| x.map(|v| v as f32)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn daily_bounds_and_independent_continuous_solution() {
        // daily/verify.py solves the same constrained problem with
        // simultaneous projected gradients instead of coordinate updates.
        let days = [(-5., 2., false), (-1., 0., true), (-7., 5., true)]
            .into_iter()
            .enumerate()
            .map(|(i, (low, high, wet))| Day {
                low,
                high,
                wet,
                daylight: daylight_hours(39., i + 1),
            })
            .collect::<Vec<_>>();
        let x = smooth(&days);
        for (day, values) in days.iter().zip(&x) {
            assert_eq!(
                values.iter().copied().reduce(f32::min),
                Some(day.low as f32)
            );
            assert_eq!(
                values.iter().copied().reduce(f32::max),
                Some(day.high as f32)
            );
        }
        for (i, h, expected) in [
            (0, 0, -3.615665),
            (0, 6, -5.),
            (0, 14, 2.),
            (0, 23, -1.7951839),
            (1, 0, -1.),
            (1, 6, -0.67233396),
            (1, 13, 0.),
            (1, 22, -0.74568653),
            (1, 23, -1.),
            (2, 0, -1.619375),
            (2, 13, 5.),
            (2, 23, -2.3321598),
        ] {
            assert!((x[i][h] - expected).abs() <= 2. * f32::EPSILON * expected.abs().max(1.));
        }
    }

    #[test]
    fn flat_and_clipped_days_and_polar_daylight() {
        assert_eq!(daylight_hours(89., 172), 24.);
        assert_eq!(daylight_hours(89., 355), 0.);
        let flat = |v| Day {
            low: v,
            high: v,
            wet: false,
            daylight: 12.,
        };
        assert_eq!(smooth(&[flat(-3.)]), [[-3.; 24]]);
        let days = [
            flat(-15.),
            Day {
                low: 0.,
                high: 0.01,
                wet: true,
                daylight: 12.,
            },
            flat(-15.),
        ];
        let x = smooth(&days);
        assert!(x[1].contains(&0.) && x[1].contains(&0.01));
        assert!(x[1].iter().all(|v| (0.0..=0.01).contains(v)));
    }
}

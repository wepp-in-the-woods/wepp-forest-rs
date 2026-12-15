//! Single-plane research implementation. WB16 from openWEPP ce22bcd,
//! crates/openwepp-hillslope-orchestrator/src/direct_runtime/runoff.rs.
//! Forest GRNA/DEPSTO/QINF own the daily partition. All depths are metres.
use crate::event::Row;

const HOUR: f64 = 3600.;
const N: usize = 24;
type Bins = [f64; N];

#[derive(Clone, Copy, PartialEq)]
pub(super) enum Trial {
    Control,
    Aggregate,
    Timing,
    Hourly,
    Late,
    Direct,
}

impl Trial {
    pub fn read() -> Result<Self, &'static str> {
        Ok(match std::env::var("PEAK_TRIAL").as_deref() {
            Ok("control") => Self::Control,
            Ok("aggregate") => Self::Aggregate,
            Ok("timing") => Self::Timing,
            Ok("hourly") => Self::Hourly,
            Ok("late") => Self::Late,
            Ok("direct") => Self::Direct,
            _ => {
                return Err("set PEAK_TRIAL to control, aggregate, timing, hourly, late or direct");
            }
        })
    }
    pub fn timed(self) -> bool {
        !matches!(self, Self::Control | Self::Aggregate)
    }
    pub fn concurrent(self) -> bool {
        !matches!(self, Self::Control | Self::Timing)
    }
}

pub(super) struct Partition {
    pub soil: [f32; N],
    pub direct: Bins,
}

fn deposit(bins: &mut Bins, start: f32, end: f32, depth: f64) {
    let (a, b) = (f64::from(start), f64::from(end));
    if depth <= 0. || b <= a {
        return;
    }
    for (i, x) in bins.iter_mut().enumerate().skip((a / HOUR) as usize) {
        let left = i as f64 * HOUR;
        if left >= b {
            break;
        }
        *x += depth * ((left + HOUR).min(b) - a.max(left)) / (b - a);
    }
}

fn rescale(weights: Bins, depth: f64) -> Result<Bins, &'static str> {
    if !depth.is_finite() || depth < 0. {
        return Err("invalid daily source");
    }
    if depth == 0. {
        return Ok([0.; N]);
    }
    let sum: f64 = weights.iter().sum();
    if sum <= 0. || !sum.is_finite() {
        return Err("positive depth lacks interval support");
    }
    Ok(weights.map(|x| x * depth / sum))
}

impl Partition {
    pub fn new(
        rows: &[Row],
        shape: &[(f32, f32)],
        duration: f32,
        interception: f32,
        fin: f32,
        runoff: f32,
        melt: Option<&[f32; N]>,
        late: bool,
    ) -> Result<Self, &'static str> {
        let mut liquid = [0.; N];
        let mut excess = [0.; N];
        let end = duration;
        if end as f64 > N as f64 * HOUR {
            return Err("storm extends beyond day");
        }
        // A dry-day release of canopy carry has no storm clock.
        // Retain WATBAL's uniform schedule for just that water.
        if end == 0. && interception < 0. && fin > 0. && runoff == 0. {
            let soil = [fin / N as f32; N];
            check_total(soil.map(f64::from), fin)?;
            return Ok(Self {
                soil,
                direct: [0.; N],
            });
        }
        if rows.len() > 1 {
            // GRNA cumulative liquid already excludes IDAT. The excess
            // column is cumulative after depression storage.
            for pair in rows.windows(2) {
                let (a, b) = (pair[0], pair[1]);
                deposit(
                    &mut liquid,
                    a.time,
                    b.time.min(end),
                    f64::from(b.liquid - a.liquid),
                );
                deposit(
                    &mut excess,
                    a.time,
                    b.time.min(end),
                    f64::from(b.excess - a.excess),
                );
            }
        } else {
            // Below the conductivity gate GRNA did not run. Remove
            // interception from the leading rain before allocating FIN.
            let mut loss = f64::from(interception.max(0.));
            let mut t = 0.;
            for &(stop, rate) in shape {
                let rain = f64::from(rate) * f64::from(stop - t);
                let take = loss.min(rain);
                loss -= take;
                if rain > take {
                    deposit(
                        &mut liquid,
                        t + (take / f64::from(rate)) as f32,
                        stop.min(end),
                        rain - take,
                    );
                }
                t = stop;
            }
        }
        // IDAT's rounded interception can equal the supply even when
        // the compensated throughfall is positive. Interception takes
        // the first water, so this remainder belongs to the last wet
        // interval. Bound it by REAL accumulation error in the input.
        if fin > 0. && runoff == 0. && liquid.iter().all(|&x| x == 0.) {
            let steps = (shape.len() + rows.len()) as f32;
            if fin <= steps * f32::EPSILON * interception && end > 0. {
                liquid[(f64::from(end) / HOUR).ceil() as usize - 1] = f64::from(fin);
            }
        }
        // The daily QINF solution lacks a recession clock. Allocate its
        // reduction in proportion to post-DEPSTO excess. Credit the
        // retained water to the soil within those same hours.
        let direct = rescale(excess, runoff.into()).map_err(|_| "missing direct excess")?;
        let net = rescale(liquid, f64::from(fin) + f64::from(runoff))
            .map_err(|_| "missing liquid timing")?;
        let residual = std::array::from_fn(|i| (net[i] - direct[i]).max(0.));
        let soil = rescale(residual, fin.into()).map_err(|_| "missing soil timing")?;
        // Compare each bin independently to the local net supply.
        for h in 0..N {
            let difference = (net[h] - soil[h] - direct[h]).abs();
            let ops = rows.len() + shape.len() + N;
            if difference > ops as f64 * f64::from(f32::EPSILON) * f64::from(fin + runoff) {
                return Err("hourly sources incompatible with supply");
            }
        }
        let mut result = Self {
            soil: [0.; N],
            direct: [0.; N],
        };
        // DISAG fits only wet hours. Restore their actual slots, retaining
        // the fitted amounts. Rain lacks clock times; bracket its start.
        let offset = if late {
            N - (f64::from(end) / HOUR).ceil() as usize
        } else {
            0
        };
        let mut wet = (0..N).filter(|&h| melt.is_some_and(|m| m[h] > 0.));
        for i in 0..N {
            let h = if melt.is_some() {
                wet.next()
            } else {
                (i + offset < N).then_some(i + offset)
            };
            if let Some(h) = h {
                result.soil[h] = soil[i] as f32;
                result.direct[h] = direct[i];
            } else if soil[i] + direct[i] > 0. {
                return Err("water outside event support");
            }
        }
        check_total(result.soil.map(f64::from), fin)?;
        check_total(result.direct, runoff)?;
        Ok(result)
    }
}

// Daily totals include up to 24 REAL additions, length conversion
// and the final division. Bound roundoff by their operation count.
fn check_total(depths: Bins, total: f32) -> Result<(), &'static str> {
    let sum: f64 = depths.iter().sum();
    let tolerance = (N + 3) as f64 * f64::from(f32::EPSILON) * sum;
    if !total.is_finite()
        || depths.iter().any(|x| !x.is_finite() || *x < 0.)
        || (sum - f64::from(total)).abs() > tolerance
    {
        return Err("hourly depths fail closure");
    }
    Ok(())
}

pub(super) fn peak(direct: Bins, returns: [f32; N], q: f32) -> Result<(usize, f32), &'static str> {
    let net = std::array::from_fn(|i| direct[i] + f64::from(returns[i]));
    check_total(net, q)?;
    let mut first = 0;
    for i in 1..N {
        if net[i] > net[first] {
            first = i;
        }
    }
    Ok((first, (net[first] / HOUR) as f32))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn concurrent_sources_and_first_tie() {
        let mut a = [0.; N];
        let mut b = [0.; N];
        a[4] = 0.015625;
        b[6] = 0.015625;
        let (i, rate) = peak(a, b, 0.03125).unwrap();
        assert_eq!(i, 4);
        assert_eq!(rate, 0.015625 / 3600.);
        b.swap(4, 6);
        assert_eq!(peak(a, b, 0.03125).unwrap(), (4, 0.03125 / 3600.));
        assert!(peak(a, b, 0.015625).is_err());
        assert_eq!(peak([0.; N], [0.; N], 0.).unwrap(), (0, 0.));
    }

    #[test]
    fn uniform_return_preserves_a_day() {
        let returns = [0.001; N];
        let (_, rate) = peak([0.; N], returns, 0.024).unwrap();
        assert!((0.024 / rate - 86400.).abs() <= 86400. * f32::EPSILON);
    }

    #[test]
    fn support_around_hour_boundary() {
        let h = 3600_f32;
        for t in [h.next_down(), h, h.next_up()] {
            let mut bins = [0.; N];
            deposit(&mut bins, 0., t, t.into());
            assert_eq!(bins[0], f64::from(t.min(h)));
            assert_eq!(bins[1], f64::from((t - h).max(0.)));
        }
    }
    #[test]
    fn grna_recession_credits_soil_and_shifts_both_sources() {
        let rows = [
            Row::default(),
            Row {
                time: 3600.,
                liquid: 0.01,
                excess: 0.,
                ..Row::default()
            },
            Row {
                time: 5400.,
                liquid: 0.03,
                excess: 0.02,
                ..Row::default()
            },
        ];
        let p = Partition::new(&rows, &[], 5400., 0., 0.02, 0.01, None, true).unwrap();
        assert_eq!(p.direct[23], 0.01_f32 as f64);
        assert_eq!(p.direct[22], 0.);
        for i in 22..24 {
            assert!((p.soil[i] - 0.01).abs() <= 0.01 * f32::EPSILON);
        }
        assert_eq!(p.soil[..22].iter().sum::<f32>(), 0.);
    }

    #[test]
    fn melt_clock_preserves_gaps_and_const_endpoint_roundoff() {
        let mut melt = [0.; N];
        melt[17] = 0.006;
        melt[19] = 0.006;
        let shape = [(7200_f32.next_up(), 0.012 / 7200.)];
        let p = Partition::new(&[], &shape, 7200., 0.002, 0.01, 0., Some(&melt), true).unwrap();
        assert_eq!(p.soil[18], 0.);
        assert!((p.soil[17] - 0.004).abs() < 0.01 * f32::EPSILON);
        assert!((p.soil[19] - 0.006).abs() < 0.01 * f32::EPSILON);
    }

    #[test]
    fn carry_without_a_storm_keeps_its_existing_schedule() {
        let depth = 8.731149e-10;
        let p = Partition::new(&[], &[], 0., -depth, depth, 0., None, true).unwrap();
        assert_eq!(p.soil, [depth / 24.; N]);
        assert!(Partition::new(&[], &[], 0., 0., depth, 0., None, true).is_err());
    }
}

//! Forest CONTIN, IRS and DISAG. Only current melt contributes to the
//! length-weighted melt hydrograph. Climate rain keeps its own timing.
use super::{Transfer, event};
use openwepp_climate_runtime_adapter::{forest_event_shape, forest_sprinkler_shape};
use std::error::Error;

#[derive(Clone, Copy)]
pub(super) struct Rain {
    pub depth: f32,
    pub duration: f32,
    pub timep: f32,
    pub ip: f32,
}

#[derive(Clone, Copy)]
pub(super) struct Weather {
    pub overhead: f32,
    pub melt: bool,
}

impl Weather {
    // CONTIN sets NOMELT for the hillslope. Inside IRS, IDAT receives
    // every positive local melt, including amounts below that trigger.
    pub fn starts_irs(self) -> bool {
        if self.melt {
            self.overhead > super::winter::TRACE_LIMIT
        } else {
            self.overhead > 0.
        }
    }

    pub fn intercept(
        self,
        irs_active: bool,
        carry: f32,
        capacities: impl FnOnce() -> (f32, f32),
    ) -> (f32, f32, f32) {
        if irs_active && self.overhead > 0. {
            let (plant, residue) = capacities();
            super::interception::allocate(self.overhead, carry, plant, residue)
        } else {
            // No IDAT stores. ROCHEK still sees local water and carry.
            (0., 0., self.overhead + carry)
        }
    }
}

pub(super) struct Storm {
    pub shape: Vec<(f32, f32)>,
    pub depth: f32,
    pub duration: f32,
}

// Forest IRS builds a return profile on every connected OFE, including
// dry receivers. CONTIN's hillslope weather check gates peak publication
// after all OFEs have run. Only the daily path uses this IRS threshold.
pub(super) fn peak_surplus(depth: f32) -> f32 {
    if depth > 1e-6 { depth } else { 0. }
}

// IRS calls FRCFAC and RDAT again after WATBAL adds surface return.
// Growth has updated height, while cover and rill geometry still belong
// to the entering surface used for GRNA and QINF.
pub(super) fn return_flow_alpha(surface: &event::Surface, canopy_height_m: f32) -> f32 {
    event::alpha(&event::Surface {
        canopy_height_m,
        ..*surface
    })
}

impl Transfer {
    pub(super) fn disaggregate(
        &mut self,
        length: f32,
        melt: Option<&[f32; 24]>,
        rain: Rain,
        sprinkler: Option<(f32, f32)>,
        timed: Option<&super::precipitation::TimedRain>,
    ) -> Result<Storm, Box<dyn Error>> {
        if self.surface_volume == 0. {
            self.melt_length = 0.;
            self.melt_volume = [0.; 24];
        }
        // A rain plane counts towards the connected length even though
        // CONTIN cleared WMELT after WINTER returned warm rain.
        self.melt_length += length;
        if let Some(hourly) = melt {
            for (volume, depth) in self.melt_volume.iter_mut().zip(hourly) {
                *volume += depth * length;
            }
            let profile = if self.melt_length > length && hourly.iter().any(|&v| v > 0.) {
                self.melt_volume.map(|v| v / self.melt_length)
            } else {
                *hourly
            };
            return Ok(Storm {
                shape: event::melt_shape(&profile)?,
                depth: profile.iter().sum(),
                duration: profile.iter().filter(|&&v| v > 0.).count() as f32 * 3600.,
            });
        }
        let Rain {
            depth,
            duration,
            timep,
            ip,
        } = rain;
        if let Some(timed) = timed {
            return Ok(Storm {
                shape: timed.shape.clone(),
                depth,
                duration: timed.shape.last().unwrap().0,
            });
        }
        if let Some((applied, rate)) = sprinkler {
            let mut shape = forest_sprinkler_shape(depth, duration, timep, ip, applied, rate)?;
            // A scheduled full day ends at midnight. Dividing the rounded
            // REAL capacity back by the rate can gain or lose one time ULP.
            let seconds = if applied == 86400. * rate {
                86400.
            } else {
                applied / rate
            };
            let duration = seconds.max(if depth > 0. { duration } else { 0. });
            // DISAG sums relative endpoints in REAL. Preserve its
            // within-day arithmetic unless either clock reaches midnight.
            if let Some(last) = shape.last_mut()
                && (duration == 86400. || last.0 >= 86400.)
            {
                last.0 = duration;
            }
            return Ok(Storm {
                shape,
                depth: depth + applied,
                duration,
            });
        }
        Ok(Storm {
            shape: forest_event_shape(depth, duration, timep, ip)?,
            depth,
            duration,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn irrigation_round_trip_does_not_extend_the_day() {
        let rate = 1.26e-8_f32;
        let capacity = 86400. * rate;
        assert_eq!(capacity / rate, 86400_f32.next_up());
        for depth in [0., 0.003] {
            let rain = Rain {
                depth,
                duration: 3600.,
                timep: 0.5,
                ip: 1.,
            };
            for amount in [capacity.next_down(), capacity] {
                let s = Transfer::default()
                    .disaggregate(1., None, rain, Some((amount, rate)), None)
                    .unwrap();
                assert_eq!(s.shape.last().unwrap().0, s.duration);
                assert!(s.duration <= 86400.);
                let mut start = 0.;
                let mut total = 0.;
                for &(end, rate) in &s.shape {
                    total += (end - start) * rate;
                    start = end;
                }
                assert!(
                    (total - s.depth).abs() <= (s.shape.len() + 4) as f32 * f32::EPSILON * s.depth
                );
            }
        }
    }

    #[test]
    fn p43_downstream_melt_activates_upstream_interception() {
        // Forest IDAT, year 38 day 329, OFEs 1 and 3. All depths in m.
        let upstream = Weather {
            overhead: 9.45173379e-5,
            melt: true,
        };
        let downstream = Weather {
            overhead: 2.23713089e-3,
            melt: true,
        };
        let active = [upstream, downstream].into_iter().any(Weather::starts_irs);
        assert!(!upstream.starts_irs());
        assert!(active);
        assert_eq!(
            upstream.intercept(active, 0., || (8.37212778e-4, 0.)),
            (upstream.overhead, 0., 0.)
        );
        // On day 338 OFE 9 also intercepts the entire local supply.
        let nine = Weather {
            overhead: 7.23084449e-5,
            melt: true,
        };
        assert_eq!(
            nine.intercept(true, 0., || (8.37212778e-4, 0.)),
            (nine.overhead, 0., 0.)
        );
    }

    #[test]
    fn trace_melt_alone_skips_idat_and_preserves_local_supply() {
        let trace = Weather {
            overhead: super::super::winter::TRACE_LIMIT,
            melt: true,
        };
        let dry = Weather {
            overhead: 0.,
            melt: true,
        };
        let active = [trace, dry].into_iter().any(Weather::starts_irs);
        assert!(!active);
        assert_eq!(
            trace.intercept(active, 0., || unreachable!()),
            (0., 0., trace.overhead)
        );
        assert!(
            Weather {
                melt: false,
                ..trace
            }
            .starts_irs()
        );
        assert_eq!(
            dry.intercept(true, trace.overhead, || unreachable!()),
            (0., 0., trace.overhead)
        );
    }

    #[test]
    fn roads_return_flow_uses_growth_between_the_two_friction_calls() {
        // Forest IRS, roads-broad-site_cap, 2009/126, OFE 3. FRCFAC sees
        // the same rill geometry twice, with PTGRP in between.
        let surface = event::Surface {
            canopy_height_m: 2.0284946,
            max_height_m: 6.,
            max_live_friction: 6.,
            initial_roughness_m: 0.1,
            roughness_m: 0.006,
            interrill_cover: 0.008616149,
            rill_cover: 0.008616149,
            rill_spacing_m: 1.,
            rill_width_m: 0.19688976,
            length_m: 39.62,
            slope: 0.25625,
        };
        let alpha = return_flow_alpha(&surface, 2.9481306);
        assert!((event::alpha(&surface) - 1.9078324).abs() < 1e-6);
        assert!((alpha - 1.766438).abs() < 1e-6);

        // Active interval endpoints and unaugmented rates from GRNA.
        let mut rows = vec![event::Row::default()];
        for (time, rate) in [
            (164.68407, 0.),
            (486.3533, 3.3965443e-7),
            (600., 7.730477e-6),
            (819.3052, 7.9333395e-6),
            (1226.8046, 5.3358117e-6),
            (1752.1615, 2.6823384e-6),
        ] {
            let last = rows.last().unwrap();
            rows.push(event::Row {
                time,
                excess: last.excess + (time - last.time) * rate,
                ..Default::default()
            });
        }
        let runoff = 0.008654713;
        let surplus = 0.0043801735;
        let forcing = event::PeakForcing {
            alpha,
            length: 105.149994,
            local_length: surface.length_m,
            storm: runoff - surplus,
            surplus,
            rain_duration: 22320.,
        };
        let mut origin = 1515.8328438123426;
        let (peak, _) = forcing.solve_irs(&rows, true, &mut origin);
        let duration = runoff / peak;
        assert!((duration - 975.202).abs() < 0.001, "{duration}");
        assert!((30.488411 * 3600. / duration - 112.549).abs() < 0.0005);
    }

    #[test]
    fn tahoe_return_flow_keeps_the_connected_duration_across_dry_planes() {
        // IRS after WATBAL, P45 22/76 on OFE 12. OFE 11 supplied two hours.
        // P49 6/129 starts dry, then receives one hour of melt at OFE 13.
        let solve = |depth, alpha, length, duration| {
            event::PeakForcing {
                alpha,
                length,
                local_length: length,
                storm: 0.,
                surplus: peak_surplus(depth),
                rain_duration: duration,
            }
            .solve_irs(&[], false, &mut 0.)
        };
        let (peak, profile) = solve(1.37523389, 0.334139079, 3.90833235, 7200.);
        assert_eq!(profile.duration, 7200.);
        assert!((peak - 1.91004714e-4).abs() < 1e-10);
        let (_, dry) = solve(0.015946545, 1., 61.63, 0.);
        assert_eq!(dry.duration, 86400.);
        let (peak, _) = solve(
            0.0915369242,
            0.468178302,
            47.4553833,
            dry.duration.max(3600.),
        );
        assert!((peak - 1.05945514e-6).abs() < 1e-12);
        let threshold = 1e-6_f32;
        assert_eq!(peak_surplus(threshold.next_down()), 0.);
        assert_eq!(peak_surplus(threshold), 0.);
        assert_eq!(peak_surplus(threshold.next_up()), threshold.next_up());
    }

    #[test]
    fn p93_rain_keeps_the_climate_shape_after_thirteen_melt_hours() {
        let rain = Rain {
            depth: 0.0478,
            duration: 26640.,
            timep: 0.1,
            ip: 2.1,
        };
        let length = 68.03;
        let mut transfer = Transfer::default();
        let reference = transfer
            .disaggregate(length, None, rain, None, None)
            .unwrap();
        // Forest 2022 day 5, OFE 1. Captured at entry to DISAG.
        let mut hourly = [0.; 24];
        hourly[..13].copy_from_slice(&[
            5.2258855e-4,
            4.2767162e-4,
            3.4139038e-4,
            7.318778e-3,
            7.257678e-3,
            7.2123185e-3,
            7.1841506e-3,
            7.1866764e-3,
            7.2786696e-3,
            7.4834055e-3,
            7.0502155e-4,
            9.869925e-4,
            3.6300105e-4,
        ]);
        let melt = transfer
            .disaggregate(length, Some(&hourly), rain, None, None)
            .unwrap();
        assert_eq!(melt.duration, 46800.);
        assert!((melt.depth - 0.05426834).abs() < 1e-8);
        transfer.surface_volume = 0.018251638 * length;
        for _ in 2..=3 {
            let storm = transfer
                .disaggregate(length, None, rain, None, None)
                .unwrap();
            assert_eq!(storm.shape, reference.shape);
            assert_eq!(storm.duration, 26640.);
            assert_eq!(storm.shape.last().unwrap().0, storm.duration);
            let peak = storm.shape.iter().map(|&(_, rate)| rate).fold(0., f32::max);
            assert!((peak - 3.593184e-6).abs() < 1e-12);
        }
    }

    #[test]
    fn rain_adds_length_but_no_melt_to_the_next_connected_plane() {
        let rain = Rain {
            depth: 0.01,
            duration: 7200.,
            timep: 0.2,
            ip: 2.,
        };
        let mut transfer = Transfer::default();
        transfer.disaggregate(10., None, rain, None, None).unwrap();
        transfer.surface_volume = 0.01;
        let mut hourly = [0.; 24];
        hourly[5] = 0.006;
        let receiver = transfer
            .disaggregate(20., Some(&hourly), rain, None, None)
            .unwrap();
        assert!((receiver.depth - 0.004).abs() < 1e-9);
        assert_eq!(receiver.duration, 3600.);
        transfer.surface_volume = 0.;
        let separate = transfer
            .disaggregate(20., Some(&hourly), rain, None, None)
            .unwrap();
        assert_eq!(separate.depth, 0.006);
    }
}

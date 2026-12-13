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

pub(super) struct Storm {
    pub shape: Vec<(f32, f32)>,
    pub depth: f32,
    pub duration: f32,
}

// Forest IRS builds a return profile on every connected OFE, including
// dry receivers. CONTIN's hillslope weather check gates peak publication
// after all OFEs have run. Single hourly OFEs use MIXPEAK on event days.
pub(super) fn peak_surplus(depth: f32, hourly: bool, multiple: bool, local_event: bool) -> f32 {
    if depth > 1e-6 && (!hourly || multiple || local_event) {
        depth
    } else {
        0.
    }
}

impl Transfer {
    pub(super) fn disaggregate(
        &mut self,
        length: f32,
        melt: Option<&[f32; 24]>,
        rain: Rain,
        sprinkler: Option<(f32, f32)>,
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
        if let Some((applied, rate)) = sprinkler {
            return Ok(Storm {
                shape: forest_sprinkler_shape(depth, duration, timep, ip, applied, rate)?,
                depth: depth + applied,
                duration: (applied / rate).max(if depth > 0. { duration } else { 0. }),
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
    fn tahoe_return_flow_keeps_the_connected_duration_across_dry_planes() {
        // IRS after WATBAL, P45 22/76 on OFE 12. OFE 11 supplied two hours.
        // P49 6/129 starts dry, then receives one hour of melt at OFE 13.
        let solve = |depth, alpha, length, duration, local_event| {
            event::PeakForcing {
                alpha,
                length,
                local_length: length,
                storm: 0.,
                surplus: peak_surplus(depth, true, true, local_event),
                rain_duration: duration,
            }
            .solve(&[], false, 3.63e-8, &mut 0.)
        };
        let (peak, profile) = solve(1.37523389, 0.334139079, 3.90833235, 7200., false);
        assert_eq!(profile.duration, 7200.);
        assert!((peak - 1.91004714e-4).abs() < 1e-10);
        let (_, dry) = solve(0.015946545, 1., 61.63, 0., false);
        assert_eq!(dry.duration, 86400.);
        let (peak, _) = solve(
            0.0915369242,
            0.468178302,
            47.4553833,
            dry.duration.max(3600.),
            true,
        );
        assert!((peak - 1.05945514e-6).abs() < 1e-12);
        assert_eq!(peak_surplus(1e-6, true, true, true), 0.);
        assert_eq!(peak_surplus(0.001, true, false, false), 0.);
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
        let reference = transfer.disaggregate(length, None, rain, None).unwrap();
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
            .disaggregate(length, Some(&hourly), rain, None)
            .unwrap();
        assert_eq!(melt.duration, 46800.);
        assert!((melt.depth - 0.05426834).abs() < 1e-8);
        transfer.surface_volume = 0.018251638 * length;
        for _ in 2..=3 {
            let storm = transfer.disaggregate(length, None, rain, None).unwrap();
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
        transfer.disaggregate(10., None, rain, None).unwrap();
        transfer.surface_volume = 0.01;
        let mut hourly = [0.; 24];
        hourly[5] = 0.006;
        let receiver = transfer
            .disaggregate(20., Some(&hourly), rain, None)
            .unwrap();
        assert!((receiver.depth - 0.004).abs() < 1e-9);
        assert_eq!(receiver.duration, 3600.);
        transfer.surface_volume = 0.;
        let separate = transfer
            .disaggregate(20., Some(&hourly), rain, None)
            .unwrap();
        assert_eq!(separate.depth, 0.006);
    }
}

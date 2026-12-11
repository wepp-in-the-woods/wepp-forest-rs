//! Impoundment inlets, hydraulic step accounting and sediment-fill reporting.
//! Class order is clay, silt, small aggregates, large aggregates, sand.

/// Daily outlet accounting for Forest src/impmai.for and src/impflo.for.
/// The hydraulic solver supplies each accepted duration and closing discharge.
pub struct PondOutletDay {
    pub hour: f32,
    pub outflow_cfs: f32,
    pub released_ft3: f32,
}

impl PondOutletDay {
    pub fn new(opening_outflow_cfs: f32) -> Self {
        Self {
            hour: 0.,
            outflow_cfs: opening_outflow_cfs,
            released_ft3: 0.,
        }
    }

    /// Limit the proposed step to the next change in inlet rate or midnight.
    pub fn trial_hours(&self, suggested_hours: f32, inlet_end_hour: f32) -> f32 {
        let mut step = suggested_hours.min(24. - self.hour);
        if self.hour < inlet_end_hour {
            step = step.min(inlet_end_hour - self.hour);
        }
        step
    }

    pub fn accept(&mut self, accepted_hours: f32, closing_outflow_cfs: f32) {
        let end_hour = self.hour + accepted_hours;
        self.released_ft3 +=
            (end_hour - self.hour) * 3600. * (closing_outflow_cfs + self.outflow_cfs) / 2.;
        self.hour = end_hour;
        self.outflow_cfs = closing_outflow_cfs;
    }
}

/// Current bed level and fill marker for daily and period-end pond reports.
/// Forest impday.for, impmon.for, impyr.for and impeos.for store stages in feet.
pub struct PondBedReport {
    pub depth_m: f32,
    pub filled: bool,
}

impl PondBedReport {
    pub fn from_stages_ft(bed_ft: f32, full_ft: f32) -> Self {
        Self {
            depth_m: bed_ft / 3.281,
            filled: bed_ft > full_ft,
        }
    }

    /// Retain the first (simulation year, day of year) across subsequent reports.
    pub fn record_first_fill(&self, first: &mut Option<(i32, u16)>, year: i32, day: u16) {
        if self.filled {
            first.get_or_insert((year, day));
        }
    }
}

/// Daily volume, peak and inflow duration for a direct hillslope connection.
/// WSHIQI uses the WSHRED total of subsurface and tile water as a steady
/// background flow. Groundwater baseflow is admitted separately by channels.
pub fn hillslope_water_inflow(hill: &crate::pass_day::HillDay) -> (f32, f32, f32) {
    if hill.lateral > 0. {
        (
            hill.surface + hill.lateral,
            hill.peak.max(hill.surface / 86400.) + hill.lateral / 86400.,
            86400.,
        )
    } else {
        (hill.surface, hill.peak, hill.duration)
    }
}

/// Daily channel state consumed by WSHIQI and WSHSCS.
#[derive(Default, Clone, Copy)]
pub struct PondChannelFlow {
    pub volume_m3: f32,
    pub peak_m3_s: f32,
    pub watershed_area_m2: f32,
    pub runoff_depth_m: f32,
}

/// Return the inlet volume and peak for the left, right and top channels.
/// Unconnected slots use the default zero flow. Source: Forest src/wshiqi.for.
pub fn channel_water_inflow(channels: [PondChannelFlow; 3]) -> (f32, f32) {
    let volume = channels.iter().map(|c| c.volume_m3).sum::<f32>();
    let mut peak = volume / 86400.;
    let mut count = 0;
    let mut peaks = [0.; 3];
    let mut base_minutes = [0.; 3];
    for channel in channels.iter().filter(|c| c.volume_m3 > 0.) {
        let q = channel.peak_m3_s.max(channel.volume_m3 / 86400.);
        peaks[count] = q;
        peak = peak.max(q);
        base_minutes[count] =
            33.333 * (channel.watershed_area_m2 / 1e6) * (channel.runoff_depth_m * 1e3) / q;
        count += 1;
    }
    if count > 1 {
        // WSHSCS samples each triangle at whole minutes. Its first sample
        // at or after time-to-peak takes the channel peak exactly.
        let minutes = base_minutes.iter().copied().fold(0., f32::max).min(1440.) as usize;
        let mut discharge = [0_f32; 3];
        let mut peaked = [false; 3];
        for minute in 1..=minutes {
            let mut combined = 0.;
            for i in 0..count {
                let base = base_minutes[i];
                if minute as f32 > base {
                    continue;
                }
                let crest = base / 2.67;
                if (minute as f32) < crest {
                    discharge[i] += peaks[i] / crest;
                } else if !peaked[i] {
                    discharge[i] = peaks[i];
                    peaked[i] = true;
                } else {
                    discharge[i] = (discharge[i] - peaks[i] / (base - crest)).max(0.);
                }
                combined += discharge[i];
            }
            peak = peak.max(combined);
        }
    }
    (volume, peak)
}

#[derive(Clone, Copy)]
pub struct ChannelSediment {
    pub volume_m3: f32,
    pub concentration_kg_m3: [f32; 5],
    pub diameter_ft: [f32; 5],
}

pub struct PondSediment {
    pub concentration_mg_l: f32,
    pub fraction: [f32; 5],
    pub diameter_mm: [f32; 5],
}

/// Mix connected channels at the WSHIMP inlet. The caller supplies their
/// combined water volume as computed by WSHIQI.
pub fn channel_sediment_inflow(channels: &[ChannelSediment], volume_m3: f32) -> PondSediment {
    let mut mass = [0_f64; 5];
    let mut diameter_mm = [0_f32; 5];
    for (i, class_mass) in mass.iter_mut().enumerate() {
        let mut moment = 0.;
        let mut diameter_ft = 0_f32;
        for channel in channels {
            let load = f64::from(channel.volume_m3) * f64::from(channel.concentration_kg_m3[i]);
            *class_mass += load;
            moment += load * f64::from(channel.diameter_ft[i]);
            diameter_ft = diameter_ft.max(channel.diameter_ft[i]);
        }
        if *class_mass > 0. {
            diameter_ft = (moment / *class_mass) as f32;
        }
        diameter_mm[i] = diameter_ft * (1000. / 3.281);
    }
    let total: f64 = mass.iter().sum();
    PondSediment {
        concentration_mg_l: if volume_m3 > 0. {
            (total / f64::from(volume_m3) * 1000.) as f32
        } else {
            0.
        },
        fraction: mass.map(|m| if total > 0. { (m / total) as f32 } else { 0. }),
        diameter_mm,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pond_release_follows_the_accepted_step() {
        let mut pond = PondOutletDay::new(0.);
        assert_eq!(pond.trial_hours(0.1, 24.), 0.1);
        // An adaptive solver can accept less than its trial step.
        pond.accept(0.05, 1.);
        assert_eq!((pond.hour, pond.released_ft3), (0.05, 90.));
        pond.accept(0.05, 1.);
        assert_eq!((pond.hour, pond.released_ft3), (0.1, 270.));
    }

    #[test]
    fn pond_trials_stop_at_inlet_end_and_midnight() {
        for end in [0.01, 23.95] {
            let mut pond = PondOutletDay::new(1.);
            let first = pond.trial_hours(24., end);
            assert_eq!(first, end);
            pond.accept(first, 1.);
            let last = pond.trial_hours(24., end);
            assert_eq!(last, 24. - end);
            pond.accept(last, 1.);
            assert_eq!(pond.hour, 24.);
            assert_eq!(pond.released_ft3, 86400.);
            assert_eq!(pond.trial_hours(0.1, end), 0.);
        }
    }

    #[test]
    fn direct_hillslope_admits_tile_and_subsurface_water_once() {
        use crate::pass_day::HillDay;
        use openwepp_input_contract::parsers::hbp::{
            HbpLatestEventState, HbpNoEventKind, HbpNoEventPayload,
        };
        let record = HbpLatestEventState::NoEvent(HbpNoEventPayload {
            sim_year_index: 1,
            calendar_year: 1980,
            julian_day: 74,
            source_event_kind: HbpNoEventKind::Subevent,
            subsurface_flow_depth_m: Some(0.00055036),
            subsurface_flow_volume_m3: Some(5.5036),
            tile_drainage_depth_m: Some(0.006),
            tile_drainage_volume_m3: Some(60.),
            baseflow_volume_m3: 0.31605,
            deep_seepage_volume_m3: 0.,
        });
        let (_, mut hill) = HillDay::decode(&record).unwrap();
        assert_eq!(
            hillslope_water_inflow(&hill),
            (65.5036, 65.5036 / 86400., 86400.)
        );
        hill.surface = 10.;
        hill.duration = 600.;
        hill.peak = 0.05;
        assert_eq!(
            hillslope_water_inflow(&hill),
            (75.5036, 0.05 + 65.5036 / 86400., 86400.)
        );
        hill.lateral = 0.;
        assert_eq!(hillslope_water_inflow(&hill), (10., 0.05, 600.));
    }

    #[test]
    fn wet_day_combines_drainage_without_adding_sediment() {
        use crate::pass_day::HillDay;
        use openwepp_input_contract::parsers::hbp::{HbpLatestEventPayload, HbpLatestEventState};
        let record = HbpLatestEventState::EventPayload(HbpLatestEventPayload {
            sim_year_index: 1,
            calendar_year: 1980,
            julian_day: 74,
            forest_source_components: None,
            runoff_volume_m3: 10.,
            duration_seconds: 600.,
            peak_runoff_m3_s: 0.05,
            subsurface_flow_volume_m3: 5.5036,
            tile_drainage_volume_m3: 60.,
            baseflow_volume_m3: 0.31605,
            deep_seepage_volume_m3: 0.,
            sediment_concentration_kg_m3: vec![0.2, 0., 0., 0., 0.],
            particle_diameter_m: vec![],
            particle_flow_fraction: vec![],
            hourly_runoff_volume_m3: vec![],
            hourly_sediment_mass_kg: vec![],
            total_detachment_kg: 0.,
            total_deposition_kg: 0.,
        });
        let (_, hill) = HillDay::decode(&record).unwrap();
        assert_eq!(
            hillslope_water_inflow(&hill),
            (75.5036, 0.05 + 65.5036 / 86400., 86400.)
        );
        assert_eq!(hill.classes, [2., 0., 0., 0., 0.]);
    }

    fn flow(volume: f32, peak: f32) -> PondChannelFlow {
        PondChannelFlow {
            volume_m3: volume,
            peak_m3_s: peak,
            watershed_area_m2: 10000.,
            runoff_depth_m: volume / 10000.,
        }
    }

    #[test]
    fn bed_fill_markers_and_first_date_match_forest() {
        let mut first = None;
        for (year, day, depth, filled) in [
            (1, 1, 0.39, false),
            (1, 2, 0.41, true),
            (1, 3, 1.32, true),
            (1, 4, 0.40, false),
            (2, 1, 0.50, true),
        ] {
            let report = PondBedReport::from_stages_ft(depth * 3.281, 0.40 * 3.281);
            assert_eq!(report.filled, filled);
            assert!((report.depth_m - depth).abs() < 1e-6);
            report.record_first_fill(&mut first, year, day);
            assert_eq!(
                first,
                if (year, day) == (1, 1) {
                    None
                } else {
                    Some((1, 2))
                }
            );
        }
    }

    #[test]
    fn trace_pond_peaks_match_native_inlet() {
        let dry = flow(0., 9e-6);
        for q in [11e-6, 1e-5, 9e-6, 2e-8] {
            let volume = q * 86400.;
            let (v, p) = channel_water_inflow([dry, flow(volume, q), dry]);
            assert_eq!(v, volume);
            assert!((p - q).abs() <= q * 2e-7);
        }
        assert_eq!(channel_water_inflow([dry; 3]), (0., 0.));
        let (v, p) = channel_water_inflow([flow(0.7776, 9e-6); 3]);
        assert!((v - 2.3328).abs() < 5e-7 && (p - 27e-6).abs() < 5e-12);
        assert_eq!(channel_water_inflow([dry, dry, flow(0.01, 9e-6)]).1, 9e-6);
        assert_eq!(
            channel_water_inflow([flow(0.7776, 0.), dry, dry]).1,
            0.7776 / 86400.
        );
    }

    #[test]
    fn unequal_channel_hydrographs_match_native_superposition() {
        let (v, p) = channel_water_inflow([flow(10., 0.001), flow(0.2, 9e-6), flow(0.4, 9e-6)]);
        assert!((v - 10.6).abs() < 2e-6);
        assert!((p - 0.00100608275).abs() < 2e-10);
    }

    #[test]
    fn channel_order_preserves_clay_and_sand_loads() {
        let clay = ChannelSediment {
            volume_m3: 100.,
            concentration_kg_m3: [1., 0., 0., 0., 0.],
            diameter_ft: [0.001; 5],
        };
        let sand = ChannelSediment {
            concentration_kg_m3: [0., 0., 0., 0., 1.],
            diameter_ft: [0.003; 5],
            ..clay
        };
        for channels in [[clay, sand], [sand, clay]] {
            let mix = channel_sediment_inflow(&channels, 200.);
            assert_eq!(mix.concentration_mg_l, 1000.);
            assert_eq!(mix.fraction, [0.5, 0., 0., 0., 0.5]);
            assert_eq!(mix.diameter_mm[0], 0.001 * (1000. / 3.281));
            assert_eq!(mix.diameter_mm[4], 0.003 * (1000. / 3.281));
        }
        let third = ChannelSediment {
            volume_m3: 50.,
            concentration_kg_m3: [2., 0., 0., 0., 0.],
            ..sand
        };
        let mix = channel_sediment_inflow(&[clay, sand, third], 250.);
        assert_eq!(mix.concentration_mg_l, 1200.);
        assert_eq!(mix.fraction, [2. / 3., 0., 0., 0., 1. / 3.]);
        assert!((mix.diameter_mm[0] - 0.002 * (1000. / 3.281)).abs() < 1e-6);
        let clear = ChannelSediment {
            concentration_kg_m3: [0.; 5],
            ..third
        };
        let mix = channel_sediment_inflow(&[clear], clear.volume_m3);
        assert_eq!(mix.concentration_mg_l, 0.);
        assert_eq!(mix.fraction, [0.; 5]);
        assert_eq!(mix.diameter_mm, [0.003 * (1000. / 3.281); 5]);
    }
}

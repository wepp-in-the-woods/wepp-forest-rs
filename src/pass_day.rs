//! Per-hillslope fluxes and surface event timing consumed at the channel inlet.
use openwepp_input_contract::parsers::hbp::HbpLatestEventState as Event;
use std::error::Error;

/// HBP 2.2 fixes the common hillslope export, channel exchange and MC4 clock.
/// A diagnostic with a different step needs its own matching pass reader.
pub const STEP_SECONDS: usize = 600;
pub const PER_HOUR: usize = 3600 / STEP_SECONDS;
pub const INTERVALS: usize = 24 * PER_HOUR;
const _: () = assert!(3600 % STEP_SECONDS == 0);

/// Interval totals. Column zero is water in m³, then five classes in kg.
pub type Arrivals = [[f64; 6]; INTERVALS];

#[derive(Default)]
pub struct HillDay {
    pub intervals: Option<Box<Arrivals>>,
    pub hourly: Option<Box<[f32; 24]>>,
    pub sources: Option<Box<ForestSources>>,
    pub surface: f32,
    pub lateral: f32,
    pub base: f32,
    pub duration: f32,
    pub peak: f32,
    pub classes: [f64; 5],
}
#[derive(Clone, Copy, Default, zerocopy::FromBytes, zerocopy::IntoBytes, zerocopy::Immutable)]
#[repr(C)]
pub struct ForestSources {
    pub storm_volume: f32,
    pub storm_peak: f32,
    pub return_volume: f32,
    pub weights: [f32; 24],
}
impl HillDay {
    pub fn decode(record: &Event) -> Result<((i32, u16), Self), Box<dyn Error>> {
        Ok(match record {
            Event::EventPayload(e) => {
                let concentrations: [f64; 5] =
                    e.sediment_concentration_kg_m3.as_slice().try_into()?;
                (
                    (e.calendar_year, e.julian_day),
                    Self {
                        intervals: e.intervals.clone(),
                        hourly: if e.hourly_runoff_volume_m3.is_empty() {
                            None
                        } else {
                            let volumes: &[f64; 24] =
                                e.hourly_runoff_volume_m3.as_slice().try_into()?;
                            Some(Box::new(volumes.map(|v| v as f32)))
                        },
                        sources: e.forest_source_components.as_ref().map(|values| {
                            Box::new(ForestSources {
                                storm_volume: values[0] as f32,
                                storm_peak: values[1] as f32,
                                return_volume: values[2] as f32,
                                weights: std::array::from_fn(|index| values[index + 3] as f32),
                            })
                        }),
                        surface: e.runoff_volume_m3 as f32,
                        lateral: e.subsurface_flow_volume_m3 as f32
                            + e.tile_drainage_volume_m3 as f32,
                        base: e.baseflow_volume_m3 as f32,
                        duration: e.duration_seconds as f32,
                        peak: e.peak_runoff_m3_s as f32,
                        classes: if let Some(rows) = &e.intervals {
                            std::array::from_fn(|k| rows.iter().map(|r| r[1 + k]).sum())
                        } else {
                            concentrations.map(|v| v * e.runoff_volume_m3)
                        },
                    },
                )
            }
            Event::NoEvent(e) => (
                (e.calendar_year, e.julian_day),
                Self {
                    lateral: e.subsurface_flow_volume_m3.unwrap_or_default() as f32
                        + e.tile_drainage_volume_m3.unwrap_or_default() as f32,
                    base: e.baseflow_volume_m3 as f32,
                    ..Self::default()
                },
            ),
        })
    }
    pub fn slow(&self) -> f32 {
        self.lateral + self.base
    }
}

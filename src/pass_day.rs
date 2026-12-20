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

pub type HillDay = HillInflow<Box<Arrivals>, Box<[f32; 24]>, Box<ForestSources>>;
/// Day-scoped view into the pass window. Only scalar baseflow is adjusted
/// during admission. All three timing payloads can be shared by reference.
pub type HillView<'a> = HillInflow<&'a Arrivals, &'a [f32; 24], &'a ForestSources>;

#[derive(Clone, Copy)]
pub struct HillInflow<I, H, S> {
    pub intervals: Option<I>,
    pub hourly: Option<H>,
    pub sources: Option<S>,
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
        let arrivals = match record {
            Event::EventPayload(e) => e.intervals.clone(),
            Event::NoEvent(_) => None,
        };
        Self::with_arrivals(record, arrivals)
    }

    /// Transfer the interval array into a routing year without copying it.
    pub fn from_record(mut record: Event) -> Result<((i32, u16), Self), Box<dyn Error>> {
        let arrivals = match &mut record {
            Event::EventPayload(e) => e.intervals.take(),
            Event::NoEvent(_) => None,
        };
        Self::with_arrivals(&record, arrivals)
    }

    fn with_arrivals(
        record: &Event,
        arrivals: Option<Box<Arrivals>>,
    ) -> Result<((i32, u16), Self), Box<dyn Error>> {
        Ok(match record {
            Event::EventPayload(e) => {
                let concentrations: [f64; 5] =
                    e.sediment_concentration_kg_m3.as_slice().try_into()?;
                (
                    (e.calendar_year, e.julian_day),
                    Self {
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
                        classes: if let Some(rows) = &arrivals {
                            std::array::from_fn(|k| rows.iter().map(|r| r[1 + k]).sum())
                        } else {
                            concentrations.map(|v| v * e.runoff_volume_m3)
                        },
                        intervals: arrivals,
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
}

impl<I, H, S> Default for HillInflow<I, H, S> {
    fn default() -> Self {
        Self {
            intervals: None,
            hourly: None,
            sources: None,
            surface: 0.,
            lateral: 0.,
            base: 0.,
            duration: 0.,
            peak: 0.,
            classes: [0.; 5],
        }
    }
}

impl<I, H, S> HillInflow<I, H, S> {
    pub fn slow(&self) -> f32 {
        self.lateral + self.base
    }
}

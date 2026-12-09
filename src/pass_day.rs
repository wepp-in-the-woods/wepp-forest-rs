//! Per-hillslope fluxes and surface event timing consumed at the channel inlet.
use openwepp_input_contract::parsers::hbp::HbpLatestEventState as Event;
use std::error::Error;
#[derive(Default)]
pub struct HillDay {
    pub surface: f32,
    pub lateral: f32,
    pub base: f32,
    pub duration: f32,
    pub peak: f32,
    pub classes: [f64; 5],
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
                        surface: e.runoff_volume_m3 as f32,
                        lateral: e.subsurface_flow_volume_m3 as f32,
                        base: e.baseflow_volume_m3 as f32,
                        duration: e.duration_seconds as f32,
                        peak: e.peak_runoff_m3_s as f32,
                        classes: concentrations.map(|v| v * e.runoff_volume_m3),
                    },
                )
            }
            Event::NoEvent(e) => (
                (e.calendar_year, e.julian_day),
                Self {
                    lateral: e.subsurface_flow_volume_m3.unwrap_or_default() as f32,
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

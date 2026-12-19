//! Hillslope-derived loads. Carrier volumes include all sources. The two
//! reach storage fields measure dry hillslope sediment, never pollutant.
use super::*;

table! { typed HillPollutant, "pollutant.hill.parquet",
    year: i16 => "", "Calendar year";
    wepp_id: i32 => "", "Hillslope ID";
    constituent_id: String => "", "Constituent ID";
    area_ha: f64 => "ha", "Hillslope area";
    surface_kg: f64 => "kg", "Surface runoff load";
    lateral_kg: f64 => "kg", "Subsurface lateral and tile load";
    baseflow_kg: f64 => "kg", "Baseflow load before admission";
    dissolved_kg: f64 => "kg", "Dissolved export";
    particulate_kg: f64 => "kg", "Export on delivered sediment";
    total_kg: f64 => "kg", "Total hillslope export";
    yield_kg_ha: f64 => "kg/ha", "Total export per hectare";
}
table! { typed ChannelPollutant, "pollutant.channel.parquet",
    year: i16 => "", "Calendar year";
    wepp_id: i32 => "", "Reach element ID";
    constituent_id: String => "", "Constituent ID";
    hillslope_sediment_end_kg: f64 => "kg", "Dry hillslope sediment in the reach bed at year-end";
    hillslope_sediment_change_kg: f64 => "kg", "Annual gain (+) or loss (-) of hillslope sediment";
    discharge_m3: f64 => "m^3", "Annual outflow volume";
    dissolved_kg: f64 => "kg", "Hillslope-derived dissolved export";
    particulate_kg: f64 => "kg", "Hillslope-derived particulate export";
    total_kg: f64 => "kg", "Total hillslope-derived export";
}
table! { typed OutletPollutant, "pollutant.outlet.parquet",
    year: i16 => "", "Calendar year";
    julian: i16 => "", "Day of year";
    water_year: i16 => "", "Water year";
    wepp_id: i32 => "", "Outlet element ID";
    constituent_id: String => "", "Constituent ID";
    discharge_m3: f64 => "m^3", "Daily discharge";
    sediment_kg: f64 => "kg", "Daily dry sediment from all sources";
    dissolved_kg: f64 => "kg", "Hillslope-derived dissolved export";
    particulate_kg: f64 => "kg", "Hillslope-derived particulate export";
    total_kg: f64 => "kg", "Total hillslope-derived export";
    dissolved_mg_l: Option<f64> => "mg/L", "Daily flow-weighted dissolved concentration";
    total_mg_l: Option<f64> => "mg/L", "Daily flow-weighted total concentration";
}

pub(super) struct Reports {
    channel: Table<ChannelPollutant>,
    outlet: Table<OutletPollutant>,
}
impl Reports {
    pub(super) fn new(dataset: &Dataset) -> Result<Self> {
        Ok(Self {
            channel: Table::new(dataset)?,
            outlet: Table::new(dataset)?,
        })
    }
    pub(super) fn finish(self) -> Result<()> {
        self.channel.finish()?;
        self.outlet.finish()
    }
}

#[derive(Clone, Copy, Default)]
pub struct Export {
    pub dissolved: f64,
    pub particulate: f64,
}

impl Reports {
    pub(super) fn outlet(&mut self, day: &ChannelDay, id: &str, flux: Export) -> Result<()> {
        let discharge_m3 = f64::from(day.volume_m3);
        let total_kg = flux.dissolved + flux.particulate;
        // 10^6 mg/kg divided by 10^3 L/m³.
        let concentration = |kg: f64| (discharge_m3 > 0.).then(|| 1000. * kg / discharge_m3);
        self.outlet.push(OutletPollutant {
            year: day.date.year,
            julian: day.date.julian,
            water_year: day.date.water_year,
            wepp_id: day.element,
            constituent_id: id.into(),
            discharge_m3,
            sediment_kg: day.sediment_kg,
            dissolved_kg: flux.dissolved,
            particulate_kg: flux.particulate,
            total_kg,
            dissolved_mg_l: concentration(flux.dissolved),
            total_mg_l: concentration(total_kg),
        })
    }
    pub(super) fn channel(
        &mut self,
        day: &ChannelDay,
        id: &str,
        flux: Export,
        discharge_m3: f64,
        ending: f64,
        change: f64,
    ) -> Result<()> {
        self.channel.push(ChannelPollutant {
            year: day.date.year,
            wepp_id: day.element,
            constituent_id: id.into(),
            hillslope_sediment_end_kg: ending,
            hillslope_sediment_change_kg: change,
            discharge_m3,
            dissolved_kg: flux.dissolved,
            particulate_kg: flux.particulate,
            total_kg: flux.dissolved + flux.particulate,
        })
    }
}

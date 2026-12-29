//! Forest WSHRED, WSHRUN, ANNCHN and ENDCHN. The physical inputs are HBP
//! records and unrounded MC4 reports. WEPPpyo3 wepp_interchange/src/loss.rs
//! defines the wire format, including the spelling of Subsuface.
use super::*;
use crate::continuous::channel_water::ErosionParticleClass;
use openwepp_input_contract::parsers::hbp::HbpLatestEventState as Event;

const M2_PER_HA: f64 = 10_000.;
const KG_PER_TONNE: f64 = 1000.;

trait Summary: Row {
    type Annual: Row;
    const ANNUAL_VERSION: &'static str;
    fn annual(self, year: i16) -> Self::Annual;
}

// Annual reports prepend year and omit channel contributing area. Keep
// the shared measurements in one declaration for both projections.
macro_rules! summary {
    ($avg:ident, $annual:ident, $name:literal, $version:literal,
        $($id:ident: $ty:ty => $label:literal, $unit:tt, $desc:literal;)+
        $(@average $area:ident: $aty:ty => $alabel:literal, $aunit:tt, $adesc:literal;
            $($tail:ident: $tty:ty => $tlabel:literal, $tunit:tt, $tdesc:literal;)+)?
    ) => {
        table! { $avg, concat!("loss_pw0.", $name, ".parquet"),
            $($id: $ty => $label, $unit, $desc;)+
            $($area: $aty => $alabel, $aunit, $adesc;
              $($tail: $tty => $tlabel, $tunit, $tdesc;)+)?
        }
        table! { $annual, concat!("loss_pw0.all_years.", $name, ".parquet"),
            year: i16 => "year", "", "Calendar year of the annual total";
            $($id: $ty => $label, $unit, $desc;)+
            $($($tail: $tty => $tlabel, $tunit, $tdesc;)+)?
        }
        impl Summary for $avg {
            type Annual = $annual;
            const ANNUAL_VERSION: &'static str = $version;
            fn annual(self, year: i16) -> $annual {
                $annual { year, $($id: self.$id,)+ $($($tail: self.$tail,)+)? }
            }
        }
    };
}

summary! { Hill, AnnualHill, "hill", "2",
    kind: &'static str => "Type", "", "WEPP element type";
    id: i32 => "wepp_id", "", "WEPP network element identifier";
    runoff: f64 => "Runoff Volume", "m^3", "Surface runoff volume delivered by PASS";
    lateral: f64 => "Subrunoff Volume", "m^3", "Subsurface flow volume including tile drainage";
    base: f64 => "Baseflow Volume", "m^3", "Groundwater baseflow volume";
    detached: f64 => "Soil Loss", "kg", "Total soil detachment";
    deposited: f64 => "Sediment Deposition", "kg", "Sediment deposited on the hillslope";
    sediment: f64 => "Sediment Yield", "kg", "Sediment mass leaving the element";
    area: f64 => "Hillslope Area", "ha", "Modeled hillslope area";
    soluble: Option<f64> => "Solub. React. Pollutant", "kg", "Soluble reactive pollutant mass, unavailable without pollutant routing";
    particulate: Option<f64> => "Particulate Pollutant", "kg", "Particulate pollutant mass, unavailable without pollutant routing";
    total: Option<f64> => "Total Pollutant", "kg", "Total pollutant mass, unavailable without pollutant routing";
}
summary! { Channel, AnnualChannel, "chn", "1",
    kind: &'static str => "Type", "", "WEPP element type";
    number: i32 => "chn_enum", "", "One-based channel number";
    discharge: f64 => "Discharge Volume", "m^3", "Volume discharged from channel";
    sediment: f64 => "Sediment Yield", "tonne", "Sediment mass leaving the element";
    detached: f64 => "Soil Loss", "kg", "Total soil detachment";
    inlet: f64 => "Upland Charge", "m^3", "Water entering the channel from upstream";
    lateral: f64 => "Subsuface Flow Volume", "m^3", "Subsurface flow volume credited to the channel";
    @average area: f64 => "Contributing Area", "ha", "Area contributing to the channel";
    soluble: Option<f64> => "Solub. React. Pollutant", "kg", "Soluble reactive pollutant mass, unavailable without pollutant routing";
    particulate: Option<f64> => "Particulate Pollutant", "kg", "Particulate pollutant mass, unavailable without pollutant routing";
    total: Option<f64> => "Total Pollutant", "kg", "Total pollutant mass, unavailable without pollutant routing";
    id: i32 => "wepp_id", "", "WEPP network element identifier";
}
summary! { Particle, AnnualParticle, "class_data", "1",
    class: i8 => "Class", "", "One-based particle class identifier";
    diameter: f64 => "Diameter", "mm", "Representative particle diameter";
    gravity: f64 => "Specific Gravity", "unitless", "Particle density relative to water";
    sand: f64 => "Pct Sand", "%", "Sand content by mass";
    silt: f64 => "Pct Silt", "%", "Silt content by mass";
    clay: f64 => "Pct Clay", "%", "Clay content by mass";
    organic: f64 => "Pct OM", "%", "Organic matter content by mass";
    fraction: f64 => "Fraction In Flow Exiting", "frac", "Fraction of outlet sediment mass in this class";
}
summary! { Outlet, AnnualOutlet, "out", "1",
    key: &'static str => "key", "", "Watershed outlet statistic";
    value: Option<f64> => "value", "", "Statistic in the units specified by this row, null when unavailable";
    units: &'static str => "units", "", "Unit of the outlet statistic";
}

struct Reports<T: Summary> {
    annual: Table<T::Annual>,
    average: Table<T>,
}
impl<T: Summary> Reports<T> {
    fn new(dataset: &Dataset, years: i32) -> Result<Self> {
        Ok(Self {
            annual: Table::with_metadata(
                dataset,
                &[
                    ("table", T::Annual::FILE.trim_end_matches(".parquet")),
                    ("schema_version", T::ANNUAL_VERSION),
                ],
            )?,
            average: Table::with_metadata(
                dataset,
                &[
                    ("table", T::FILE.trim_end_matches(".parquet")),
                    ("average_years", &years.to_string()),
                ],
            )?,
        })
    }
    fn push(&mut self, year: Option<i16>, row: T) -> Result<()> {
        match year {
            Some(year) => self.annual.push(row.annual(year)),
            None => self.average.push(row),
        }
    }
    fn finish(self) -> Result<()> {
        self.annual.finish()?;
        self.average.finish()
    }
}

#[derive(Clone, Copy, Default, zerocopy::FromBytes, zerocopy::IntoBytes, zerocopy::Immutable)]
#[repr(C)]
pub struct HillTotals {
    pub runoff: f64,
    pub lateral: f64,
    pub base: f64,
    pub detached: f64,
    pub deposited: f64,
    pub sediment: f64,
}

impl HillTotals {
    fn accumulate(&mut self, flux: &Self) {
        self.runoff += flux.runoff;
        self.lateral += flux.lateral;
        self.base += flux.base;
        self.detached += flux.detached;
        self.deposited += flux.deposited;
        self.sediment += flux.sediment;
    }
}

impl From<&Event> for HillTotals {
    fn from(record: &Event) -> Self {
        let mut flux = Self::default();
        match record {
            Event::EventPayload(e) => {
                flux.runoff = e.runoff_volume_m3;
                flux.lateral = e.subsurface_flow_volume_m3 + e.tile_drainage_volume_m3;
                flux.base = e.baseflow_volume_m3;
                flux.detached = e.total_detachment_kg;
                // Forest TDEP is signed. The Rust pass stores a magnitude.
                flux.deposited = e.total_deposition_kg.abs();
                flux.sediment =
                    e.sediment_concentration_kg_m3.iter().sum::<f64>() * e.runoff_volume_m3;
            }
            Event::NoEvent(e) => {
                flux.lateral = e.subsurface_flow_volume_m3.unwrap_or_default()
                    + e.tile_drainage_volume_m3.unwrap_or_default();
                flux.base = e.baseflow_volume_m3;
            }
        }
        flux
    }
}

#[derive(Clone, Copy, Default)]
struct ChannelTotals {
    discharge: f64,
    sediment: f64,
    detached: f64,
    inlet: f64,
    lateral: f64,
}

struct Period {
    hills: Vec<HillTotals>,
    channels: Vec<ChannelTotals>,
    rain_m: f64,
    classes_kg: [f64; 5],
}

impl Period {
    fn new(hills: usize, channels: usize) -> Self {
        Self {
            hills: vec![HillTotals::default(); hills],
            channels: vec![ChannelTotals::default(); channels],
            rain_m: 0.,
            classes_kg: [0.; 5],
        }
    }
}

table! { typed HillDelivery, "sediment_delivery.hill.parquet",
    year: i16 => "", "Calendar year of outlet delivery";
    wepp_id: i32 => "", "Source hillslope network ID";
    gross_detachment_kg: f64 => "kg", "Hillslope gross detachment";
    hillslope_export_kg: f64 => "kg", "Export at the hillslope foot";
    outlet_delivery_kg: f64 => "kg", "Hillslope sediment delivered at the watershed outlet";
    hillslope_to_outlet_sdr: Option<f64> => "1", "Outlet delivery divided by hillslope detachment";
    channel_delivery_ratio: Option<f64> => "1", "Outlet delivery divided by hillslope foot export";
}

struct Tables {
    delivery: Option<Table<HillDelivery>>,
    hills: Reports<Hill>,
    channels: Reports<Channel>,
    outlet: Reports<Outlet>,
    particles: Reports<Particle>,
    hill_m2: Vec<f32>,
    channel_m2: Vec<f32>,
    composition: [ErosionParticleClass; 5],
}

pub struct WatershedLoss {
    tables: Tables,
    annual: Period,
    total: Period,
    years: i32,
    completed: i32,
    days: i16,
}

impl WatershedLoss {
    pub(super) fn new(
        dataset: &Dataset,
        years: i32,
        hill_m2: Vec<f32>,
        channel_m2: Vec<f32>,
        composition: [ErosionParticleClass; 5],
        threshold_kg: Option<f64>,
    ) -> Result<Self> {
        if years <= 0 || !channel_m2.last().is_some_and(|a| *a > 0.) {
            return Err("LOSS requires simulation years and a positive outlet area".into());
        }
        Ok(Self {
            annual: Period::new(hill_m2.len(), channel_m2.len()),
            total: Period::new(hill_m2.len(), channel_m2.len()),
            tables: Tables {
                delivery: threshold_kg
                    .map(|kg| {
                        Table::with_metadata(
                            dataset,
                            &[("hillslope_event_threshold_kg", &kg.to_string())],
                        )
                    })
                    .transpose()?,
                hills: Reports::new(dataset, years)?,
                channels: Reports::new(dataset, years)?,
                outlet: Reports::new(dataset, years)?,
                particles: Reports::new(dataset, years)?,
                hill_m2,
                channel_m2,
                composition,
            },
            years,
            completed: 0,
            days: 0,
        })
    }

    // Read each HBP slot once, before groundwater admission or routing.
    pub fn hill(&mut self, index: usize, record: &Event) {
        self.hill_flux(index, &HillTotals::from(record));
    }

    pub fn hill_flux(&mut self, index: usize, record: &HillTotals) {
        self.annual.hills[index].accumulate(record);
        self.total.hills[index].accumulate(record);
    }

    pub fn hill_delivery(&mut self, year: i16, kg: &[f64]) -> Result<()> {
        let table = self
            .tables
            .delivery
            .as_mut()
            .expect("requested hillslope trace");
        for (i, (h, &delivered)) in self.annual.hills.iter().zip(kg).enumerate() {
            table.push(HillDelivery {
                year,
                wepp_id: (i + 1).try_into()?,
                gross_detachment_kg: h.detached,
                hillslope_export_kg: h.sediment,
                outlet_delivery_kg: delivered,
                hillslope_to_outlet_sdr: (h.detached > 0.).then(|| delivered / h.detached),
                channel_delivery_ratio: (h.sediment > 0.).then(|| delivered / h.sediment),
            })?;
        }
        Ok(())
    }

    pub fn channel(
        &mut self,
        day: &ChannelDay,
        inlet_m3: f32,
        lateral_m3: f32,
        detached_kg: f64,
        classes_kg: [f64; 5],
    ) {
        let index = day.channel as usize - 1;
        for period in [&mut self.annual, &mut self.total] {
            let c = &mut period.channels[index];
            c.discharge += f64::from(day.volume_m3);
            c.sediment += day.sediment_kg;
            c.detached += detached_kg;
            c.inlet += f64::from(inlet_m3);
            c.lateral += f64::from(lateral_m3);
            if index + 1 == period.channels.len() {
                for (total, mass) in period.classes_kg.iter_mut().zip(classes_kg) {
                    *total += mass;
                }
            }
        }
    }

    pub fn end_day(&mut self, date: Date, rain_m: f64) -> Result<()> {
        self.days += 1;
        if date.julian != self.days {
            return Err("incomplete watershed LOSS calendar".into());
        }
        self.annual.rain_m += rain_m;
        self.total.rain_m += rain_m;
        if (date.month, date.day_of_month) == (12, 31) {
            self.tables.write(&self.annual, Some(date.year), 1.)?;
            self.completed += 1;
            self.days = 0;
            self.annual = Period::new(self.total.hills.len(), self.total.channels.len());
        }
        Ok(())
    }

    pub(super) fn finish(mut self) -> Result<()> {
        if self.completed != self.years || self.days != 0 {
            return Err("incomplete watershed LOSS years".into());
        }
        self.tables
            .write(&self.total, None, f64::from(self.years))?;
        if let Some(delivery) = self.tables.delivery {
            delivery.finish()?;
        }
        self.tables.hills.finish()?;
        self.tables.channels.finish()?;
        self.tables.outlet.finish()?;
        self.tables.particles.finish()
    }
}

// ANNCHN and ENDCHN describe 2.205 lb as a one-kilogram reporting limit.
// Apply it to the whole period, only when deciding whether to print classes.
const CLASS_REPORT_LIMIT_KG: f64 = 2.205 * crate::KG_PER_LB;
fn class_fractions(outlet: &ChannelTotals, masses: [f64; 5]) -> Option<[f64; 5]> {
    let total = masses.iter().sum::<f64>();
    (outlet.discharge > 0. && total > CLASS_REPORT_LIMIT_KG).then(|| masses.map(|m| m / total))
}

impl Tables {
    fn write(&mut self, period: &Period, year: Option<i16>, years: f64) -> Result<()> {
        for (i, h) in period.hills.iter().enumerate() {
            self.hills.push(
                year,
                Hill {
                    kind: "Hill",
                    id: (i + 1).try_into()?,
                    runoff: h.runoff / years,
                    lateral: h.lateral / years,
                    base: h.base / years,
                    detached: h.detached / years,
                    deposited: h.deposited / years,
                    sediment: h.sediment / years,
                    area: f64::from(self.hill_m2[i]) / M2_PER_HA,
                    soluble: None,
                    particulate: None,
                    total: None,
                },
            )?;
        }
        for (i, c) in period.channels.iter().enumerate() {
            self.channels.push(
                year,
                Channel {
                    kind: "Channel",
                    number: (i + 1).try_into()?,
                    discharge: c.discharge / years,
                    sediment: c.sediment / KG_PER_TONNE / years,
                    detached: c.detached / years,
                    inlet: c.inlet / years,
                    lateral: c.lateral / years,
                    area: f64::from(self.channel_m2[i]) / M2_PER_HA,
                    soluble: None,
                    particulate: None,
                    total: None,
                    id: (self.hill_m2.len() + i + 1).try_into()?,
                },
            )?;
        }

        let outlet = period.channels.last().unwrap();
        let area_m2 = f64::from(*self.channel_m2.last().unwrap());
        let area = area_m2 / M2_PER_HA;
        let hills = period.hills.iter().map(|h| h.detached).sum::<f64>();
        let channels = period.channels.iter().map(|c| c.detached).sum::<f64>();
        let ratio = if hills + channels > 0. {
            outlet.sediment / (hills + channels)
        } else {
            0.
        };
        let yield_t = outlet.sediment / KG_PER_TONNE;
        let mut push = |key, value, units| self.outlet.push(year, Outlet { key, value, units });
        push("Total contributing area to outlet", Some(area), "ha")?;
        // WSHDRV has no channel irrigation in the supported MC4 driver.
        for (annual, average, amount, unit, rate) in [
            (
                "Total precipitation volume in contributing area",
                "Avg. Ann. Precipitation volume in contributing area",
                period.rain_m * area_m2,
                "m^3",
                "m^3/yr",
            ),
            (
                "Total irrigation volume in contributing area",
                "Avg. Ann. irrigation volume in contributing area",
                0.,
                "m^3",
                "m^3/yr",
            ),
            (
                "Total water discharge from outlet",
                "Avg. Ann. water discharge from outlet",
                outlet.discharge,
                "m^3",
                "m^3/yr",
            ),
            (
                "Total hillslope soil loss in contributing area",
                "Avg. Ann. total hillslope soil loss",
                hills / KG_PER_TONNE,
                "tonnes",
                "tonne/yr",
            ),
            (
                "Total channel soil loss",
                "Avg. Ann. total channel soil loss",
                channels / KG_PER_TONNE,
                "tonnes",
                "tonne/yr",
            ),
            (
                "Total sediment discharge from outlet",
                "Avg. Ann. sediment discharge from outlet",
                yield_t,
                "tonnes",
                "tonne/yr",
            ),
            (
                "Sed. delivery per unit area of watershed",
                "Avg. Ann. Sed. delivery per unit area of watershed",
                yield_t / area,
                "T/ha",
                "tonne/ha/yr",
            ),
        ] {
            if year.is_some() {
                push(annual, Some(amount), unit)?;
            } else {
                push(average, Some(amount / years), rate)?;
            }
        }
        push("Sediment Delivery Ratio for Watershed", Some(ratio), "")?;
        if year.is_none() {
            // No routed chemistry. Preserve the keys without implying measured zeros.
            push("Avg. Ann. Phosphorus discharge from outlet", None, "kg/yr")?;
            push(
                "Avg. Ann. P. delivery per unit area of watershed",
                None,
                "kg/ha/yr",
            )?;
        }
        if let Some(fractions) = class_fractions(outlet, period.classes_kg) {
            for (i, (p, fraction)) in self.composition.iter().zip(fractions).enumerate() {
                self.particles.push(
                    year,
                    Particle {
                        class: (i + 1).try_into()?,
                        diameter: p.dia_m * 1000.,
                        gravity: p.spg,
                        sand: p.frsnd * 100.,
                        silt: p.frslt * 100.,
                        clay: p.frcly * 100.,
                        organic: p.frorg * 100.,
                        fraction,
                    },
                )?;
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn subevent_adds_tile_and_lateral_and_preserves_unrouted_baseflow() {
        use openwepp_input_contract::parsers::hbp::{HbpNoEventKind, HbpNoEventPayload};
        let hill = HillTotals::from(&Event::NoEvent(HbpNoEventPayload {
            sim_year_index: 1,
            calendar_year: 2000,
            julian_day: 1,
            source_event_kind: HbpNoEventKind::Subevent,
            subsurface_flow_depth_m: Some(0.002),
            subsurface_flow_volume_m3: Some(2.),
            tile_drainage_depth_m: Some(0.003),
            tile_drainage_volume_m3: Some(3.),
            baseflow_volume_m3: 7.,
            deep_seepage_volume_m3: 11.,
        }));
        assert_eq!((hill.runoff, hill.lateral, hill.base), (0., 5., 7.));
    }

    #[test]
    fn class_threshold_only_controls_display() -> Result<()> {
        let root = tempfile::tempdir()?;
        let dataset = Dataset::new(root.path())?;
        let particle = ErosionParticleClass {
            dia_m: 0.0002,
            spg: 2.65,
            frac: 0.2,
            fall_m_s: 0.02,
            frcly: 0.,
            frslt: 0.,
            frsnd: 1.,
            frorg: 0.,
        };
        let mut loss =
            WatershedLoss::new(&dataset, 3, vec![1000.], vec![1100.], [particle; 5], None)?;
        let limit = CLASS_REPORT_LIMIT_KG;
        for (year, mass) in [(1, limit.next_down()), (2, limit), (3, limit.next_up())] {
            loss.annual.channels[0] = ChannelTotals {
                discharge: 1.,
                sediment: mass,
                ..Default::default()
            };
            loss.annual.classes_kg[0] = mass;
            loss.tables.write(&loss.annual, Some(year), 1.)?;
            assert_eq!(
                loss.tables.outlet.annual.rows[9 * (year as usize - 1) + 6].value,
                Some(mass / 1000.)
            );
            assert_eq!(
                loss.tables.channels.annual.rows.last().unwrap().sediment,
                mass / 1000.
            );
        }
        let rows = &loss.tables.particles.annual.rows;
        assert_eq!(rows.len(), 5);
        assert!(rows.iter().all(|r| r.year == 3));
        assert_eq!(rows[0].fraction, 1.);
        // The mean is below the display limit, but the three-year mass is above.
        loss.total.channels[0].discharge = 1.;
        loss.total.channels[0].sediment = 2.;
        loss.total.classes_kg = [0.5, 1.5, 0., 0., 0.];
        loss.tables.write(&loss.total, None, 3.)?;
        let rows = &loss.tables.particles.average.rows;
        assert_eq!(rows.len(), 5);
        assert_eq!((rows[0].fraction, rows[1].fraction), (0.25, 0.75));
        assert_eq!(class_fractions(&ChannelTotals::default(), [0.; 5]), None);
        Ok(())
    }
}

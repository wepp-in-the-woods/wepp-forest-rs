use super::*;

pub struct Watershed<'a> {
    dataset: Dataset<'a>,
    pub loss: loss::WatershedLoss,
    pollutants: Option<pollutants::Reports>,
    timing: Option<Table<OutletTiming>>,
    sediment: Table<ChannelSediment>,
    events: Table<WatershedEvent>,
    balance: Table<Balance>,
    discharge: Table<Discharge>,
    pub(crate) water: Table<ChannelWater>,
    pub(crate) soil: Table<ChannelSoil>,
}

pub struct ChannelDay {
    pub date: Date,
    pub simulation_year: i16,
    pub element: i32,
    pub channel: i32,
    pub precip_mm: f64,
    pub inflow_m3: f32,
    pub volume_m3: f32,
    pub storage_m3: f32,
    pub baseflow_m3: f32,
    pub loss_m3: f32,
    pub balance_m3: f32,
    pub peak_m3_s: f32,
    pub sediment_kg: f64,
}

impl<'a> Watershed<'a> {
    /// Stage optional CSVs with the tables for no-clobber publication.
    pub fn staging_directory(&self) -> &Path {
        self.dataset.stage.path()
    }

    pub fn new(
        output: &'a Path,
        years: i32,
        hill_m2: Vec<f32>,
        channel_m2: Vec<f32>,
        mode: crate::runfile::SedimentMode,
        threshold_kg: Option<f64>,
        outlet: &crate::continuous::channel_water::Water,
    ) -> Result<Self> {
        let dataset = Dataset::new(output)?;
        Ok(Self {
            loss: loss::WatershedLoss::new(
                &dataset,
                years,
                hill_m2,
                channel_m2,
                outlet.loss_particles()?,
                threshold_kg,
            )?,
            pollutants: None,
            timing: None,
            sediment: Table::with_metadata(
                &dataset,
                &[(
                    "sediment_mode",
                    match mode {
                        crate::runfile::SedimentMode::Daily => "daily",
                        crate::runfile::SedimentMode::Hourly => "hourly",
                        crate::runfile::SedimentMode::Runoff => "runoff",
                        crate::runfile::SedimentMode::Auto => {
                            return Err("unresolved sediment mode".into());
                        }
                    },
                )],
            )?,
            events: Table::new(&dataset)?,
            balance: Table::new(&dataset)?,
            discharge: Table::new(&dataset)?,
            water: Table::new(&dataset)?,
            soil: Table::new(&dataset)?,
            dataset,
        })
    }

    pub fn channel_sediment(
        &mut self,
        day: &ChannelDay,
        deposited: f64,
        bed: Option<(f64, f64)>,
    ) -> Result<()> {
        self.sediment.push(ChannelSediment {
            year: day.date.year,
            julian: day.date.julian,
            wepp_id: day.element,
            sediment_export_kg: day.sediment_kg,
            bed_deposition_kg: deposited,
            bed_remobilization_kg: bed.map(|b| b.0),
            bed_storage_end_kg: bed.map(|b| b.1),
        })
    }

    pub fn daily(&mut self, day: &ChannelDay) -> Result<()> {
        let Date {
            year,
            month,
            day_of_month,
            julian,
            water_year,
            sim_day_index,
        } = day.date;
        // WEPPpyo3 chanwb.rs and chan_peak.rs retain the source year token
        // (calendar year in both Rust reports). SEDOUT uses year - ibyear + 1.
        self.balance.push(Balance {
            year,
            simulation_year: year,
            julian,
            month,
            day_of_month,
            water_year,
            elmt_id: day.element,
            chan_id: day.channel,
            inflow: day.inflow_m3.into(),
            outflow: day.volume_m3.into(),
            storage: day.storage_m3.into(),
            baseflow: day.baseflow_m3.into(),
            loss: day.loss_m3.into(),
            balance: day.balance_m3.into(),
        })?;
        self.events.push(WatershedEvent {
            year,
            sim_day_index,
            simulation_year: day.simulation_year,
            month,
            day_of_month,
            julian,
            water_year,
            precip: day.precip_mm,
            runoff_volume: day.volume_m3.into(),
            peak_runoff: day.peak_m3_s.into(),
            sediment_yield: day.sediment_kg,
            element_id: day.element,
            // Multi-constituent reports are separate from scalar legacy fields.
            soluble_pollutant: None,
            particulate_pollutant: None,
            total_pollutant: None,
        })
    }

    pub fn sample(&mut self, day: &ChannelDay, seconds: usize, q: f32) -> Result<()> {
        let Date {
            year,
            month,
            day_of_month,
            julian,
            water_year,
            ..
        } = day.date;
        self.discharge.push(Discharge {
            year,
            simulation_year: year,
            julian,
            month,
            day_of_month,
            water_year,
            elmt_id: day.element,
            chan_id: day.channel,
            time: seconds as f64,
            peak_discharge: q.into(),
        })
    }

    // WEPPpy skips tc_out entirely when there are no outlet events.
    pub fn timing(
        &mut self,
        date: Date,
        concentration_h: f32,
        duration_h: f32,
        peak_h: f32,
    ) -> Result<()> {
        let table = match &mut self.timing {
            Some(table) => table,
            None => self.timing.insert(Table::new(&self.dataset)?),
        };
        table.push(OutletTiming {
            day: date.julian,
            year: date.year,
            sim_day_index: date.sim_day_index,
            julian: date.julian,
            concentration: concentration_h.into(),
            duration: duration_h.into(),
            peak: peak_h.into(),
        })
    }

    pub fn enable_pollutants(&mut self) -> Result<()> {
        self.pollutants = Some(pollutants::Reports::new(&self.dataset)?);
        Ok(())
    }
    pub fn outlet_pollutant(&mut self, day: &ChannelDay, id: &str, flux: Export) -> Result<()> {
        self.pollutants.as_mut().unwrap().outlet(day, id, flux)
    }
    pub fn channel_pollutant(
        &mut self,
        day: &ChannelDay,
        id: &str,
        flux: Export,
        discharge: f64,
        ending: f64,
        change: f64,
    ) -> Result<()> {
        self.pollutants
            .as_mut()
            .unwrap()
            .channel(day, id, flux, discharge, ending, change)
    }

    pub fn finish(self) -> Result<()> {
        if let Some(reports) = self.pollutants {
            reports.finish()?;
        }
        if let Some(table) = self.timing {
            table.finish()?;
        }
        self.loss.finish()?;
        self.sediment.finish()?;
        self.events.finish()?;
        self.balance.finish()?;
        self.discharge.finish()?;
        self.water.finish()?;
        self.soil.finish()?;
        self.dataset.publish()
    }
}

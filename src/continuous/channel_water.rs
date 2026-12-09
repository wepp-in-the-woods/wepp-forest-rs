//! Channel WSHIRS/TRNLOS and hourly local water balance for the fallow deck.
use super::{plant::Plant, soil::Column, solar, winter::Snow};
use crate::event;
use openwepp_climate_runtime_adapter::{SharedNoBreakpointForcing as Day, forest_event_shape};
use openwepp_input_contract::parsers::{management::*, pmetpara, snow, soil};
use std::{error::Error, fs, path::Path};
pub struct Water {
    column: Column,
    pack: Snow,
    plant: Plant,
    snow: snow::SnowParseOutput,
    geo: solar::AspectGeometry,
    previous_temp: f32,
    kcb: f32,
    rawp: f32,
    rough: f32,
    kinetic_energy: f32,
    cec: f32,
    area: f32,
    length: f32,
    slope: f32,
    elev: f32,
}
impl Water {
    pub fn new(
        dir: &Path,
        soilname: &str,
        man: &str,
        length: f32,
        width: f32,
        slope: f32,
        azm: f32,
        latitude: f32,
        elev: f32,
    ) -> Result<Self, Box<dyn Error>> {
        let profile = soil::parse_soil(
            &fs::read_to_string(dir.join(soilname))?,
            soil::SoilParserOptions {
                mode: soil::ParserMode::Compatibility,
                ..Default::default()
            },
        )?;
        let column = Column::channel(&profile)?;
        let mg = parse_management_from_path(dir.join(man), ParseMode::Compatibility)?;
        let InitialScenarioData::Cropland(ini) =
            &mg.registries.initials[mg.schedule.ofe_initial_refs[0] - 1].data
        else {
            return Err("expected fallow initial conditions".into());
        };
        let scenario = &mg.registries.plants[0];
        let PlantScenarioData::Cropland(crop) = &scenario.data else {
            return Err("expected fallow".into());
        };
        let mut pm = pmetpara::parse_pmetpara_file(
            dir.join("pmetpara.txt"),
            pmetpara::PmetparaParseOptions {
                mode: pmetpara::ParseMode::Compatibility,
                require_sidecar: true,
            },
        )?;
        let pars = pm.lookup_record(&scenario.meta.name, pmetpara::ParseMode::Compatibility)?;
        let plant = Plant::new(crop, ini.base_line[1] as f32, 0., 0.);
        let snow = snow::parse_snow_file(
            dir.join("snow.txt"),
            snow::SnowParseOptions {
                mode: snow::ParseMode::Compatibility,
            },
        )?;
        let mut pack = Snow::default();
        pack.density = snow.newsnw as f32;
        Ok(Self {
            column,
            pack,
            plant,
            snow,
            geo: solar::geometry(latitude, slope, azm),
            previous_temp: 0.,
            kcb: pars.kcb as f32,
            rawp: pars.rawp as f32,
            kinetic_energy: ini.residue_line[0] as f32 * 15.,
            cec: profile.ofes[0].layers[0].cec_meq_100g as f32,
            rough: ini.residue_line[3] as f32,
            area: length * width,
            length,
            slope,
            elev,
        })
    }
    pub fn particles(&self) -> Result<[(f64, f64, f64, f64); 5], Box<dyn Error>> {
        Ok(super::erosion::particles(&self.column.layers[0])?
            .map(|p| (p.dia_m * 3.281, p.spg, p.frac, p.fall_m_s * 3.281)))
    }
    pub fn step(
        &mut self,
        d: &Day,
        j: u16,
        first: bool,
        runon: f32,
        hill_duration: f32,
    ) -> Result<(f32, f32), Box<dyn Error>> {
        let sky = solar::sunmap(d.rad as f32, j as i32, self.geo);
        let rain = d.prcp as f32;
        let (liquid, dur, shape) = if d.tmin <= 0. || self.pack.depth > 0. {
            let hourly = self.pack.step(
                d,
                j as i32,
                sky,
                self.geo.radlat,
                0.,
                &self.snow,
                &mut self.previous_temp,
                first,
            );
            (
                hourly.iter().sum(),
                hourly.iter().filter(|&&v| v > 0.).count() as f32 * 3600.,
                event::melt_shape(&hourly)?,
            )
        } else {
            self.pack.end_winter();
            (
                rain,
                d.stmdur as f32,
                forest_event_shape(rain, d.stmdur as f32, d.timep as f32, d.ip as f32)?,
            )
        };
        let (avks, sm) = self.column.hydraulic();
        let top = &self.column.layers[0];
        let wetfront =
            (0.147 - 0.15 * top.sand.powi(2) - 0.0003 * top.clay * top.density).max(0.005);
        let sc = 0.736 + 0.19 * top.sand;
        let crust = (sc / (1. + (45.19 - 46.68 * sc) / (100. * wetfront))).max(0.20);
        let cke = (-0.0028 + 0.0113 * top.sand + 0.125 * top.clay / self.cec).clamp(0.0001, 0.01);
        let exponent = (-cke * self.kinetic_energy * (1. - self.rough.min(0.04) / 0.04)).max(-25.);
        let ks = avks * (crust + (1. - crust) * exponent.exp());
        if liquid > 0. && d.tmin >= 0. {
            for pair in shape.windows(2) {
                let hours = (pair[1].0 - pair[0].0) / 3600.;
                let intensity = (pair[0].1 * 3600.).min(0.0765);
                if intensity > 0. {
                    self.kinetic_energy +=
                        ((3.812 + 0.3796 * intensity.ln()) * hours * intensity * 10000.).max(0.);
                }
            }
        }
        let depression =
            (0.112 * self.rough + 3.1 * self.rough.powi(2) - 1.2 * self.rough * self.slope).max(0.);
        let mut local = 0.;
        let mut routed = 0.;
        if liquid > 0. && shape.iter().any(|r| r.1 > ks) {
            let storage = self
                .column
                .layers
                .iter()
                .take(2)
                .map(|l| (l.ul - l.st - l.ice).max(0.))
                .sum();
            let perc = self
                .column
                .layers
                .iter()
                .map(|l| l.ks)
                .fold(f32::INFINITY, f32::min);
            let (_, excess, runoff) = event::solve_plane(
                &shape,
                dur,
                ks,
                sm,
                storage,
                perc,
                0.,
                depression,
                self.length,
                (self.slope * 8. * 9.807 / 1.11).sqrt(),
            )?;
            local = excess * self.area;
            if local > 0. {
                routed = runon + runoff * self.area;
            }
        }
        if local == 0. && runon > 0.001 {
            let mut td = hill_duration.max(dur);
            if td <= 0. {
                td = 86400.;
            }
            let t = td * ks / sm;
            let pot =
                (sm * (t + (2. * t).sqrt() - 0.02987 * t.powf(0.7913)) + depression) * self.area;
            routed = (runon + liquid * self.area - pot).max(0.);
        }
        let fin = liquid + (runon - routed) / self.area;
        for h in 1..=24 {
            self.column.percolate(fin / 24.);
            if h == 24 {
                self.plant.evaporation(
                    d,
                    self.elev,
                    sky.rpoth_mj_m2,
                    self.kcb,
                    self.rawp,
                    0.,
                    &mut self.column.layers,
                );
            }
            let (_, overflow) = self.column.drain(self.slope, self.length);
            routed += overflow * self.area;
        }
        Ok((local, runon + local - routed))
    }
}

//! Channel WSHIRS/TRNLOS and hourly local water balance for the fallow deck.
use super::{plant::Plant, soil::Column, solar, winter::Snow};
use crate::event;
use openwepp_climate_runtime_adapter::{SharedNoBreakpointForcing as Day, forest_event_shape};
use openwepp_input_contract::parsers::{management::*, pmetpara, snow, soil};
use std::{error::Error, fs, path::Path};
pub struct Water {
    column: Column,
    frost: Option<super::frost::Frost>,
    albedo: f32,
    pack: Snow,
    plant: Plant,
    snow: snow::SnowParseOutput,
    geo: solar::AspectGeometry,
    previous_temp: f32,
    previous_ks: f32,
    kcb: f32,
    rawp: f32,
    surface: event::Surface,
    cover_state: super::plant::ResidueCover,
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
        monthly: &openwepp_input_contract::parsers::climate::ClimateMonthlyStats,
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
        let (spacing, rill_width) = super::plant::rill_geometry(ini);
        let PlantScenarioData::Cropland(residue) = &mg.registries.plants[ini.iresd - 1].data else {
            return Err("expected cropland residue".into());
        };
        let cover_state = super::plant::ResidueCover::new(ini, residue);
        let rough = (ini.residue_line[3] as f32).max(0.006);
        let surface = event::Surface {
            canopy_height_m: 0.,
            initial_roughness_m: rough,
            roughness_m: rough,
            interrill_cover: ini.base_line[5] as f32,
            rill_cover: ini.residue_line[2] as f32,
            max_height_m: crop.growth_line[7] as f32,
            max_live_friction: crop.growth_line[4] as f32,
            rill_spacing_m: spacing,
            rill_width_m: rill_width,
            length_m: length,
            slope,
        };
        let plant = Plant::new(crop, ini.base_line[1] as f32, 0., 0.);
        let snow = snow::parse_snow_file(
            dir.join("snow.txt"),
            snow::SnowParseOptions {
                mode: snow::ParseMode::Compatibility,
            },
        )?;
        let mut pack = Snow::default();
        pack.density = snow.newsnw as f32;
        use openwepp_input_contract::parsers::frost;
        let frost = if profile.ksflag {
            Some(super::frost::Frost::new(
                &column,
                monthly,
                frost::parse_frost_from_path(
                    dir.join("frost.txt"),
                    frost::ParseMode::Compatibility,
                )?,
            ))
        } else {
            None
        };
        Ok(Self {
            frost,
            albedo: profile.ofes[0].salb as f32,
            column,
            pack,
            plant,
            snow,
            geo: solar::geometry(latitude, slope, azm),
            previous_temp: 0.,
            previous_ks: 0.,
            kcb: pars.kcb as f32,
            rawp: pars.rawp as f32,
            kinetic_energy: ini.residue_line[0] as f32 * 15.,
            cec: profile.ofes[0].layers[0].cec_meq_100g as f32,
            surface,
            cover_state,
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
        let ridge_fraction =
            (self.surface.rill_spacing_m - self.surface.rill_width_m) / self.surface.rill_spacing_m;
        (self.surface.interrill_cover, self.surface.rill_cover) =
            self.cover_state.advance(&mut self.plant, ridge_fraction);
        self.surface.canopy_height_m = self.plant.height;
        let sky = solar::sunmap(d.rad as f32, j as i32, self.geo);
        let rain = d.prcp as f32;
        let (avks, sm) = self.column.hydraulic();
        let top = &self.column.layers[0];
        let wetfront =
            (0.147 - 0.15 * top.sand.powi(2) - 0.0003 * top.clay * top.density).max(0.005);
        let sc = 0.736 + 0.19 * top.sand;
        let crust = (sc / (1. + (45.19 - 46.68 * sc) / (100. * wetfront))).max(0.20);
        let cke = (-0.0028 + 0.0113 * top.sand + 0.125 * top.clay / self.cec).clamp(0.0001, 0.01);
        let exponent =
            (-cke * self.kinetic_energy * (1. - self.surface.roughness_m.min(0.04) / 0.04))
                .max(-25.);
        let sealing = crust + (1. - crust) * exponent.exp();
        let ks = if let Some(f) = &self.frost {
            let cover = ridge_fraction * self.surface.interrill_cover
                + (1. - ridge_fraction) * self.surface.rill_cover;
            let warm_precip = if d.tmax + d.tmin > 0. { rain } else { 0. };
            f.conductivity(&mut self.column, sealing, cover, warm_precip)
        } else {
            avks * sealing
        };
        let trace = std::env::var_os("WEPP_CHANNEL_FROST_TRACE").is_some();
        if trace && let Some(f) = &self.frost {
            let (depth, ice, _) = f.observation();
            eprintln!(
                "INFPAR {} {j} {depth} {ice} {} {ks} {sm} {} {}",
                d.year, self.previous_ks, self.column.layers[0].st, self.column.layers[1].st
            );
        }
        self.previous_ks = ks;
        let warm_rain = self.pack.depth <= 0. && d.tmin >= 0. && rain > 0.;
        let (liquid, dur, shape) = if d.tmin <= 0.
            || self.pack.depth > 0.
            || self.frost.as_ref().is_some_and(|f| f.frozen())
        {
            if let Some(f) = &mut self.frost {
                f.ingress(&self.column);
            }
            let hourly = self.pack.step(
                d,
                j as i32,
                sky,
                self.geo.radlat,
                0.,
                &self.snow,
                &mut self.previous_temp,
                first,
                |t, raw_air, r, s, rho| {
                    if let Some(f) = &mut self.frost {
                        f.hour(
                            j,
                            t,
                            raw_air,
                            r,
                            sky.cloud_fraction,
                            d.vwind as f32,
                            self.albedo,
                            self.surface.roughness_m,
                            s,
                            rho,
                        );
                    }
                },
            );
            if let Some(f) = &mut self.frost {
                f.finish(&mut self.column);
            }
            if warm_rain {
                (
                    rain,
                    d.stmdur as f32,
                    forest_event_shape(rain, d.stmdur as f32, d.timep as f32, d.ip as f32)?,
                )
            } else {
                (
                    hourly.iter().sum(),
                    hourly.iter().filter(|&&v| v > 0.).count() as f32 * 3600.,
                    event::melt_shape(&hourly)?,
                )
            }
        } else {
            self.pack.end_winter();
            (
                rain,
                d.stmdur as f32,
                forest_event_shape(rain, d.stmdur as f32, d.timep as f32, d.ip as f32)?,
            )
        };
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
        let depression = (0.112 * self.surface.roughness_m
            + 3.1 * self.surface.roughness_m.powi(2)
            - 1.2 * self.surface.roughness_m * self.slope)
            .max(0.);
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
            let (_, excess, runoff) = event::solve_plane_with_runon(
                &shape,
                dur,
                ks,
                sm,
                storage,
                perc,
                0.,
                depression,
                self.length,
                event::alpha(&self.surface),
                runon / self.area,
            )?;
            local = excess * self.area;
            if local > 0. {
                routed = runoff * self.area;
            }
        }
        if local == 0. && runon > 0.001 {
            // On this non-breakpoint deck WSHCQI runs before IDAT constructs
            // the local rain or melt event. Only incoming events have a duration.
            let mut td = hill_duration;
            if td <= 0. {
                td = 86400.;
            }
            if std::env::var_os("WEPP_CHANNEL_RECESSION_TRACE").is_some() {
                eprintln!("TRNLOS {} {j} {ks} {sm} {td} {runon} {liquid}", d.year);
            }
            let t = td * ks / sm;
            let pot =
                (sm * (t + (2. * t).sqrt() - 0.02987 * t.powf(0.7913)) + depression) * self.area;
            routed = (runon + liquid * self.area - pot).max(0.);
        }
        let fin = liquid + runon / self.area - routed / self.area;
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
        if trace && let Some(f) = &self.frost {
            let (_, _, ice) = f.observation();
            eprintln!("END {} {j} {}", d.year, ice * 1000.);
        }
        Ok((local, runon + local - routed))
    }
}

//! Channel WSHIRS/TRNLOS and hourly local water balance for the fallow deck.
pub(crate) use super::erosion::ErosionParticleClass;
use super::{plant::Plant, soil::Column, solar, winter::Snow};
use crate::event;
use crate::pass_day::{INTERVALS, PER_HOUR, STEP_SECONDS};
use openwepp_climate_runtime_adapter::{SharedNoBreakpointForcing as Day, forest_event_shape};
use openwepp_input_contract::parsers::{frost, management::*, pmetpara, soil};
use std::{error::Error, fs, path::Path};

const STEP: f64 = STEP_SECONDS as f64;

/// State shared by WSHDRV while processing a sequence of channel planes.
#[derive(Default)]
pub struct WeatherMemory {
    local_duration: f32,
    pub storm_hours: Option<(f32, f32)>,
    warm_rain: bool,
    melt: bool,
}
impl WeatherMemory {
    pub fn start_day(&mut self) {
        self.local_duration = 0.;
        self.storm_hours = None;
        self.warm_rain = false;
        self.melt = false;
    }

    pub fn include(&mut self, forcing: &ChannelForcing) {
        // WSHDRV combines routing flags only after each plane has
        // partitioned precipitation and selected its own storm.
        self.warm_rain |= !forcing.winter_input && forcing.liquid > 0.;
        self.melt |= forcing.winter_input
            && (forcing.released_rain || forcing.liquid > super::winter::TRACE_LIMIT);
    }

    // WSHCQI reads DUR from the last IDAT call in *deck* order, even
    // across independent branches. Neither update depends on routed flow.
    pub fn routing(&mut self, forcing: &ChannelForcing, admitted_base_m3: f32) -> RoutingWeather {
        let previous_duration = self.local_duration;
        let run_wshirs = self.run_wshirs(admitted_base_m3);
        if run_wshirs && forcing.liquid > 0. {
            self.local_duration = forcing.dur;
            let hours = forcing.dur / 3600.;
            self.storm_hours = Some((hours, hours * forcing.peak_fraction));
        }
        RoutingWeather {
            previous_duration,
            local_duration: self.local_duration,
            run_wshirs,
        }
    }

    // WSHDRV checks NORFLG and NOMELT across all channel planes,
    // then QBASE for this reach. Channel irrigation is unsupported.
    fn run_wshirs(&self, admitted_base_m3: f32) -> bool {
        self.warm_rain || self.melt || admitted_base_m3 > 0.
    }
}

pub struct RoutingWeather {
    previous_duration: f32,
    local_duration: f32,
    run_wshirs: bool,
}

pub struct Preparation {
    pub humidity: Option<super::climate_input::Humidity>,
    pub air: Option<[f32; 24]>,
    sky: solar::SunmapResult,
    winter: bool,
}

pub struct ChannelForcing {
    precip_mm: f64,
    released_rain: bool,
    winter_input: bool,
    liquid: f32,
    dur: f32,
    peak_fraction: f32,
    shape: Vec<(f32, f32)>,
    ks: f32,
    sm: f32,
    perc: f32,
    radpot_ly: f32,
}

// GRNA rows and climate intensities are constant between dated endpoints.
fn allocate(grid: &mut [f64; INTERVALS], start: f32, end: f32, amount: f64) {
    if end <= start || amount <= 0. {
        return;
    }
    let (a, b) = (f64::from(start), f64::from(end));
    for (i, x) in grid.iter_mut().enumerate().skip((a / STEP) as usize) {
        let t = i as f64 * STEP;
        if t >= b {
            break;
        }
        *x += amount * ((t + STEP).min(b) - t.max(a)) / (b - a);
    }
}

pub struct WaterFlux {
    pub precip_mm: f64,
    liquid: f32,
    /// Volume entering WSHRUN before MC4 routing, in cubic metres.
    pub routed: f32,
    ks: f32,
    sm: f32,
    ep: f32,
    es: f32,
    deep: f32,
    runon: f32,
    subrunon_m3: f32,
    pub effective_length_m: f32,
    pub local_m3: f32,
    pub loss_m3: f32,
    /// Signed additions to each receiving interval, after actual withdrawals.
    pub exchange_m3: Box<[f64; INTERVALS]>,
    pub unmet_m3: f64,
    pub drainage_m3: [f64; 24],
    pub duration_s: f32,
    pub subsurface_m3: f32,
}

pub struct Water {
    pub receiver: Option<crate::groundwater::ReachDay>,
    pub intake: f64,
    pub returned: f64,
    pub soil_supply: f64,
    pub soil_et: f64,
    pub trace: crate::runfile::ChannelTrace,
    column: Column,
    frost: Option<super::frost::Frost>,
    albedo: f32,
    pack: Snow,
    plant: Plant,
    snow: crate::runfile::Snow,
    geo: solar::AspectGeometry,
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

/// Parsed deck inputs shared by the entire channel network.
pub struct Inputs {
    profile: soil::SoilProfile,
    mg: ManagementParseOutput,
    yearly_ids: Vec<usize>,
    pm: pmetpara::PmetparaFile,
    snow: crate::runfile::Snow,
    frost: Option<frost::FrostParseOutput>,
}

impl Inputs {
    pub fn validate_free_bed(&self, count: usize) -> Result<(), Box<dyn Error>> {
        if self.profile.ofes.len() != count
            || self
                .profile
                .restrictive_layer
                .as_ref()
                .is_some_and(|b| b.slflag)
        {
            return Err("expected one unrestricted channel soil per reach".into());
        }
        Ok(())
    }
    pub fn read(
        dir: &Path,
        soilname: &str,
        man: &str,
        pm_file: Option<&str>,
        snow: Option<&crate::runfile::Snow>,
        frost_file: Option<&str>,
    ) -> Result<Self, Box<dyn Error>> {
        let profile = soil::parse_soil(
            &fs::read_to_string(dir.join(soilname))?,
            soil::SoilParserOptions {
                mode: soil::ParserMode::Compatibility,
                ..Default::default()
            },
        )?;
        let mg = super::read_management(&dir.join(man))?;
        let mut yearly_ids = vec![0; mg.topology_count];
        for slot in &mg.schedule.slots {
            let [id] = slot.yearly_refs.as_slice() else {
                return Err("expected one fallow rotation per channel".into());
            };
            let previous = &mut yearly_ids[slot.ofe_index];
            if *previous != 0 && *previous != *id {
                return Err("changing channel management is unsupported".into());
            }
            *previous = *id;
        }
        let pm = crate::runfile::pm(dir, pm_file)?;
        let snow = crate::runfile::snow(snow)?;
        let frost = profile
            .ksflag
            .then_some(crate::runfile::frost(dir, frost_file)?);
        Ok(Self {
            profile,
            mg,
            yearly_ids,
            pm,
            snow,
            frost,
        })
    }
}

impl Water {
    pub fn soil_area(&self) -> f64 {
        f64::from(self.area)
    }
    pub fn stock(&self) -> f64 {
        self.column
            .layers
            .iter()
            .map(|l| f64::from(l.st) + f64::from(l.ice))
            .sum::<f64>()
            * self.soil_area()
    }
    #[cfg(test)]
    fn new(
        dir: &Path,
        channel_index: usize,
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
        // Historical channel clock probes use RST and the Forest pack.
        let legacy = toml::from_str("precipitation_phase='legacy_rst'")?;
        Self::from_inputs(
            &mut Inputs::read(
                dir,
                soilname,
                man,
                Some("pmetpara.txt"),
                Some(&legacy),
                None,
            )?,
            channel_index,
            length,
            width,
            slope,
            azm,
            latitude,
            elev,
            monthly,
        )
    }

    pub fn from_inputs(
        inputs: &mut Inputs,
        channel_index: usize,
        length: f32,
        width: f32,
        slope: f32,
        azm: f32,
        latitude: f32,
        elev: f32,
        monthly: &openwepp_input_contract::parsers::climate::ClimateMonthlyStats,
    ) -> Result<Self, Box<dyn Error>> {
        let profile = &inputs.profile;
        let mg = &inputs.mg;
        let column = Column::channel(profile, channel_index)?;
        let InitialScenarioData::Cropland(ini) = &mg.registries.initials[mg
            .schedule
            .ofe_initial_refs
            .get(channel_index)
            .ok_or("missing channel management initial")?
            - 1]
        .data
        else {
            return Err("expected fallow initial conditions".into());
        };
        let id = inputs.yearly_ids[channel_index];
        if id == 0 {
            return Err("missing channel management slot".into());
        }
        let YearlyScenarioData::Cropland(yearly) = &mg.registries.yearlies[id - 1].data else {
            return Err("expected cropland fallow channel management".into());
        };
        if yearly.imngmt != 3 || yearly.tilseq != 0 || yearly.drset != 0 || yearly.conset != 0 {
            return Err("expected unmanaged fallow channels".into());
        }
        let scenario = &mg.registries.plants[yearly.itype - 1];
        let PlantScenarioData::Cropland(crop) = &scenario.data else {
            return Err("expected fallow".into());
        };
        let pars = inputs
            .pm
            .lookup_record(&scenario.meta.name, pmetpara::ParseMode::Compatibility)?;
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
        let pack = Snow::initial(0., &inputs.snow);
        let frost = inputs
            .frost
            .clone()
            .map(|controls| super::frost::Frost::new(&column, monthly, controls));
        Ok(Self {
            trace: Default::default(),
            receiver: None,
            intake: 0.,
            returned: 0.,
            soil_supply: 0.,
            soil_et: 0.,
            frost,
            albedo: profile.ofes[channel_index].salb as f32,
            column,
            pack,
            plant,
            snow: inputs.snow.clone(),
            geo: solar::geometry(latitude, slope, azm),
            previous_ks: 0.,
            kcb: pars.kcb as f32,
            rawp: pars.rawp as f32,
            kinetic_energy: ini.residue_line[0] as f32 * 15.,
            cec: profile.ofes[channel_index].layers[0].cec_meq_100g as f32,
            surface,
            cover_state,
            area: length * width,
            length,
            slope,
            elev,
        })
    }
    /// Forest watbalprint.f90 and WATBAL_HOURLY. Channel-plane
    /// runoff is the water balance result before MC4 reach routing.
    pub fn report(
        &self,
        tables: &mut crate::interchange::Watershed,
        day: &crate::interchange::ChannelDay,
        flux: &WaterFlux,
    ) -> Result<(), Box<dyn Error>> {
        use super::parquet::{Profile, mm};
        use crate::interchange::{ChannelSoil, ChannelWater, Date};
        let Date {
            year,
            month,
            day_of_month,
            julian,
            water_year,
            ..
        } = day.date;
        let wepp_id = day.channel;
        let ofe = wepp_id.try_into()?;
        let frost = self.frost.as_ref().map(|f| f.pass_state(false));
        let profile = Profile::new(&self.column.layers, frost.as_ref());
        let area = f64::from(self.area);
        let depth = |volume: f32| f64::from(volume) * 1000. / area;
        let q = depth(flux.routed);
        tables.water.push(ChannelWater {
            wepp_id,
            julian,
            year,
            simulation_year: year,
            month,
            day_of_month,
            water_year,
            ofe,
            j: julian,
            y: year,
            p: day.precip_mm,
            rm: mm(flux.liquid),
            q,
            ep: mm(flux.ep),
            es: mm(flux.es),
            er: 0.,
            dp: mm(flux.deep),
            upstrmq: depth(flux.runon),
            subrin: depth(flux.subrunon_m3),
            latqcc: depth(flux.subsurface_m3),
            total_soil_water: profile.liquid,
            frozwt: profile.frozen,
            snow_water: mm(self.pack.swe()),
            qofe: q,
            tile: 0.,
            irr: 0.,
            surf: depth(day.storage_m3),
            base: depth(day.baseflow_m3),
            area,
        })?;
        let top = &self.column.layers[0];
        tables.soil.push(ChannelSoil {
            wepp_id,
            ofe_id: ofe,
            year,
            day: julian,
            julian,
            month,
            day_of_month,
            water_year,
            ofe,
            poros: f64::from(top.por) * 100.,
            keff: f64::from(flux.ks) * 3.6e6,
            suct: mm(flux.sm),
            fc: top.theta_fc.into(),
            wp: top.wp.into(),
            rough: mm(self.surface.roughness_m),
            // Channel bed erodibility has no hillslope adjustment factors.
            ki: None,
            kr: None,
            tauc: None,
            saturation: profile.saturation,
            tsw: profile.tsw,
            tsmf: profile.tsmf,
        })
    }
    pub(crate) fn loss_particles(&self) -> Result<[ErosionParticleClass; 5], Box<dyn Error>> {
        Ok(super::erosion::particles(&self.column.layers[0])?)
    }
    pub fn particles(&self) -> Result<[(f64, f64, f64, f64); 5], Box<dyn Error>> {
        Ok(self
            .loss_particles()?
            .map(|p| (p.dia_m * 3.281, p.spg, p.frac, p.fall_m_s * 3.281)))
    }
    pub fn report_terminal(&self, element: i32, parquet: bool) {
        if !parquet && self.pack.swe() > 0. {
            eprintln!("channel_element={element} snow_water_m={}", self.pack.swe());
        }
        if self.pack.pending() {
            self.pack.report(&format!("channel_element={element}"));
        }
    }

    // Planning is read-only. Smoothing uses this channel's own prior hour.
    pub fn plan(&self, d: &Day, j: u16) -> Preparation {
        let sky = solar::sunmap(d.rad as f32, j as i32, self.geo);
        let winter = d.tmin <= 0.
            || self.pack.pending()
            || self.pack.depth > 0.
            || self.frost.as_ref().is_some_and(|f| f.frozen());
        Preparation {
            sky,
            winter,
            humidity: None,
            air: None,
        }
    }

    pub fn prepare(
        &mut self,
        d: &Day,
        j: u16,
        first: bool,
        weather: &mut WeatherMemory,
    ) -> Result<ChannelForcing, Box<dyn Error>> {
        let plan = self.plan(d, j);
        let forcing = self.prepare_planned(d, j, first, plan)?;
        weather.include(&forcing);
        Ok(forcing)
    }

    pub fn prepare_planned(
        &mut self,
        d: &Day,
        j: u16,
        first: bool,
        plan: Preparation,
    ) -> Result<ChannelForcing, Box<dyn Error>> {
        let ridge_fraction =
            (self.surface.rill_spacing_m - self.surface.rill_width_m) / self.surface.rill_spacing_m;
        (self.surface.interrill_cover, self.surface.rill_cover) =
            self.cover_state.advance(&mut self.plant, ridge_fraction);
        self.surface.canopy_height_m = self.plant.height;
        let Preparation {
            sky,
            winter,
            humidity,
            air,
        } = plan;
        let input = winter.then(|| {
            let mut input = self.pack.receive(d, j.into(), None);
            input.humidity = humidity;
            input.air = air;
            input
        });
        let precip_mm = input
            .as_ref()
            .map_or(d.prcp * 1000., |i| f64::from(i.precip_mm));
        let rain = (precip_mm / 1000.) as f32;
        let mut released_rain = false;
        let (avks, sm) = self.column.hydraulic();
        let top = &self.column.layers[0];
        let sealing =
            super::soil::sealing(top, self.cec, self.kinetic_energy, self.surface.roughness_m);
        let ks = if let Some(f) = &self.frost {
            let cover = ridge_fraction * self.surface.interrill_cover
                + (1. - ridge_fraction) * self.surface.rill_cover;
            let warm_precip = if d.tmax + d.tmin > 0. { rain } else { 0. };
            f.conductivity(
                &mut self.column,
                sealing,
                cover,
                warm_precip,
                1.,
                f.cropland_floor(0., 0.),
            )
        } else {
            avks * sealing
        };
        let perc = self
            .column
            .storm_percolation(self.frost.as_ref().is_some_and(|f| f.has_frost_front()));
        let trace = self.trace.frost;
        if trace && let Some(f) = &self.frost {
            let (depth, ice, _) = f.observation();
            eprintln!(
                "INFPAR {} {j} {depth} {ice} {} {ks} {sm} {} {}",
                d.year, self.previous_ks, self.column.layers[0].st, self.column.layers[1].st
            );
        }
        self.previous_ks = ks;
        let mut peak_fraction = if d.ip <= 1. { 1. } else { d.timep as f32 };
        let mut winter_input = false;
        let (liquid, dur, shape) = if let Some(input) = input {
            if let Some(f) = &mut self.frost {
                f.ingress(&self.column);
            }
            let residue_depth = self.cover_state.thermal_depth(ridge_fraction);
            let release = self.pack.step(
                d,
                j as i32,
                sky,
                self.geo.radlat,
                0.,
                &self.snow,
                input,
                trace,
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
                            0.,
                            residue_depth,
                            s,
                            rho,
                        );
                    }
                },
            )?;
            if let Some(f) = &mut self.frost {
                f.finish(&mut self.column);
            }
            winter_input = !release.bare_rain;
            released_rain = release.released_rain;
            if release.bare_rain {
                (
                    rain,
                    d.stmdur as f32,
                    forest_event_shape(rain, d.stmdur as f32, d.timep as f32, d.ip as f32)?,
                )
            } else {
                let hourly = release.hourly;
                // DISAG retains the reported peak fraction. Its fitted
                // event compresses wet hours to day start, so feed GRNA
                // the actual hourly releases, including intervening gaps.
                let (_, peak) = event::melt_event(&hourly)?;
                let shape = hourly
                    .iter()
                    .enumerate()
                    .map(|(i, depth)| ((i + 1) as f32 * 3600., *depth / 3600.))
                    .collect();
                peak_fraction = peak;
                (
                    hourly.iter().sum(),
                    hourly.iter().filter(|&&v| v > 0.).count() as f32 * 3600.,
                    shape,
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
        Ok(ChannelForcing {
            precip_mm,
            released_rain,
            winter_input,
            peak_fraction,
            liquid,
            dur,
            shape,
            ks,
            sm,
            perc,
            radpot_ly: sky.radpot_ly,
        })
    }

    pub fn step(
        &mut self,
        d: &Day,
        j: u16,
        forcing: ChannelForcing,
        admitted_base_m3: f32,
        runon: f32,
        upstream_duration: f32,
        subrunon_m3: f32,
        upstream_length_m: f32,
        weather: &mut WeatherMemory,
    ) -> Result<WaterFlux, Box<dyn Error>> {
        let routing = weather.routing(&forcing, admitted_base_m3);
        self.step_planned(
            d,
            j,
            forcing,
            routing,
            runon,
            upstream_duration,
            subrunon_m3,
            upstream_length_m,
        )
    }

    pub fn step_planned(
        &mut self,
        d: &Day,
        j: u16,
        forcing: ChannelForcing,
        weather: RoutingWeather,
        runon: f32,
        upstream_duration: f32,
        subrunon_m3: f32,
        upstream_length_m: f32,
    ) -> Result<WaterFlux, Box<dyn Error>> {
        self.step_on_grid(
            d,
            j,
            forcing,
            weather,
            runon,
            upstream_duration,
            subrunon_m3,
            upstream_length_m,
            &[f64::from(runon) / INTERVALS as f64; INTERVALS],
            &[f64::from(subrunon_m3) / 24.; 24],
        )
    }

    pub fn step_on_grid(
        &mut self,
        d: &Day,
        j: u16,
        forcing: ChannelForcing,
        weather: RoutingWeather,
        runon: f32,
        upstream_duration: f32,
        subrunon_m3: f32,
        upstream_length_m: f32,
        arrivals: &[f64; INTERVALS],
        subsurface: &[f64; 24],
    ) -> Result<WaterFlux, Box<dyn Error>> {
        let mut incoming_duration = upstream_duration.max(weather.previous_duration);
        if incoming_duration <= 0. && runon > 0. {
            incoming_duration = 86400.;
        }
        let ChannelForcing {
            precip_mm,
            liquid,
            dur,
            shape,
            ks,
            sm,
            perc,
            radpot_ly,
            ..
        } = forcing;
        let trace = self.trace.frost;
        // A dry reach receiving water has the same intake law even at zero
        // local spring flow. Preserve the historical bypass only on v1.
        let run_wshirs = weather.run_wshirs || (self.receiver.is_some() && runon > 0.);
        if run_wshirs && liquid > 0. && d.tmin >= 0. {
            super::soil::accumulate_rain_energy(&mut self.kinetic_energy, &shape);
        }
        let depression = (0.112 * self.surface.roughness_m
            + 3.1 * self.surface.roughness_m.powi(2)
            - 1.2 * self.surface.roughness_m * self.slope)
            .max(0.);
        // WSHCQI extends the longest contributing channel flow path.
        let mut effective_length_m = self.length + upstream_length_m;
        let mut local = 0.;
        let mut excess_grid = [0.; INTERVALS];
        let mut rainfall = [0.; INTERVALS];
        let mut last = 0.;
        for &(end, rate) in &shape {
            allocate(
                &mut rainfall,
                last,
                end,
                f64::from(rate) * f64::from(end - last),
            );
            last = end;
        }
        let mut potential = 0.;
        let mut support = 86400.;
        if run_wshirs && liquid > 0. && shape.iter().any(|r| r.1 > ks) {
            let storage = infiltration_storage(&self.column);
            let (rows, excess, runoff) = event::solve_plane_with_runon(
                &shape,
                dur,
                ks,
                sm,
                storage,
                perc,
                0.,
                depression,
                effective_length_m,
                event::alpha(&self.surface),
                runon / self.area,
                self.trace.recession,
            )?;
            local = excess * self.area;
            if local > 0. {
                for pair in rows.windows(2) {
                    allocate(
                        &mut excess_grid,
                        pair[0].time,
                        pair[1].time,
                        f64::from((pair[1].excess - pair[0].excess).max(0.)),
                    );
                }
                potential = (local + runon - runoff * self.area).max(0.);
                support = dur.max(incoming_duration);
            }
        }
        if run_wshirs && local == 0. && runon > 0. {
            let td = incoming_duration;
            if self.trace.recession {
                eprintln!("TRNLOS {} {j} {ks} {sm} {td} {runon} {liquid}", d.year);
            }
            let t = td * ks / sm;
            let pot =
                (sm * (t + (2. * t).sqrt() - 0.02987 * t.powf(0.7913)) + depression) * self.area;
            let available = runon + liquid * self.area;
            if available < pot {
                // TRNLOS case 4. Only the wetted part of this channel
                // contributes effective length to the downstream reach.
                effective_length_m = self.length * available / pot;
            }
            potential = (pot - liquid * self.area).max(0.);
            support = td;
            // If TRNLOS cannot absorb local rain, put the surplus on its
            // actual rainfall clock. It is not a negative withdrawal.
            local = (liquid * self.area - pot).max(0.);
            if local > 0. {
                excess_grid = rainfall;
            }
        }
        // WATBAL_HOURLY adds drainage from upstream channel soil columns
        // to infiltration on the receiving channel.
        if self.trace.recession && subrunon_m3 > 0. {
            eprintln!(
                "SUBRIN {} {j} length_m={} volume_m3={subrunon_m3} depth_mm={}",
                d.year,
                self.length,
                subrunon_m3 / self.area * 1000.
            );
        }
        // Integrate potential over the active duration. Unused capacity
        // on a dry step cannot remove water from a later interval.
        let area = f64::from(self.area);
        let mut exchange_m3 = Box::new([0.; INTERVALS]);
        let mut drainage_m3 = [0.; 24];
        let mut withdrawals = [0.; INTERVALS];
        let mut taken = 0.;
        let mut returned = 0.;
        let mut remaining = f64::from(potential);
        let limit = if support > 0. {
            remaining * STEP / f64::from(support)
        } else {
            0.
        };
        let rain = rainfall.iter().sum::<f64>();
        let excess = excess_grid.iter().sum::<f64>();
        let mut lateral_depth = 0.;
        let (mut ep, mut es, mut deep) = (0., 0., 0.);
        for h in 1..=24 {
            let mut fin = subsurface[h - 1] / area;
            for i in (h - 1) * PER_HOUR..h * PER_HOUR {
                let storm = if excess > 0. {
                    f64::from(local) * excess_grid[i] / excess
                } else {
                    0.
                };
                let input = if rain > 0. {
                    f64::from(liquid) * rainfall[i] / rain
                } else {
                    f64::from(liquid) / INTERVALS as f64
                };
                let available = arrivals[i] + storm;
                // WSHIRS off admits runon to the column on arrival. Only
                // WATBAL return can then re-enter surface routing.
                let actual = if run_wshirs {
                    available.min(limit).min(remaining)
                } else {
                    available
                };
                if run_wshirs {
                    remaining -= actual;
                }
                withdrawals[i] = actual;
                taken += actual;
                // Preserve exact exhaustion. Subtracting the storm back
                // out of the rounded sum can overdraw a small tributary.
                exchange_m3[i] = if actual == available {
                    -arrivals[i]
                } else {
                    storm - actual
                };
                fin += input - exchange_m3[i] / area;
            }
            let fin = fin as f32;
            deep += self
                .column
                .percolate_with_bed(fin, self.receiver.as_mut())
                .map_err(|e| format!("{} day {j} channel hour {h}: {e}", d.year))?;
            if h == 24 {
                (ep, es) = super::uptake::evaporation(
                    &self.plant,
                    d,
                    self.elev,
                    radpot_ly,
                    self.kcb,
                    self.rawp,
                    0.,
                    &mut self.column.layers,
                );
            }
            let (lateral, overflow, _) =
                self.column.drain_hourly(fin, self.slope, self.length, None);
            lateral_depth += lateral;
            drainage_m3[h - 1] = f64::from(lateral) * area;
            let back = f64::from(overflow) * area;
            returned += back;
            // Saturation limits the amount the column can accept. Fill
            // it in arrival order. Excess stays in its supplying interval.
            // Spread any additional soil release over the source hour.
            let mut rejected = back;
            for i in ((h - 1) * PER_HOUR..h * PER_HOUR).rev() {
                let bypass = withdrawals[i].min(rejected);
                exchange_m3[i] += bypass;
                rejected -= bypass;
            }
            if rejected > 0. {
                for v in &mut exchange_m3[(h - 1) * PER_HOUR..h * PER_HOUR] {
                    *v += rejected / PER_HOUR as f64;
                }
            }
        }
        if trace && let Some(f) = &self.frost {
            let (_, _, ice) = f.observation();
            eprintln!("END {} {j} {}", d.year, ice * 1000.);
        }
        self.intake = taken;
        self.returned = returned;
        self.soil_supply = f64::from(liquid) * area;
        self.soil_et = (f64::from(ep) + f64::from(es)) * area;
        let routed = arrivals
            .iter()
            .zip(exchange_m3.iter())
            .map(|(a, b)| a + b)
            .sum::<f64>() as f32;
        let mut water_duration = incoming_duration.max(weather.local_duration);
        if water_duration <= 0. && routed > 0. {
            water_duration = 86400.;
        }
        Ok(WaterFlux {
            precip_mm,
            liquid,
            routed,
            ks,
            sm,
            ep,
            es,
            deep,
            runon,
            subrunon_m3,
            effective_length_m,
            local_m3: local,
            loss_m3: (taken - returned) as f32,
            exchange_m3,
            unmet_m3: remaining,
            drainage_m3,
            duration_s: water_duration,
            subsurface_m3: lateral_depth * self.area,
        })
    }
}

// WSHIRS calls GRNA with the receiving channel's soil, even when an upstream
// reach contributes to the effective routing length.
fn infiltration_storage(column: &Column) -> f32 {
    column
        .layers
        .iter()
        .take(2)
        .map(|layer| (layer.ul - layer.st - layer.ice).max(0.))
        .sum()
}

#[cfg(test)]
mod tests {
    use super::*;

    include!("groundwater_tests.rs");

    fn channel_fixture() -> (Water, Day) {
        use openwepp_climate_runtime_adapter::{
            SharedClimateDailyForcing, build_forest_climate_runtime_request,
        };
        use openwepp_input_contract::parsers::climate;
        let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("tests/fixtures/channel-runon");
        let cli = climate::parse_climate_file(
            dir.join("channel.cli"),
            climate::ParserMode::Compatibility(Default::default()),
        )
        .unwrap();
        let mut forcing = build_forest_climate_runtime_request(&cli).unwrap();
        let SharedClimateDailyForcing::NoBreakpoint(d) = &mut forcing.daily_forcing[0] else {
            panic!("expected daily weather");
        };
        let water = Water::new(
            &dir,
            0,
            "channel.sol",
            "channel.man",
            30.,
            1.2,
            0.1,
            101.1998,
            40.27,
            2554.,
            &cli.monthly,
        )
        .unwrap();
        (water, d.clone())
    }

    #[test]
    fn channel_partitions_a_wet_winter_hour_with_the_selected_rule() {
        let (mut w, mut d) = channel_fixture();
        w.snow = crate::runfile::snow(None).unwrap();
        w.pack = Snow::initial(0., &w.snow);
        d.prcp = 0.01;
        d.stmdur = 3600.;
        d.tmin = -1.;
        d.tmax = -1.;
        d.tdpt = -1.;
        let plan = w.plan(&d, 1);
        let forcing = w.prepare_planned(&d, 1, true, plan).unwrap();
        assert!(forcing.winter_input && !forcing.released_rain);
        // Rain refreezes before subsequent melt. Winter release can therefore
        // be positive without a liquid precipitation pulse at arrival.
        assert!(forcing.liquid > 0. && w.pack.swe() > 0.);
        assert!((w.pack.swe() + forcing.liquid - 0.01).abs() < 24. * f32::EPSILON * 0.01);
    }

    #[test]
    fn winter_plans_keep_small_releases_and_local_histories_in_either_order() {
        let simulate = |reverse: bool| {
            let (a, mut d) = channel_fixture();
            let (b, _) = channel_fixture();
            let mut water = [a, b];
            water[0].snow.rst = -1.;
            water[1].snow.rst = 0.;
            water[1].pack.depth = 0.02;
            water[1].pack.density = 100.;
            let mut weather = WeatherMemory::default();
            let mut observations = [Vec::new(), Vec::new()];
            for j in [24, 25, 26] {
                weather.start_day();
                d.prcp = if j == 24 { 0.00016 } else { 0. };
                d.stmdur = if j == 24 { 14400. } else { 0. };
                d.tmin = if j == 26 { 0. } else { -0.5 };
                d.tmax = if j == 26 { 14. } else { d.tmin };
                let mut plans = water.each_ref().map(|w| Some(w.plan(&d, j)));
                for i in if reverse { [1, 0] } else { [0, 1] } {
                    let w = &mut water[i];
                    let f = w
                        .prepare_planned(&d, j, j == 24, plans[i].take().unwrap())
                        .unwrap();
                    weather.include(&f);
                    if j < 26 {
                        assert!((f.precip_mm - 0.08).abs() < f64::from(f32::EPSILON) * 0.08);
                        assert_eq!(f.liquid > 0., i == 0);
                        assert_eq!(w.pack.pending(), j == 24);
                    }
                    observations[i].push((f.liquid, w.pack.swe(), w.pack.previous_temp));
                }
                if j < 26 {
                    assert!(weather.run_wshirs(0.));
                }
            }
            observations
        };
        assert_eq!(simulate(false), simulate(true));
    }

    #[test]
    fn winter_channel_reversal() {
        for opening in [0., 0.02] {
            for temps in [[-0.5, -2.], [-2., -0.5]] {
                let (mut water, mut d) = channel_fixture();
                water.pack.depth = opening;
                water.pack.density = 100.;
                water.snow.rst = -1.;
                let mut weather = WeatherMemory::default();
                for (i, temp) in temps.into_iter().enumerate() {
                    d.day = (24 + i) as _;
                    d.mon = 1;
                    d.year = 1;
                    d.tmin = temp;
                    d.tmax = temp;
                    d.tdpt = temp;
                    d.vwind = 0.;
                    d.rad = 0.;
                    d.prcp = if i == 0 { 0.003 } else { 0. };
                    d.stmdur = if i == 0 { 10800. } else { 0. };
                    d.ip = if i == 0 { 1. } else { 0. };
                    d.timep = if i == 0 { 0.5 } else { 0. };
                    let initial = water.pack.swe();
                    let f = water
                        .prepare(&d, 24 + i as u16, i == 0, &mut weather)
                        .unwrap();
                    let arrival = if i == 0 { 0.002 } else { 0.001 };
                    let expected = if temp > -1. { arrival } else { 0. };
                    assert!((f.liquid - expected).abs() < 24. * f32::EPSILON * arrival);
                    assert!(
                        (initial + arrival - f.liquid - water.pack.swe()).abs()
                            < 96. * f32::EPSILON * (initial + arrival)
                    );
                    if i == 0 && expected > 0. {
                        assert_eq!(f.shape.len(), 24);
                        assert!(f.shape[..22].iter().all(|v| v.1 == 0.));
                        assert!(f.shape[22..].iter().all(|v| v.1 > 0.));
                    }
                    assert_eq!(weather.run_wshirs(0.), expected > 0.);
                    weather.start_day();
                }
            }
        }
    }

    #[test]
    fn rain_and_snow_are_partitioned_before_combining_channel_flags() {
        for rain_first in [false, true] {
            let (mut a, mut d) = channel_fixture();
            let (mut b, _) = channel_fixture();
            d.tmin = 0.;
            d.tmax = 0.;
            d.vwind = 0.;
            d.rad = 0.;
            d.prcp = 0.012;
            d.stmdur = 4. * 3600.;
            d.ip = 3.;
            d.timep = 0.5;
            let mut weather = WeatherMemory::default();
            let (rain, snow) = if rain_first {
                (&mut a, &mut b)
            } else {
                (&mut b, &mut a)
            };
            rain.snow.rst = -0.01;
            snow.snow.rst = 0.;
            let pa = a.plan(&d, 1);
            let pb = b.plan(&d, 1);
            let fa = a.prepare_planned(&d, 1, true, pa).unwrap();
            let fb = b.prepare_planned(&d, 1, true, pb).unwrap();
            let (rain, snow, pack) = if rain_first {
                (&fa, &fb, &b.pack)
            } else {
                (&fb, &fa, &a.pack)
            };
            weather.include(snow);
            assert!(!weather.run_wshirs(0.));
            assert_eq!(snow.liquid, 0.);
            let p = d.prcp as f32;
            assert!((pack.swe() - p).abs() <= 24. * f32::EPSILON * p);
            weather.include(rain);
            assert!(weather.run_wshirs(0.));
            assert_eq!(rain.liquid, p);
            assert_eq!(
                rain.shape,
                forest_event_shape(p, d.stmdur as f32, 0.5, 3.).unwrap()
            );
        }
    }

    #[test]
    fn bare_channels_do_not_override_the_middle_channels_melt() {
        let (mut first, mut d) = channel_fixture();
        let (mut middle, _) = channel_fixture();
        let (mut last, _) = channel_fixture();
        // Forest three-channel control. 20 mm depth at 100 kg/m³ is 2 mm SWE.
        middle.pack.depth = 0.02;
        middle.pack.density = 100.;
        d.tmin = 10.;
        d.tmax = 10.;
        d.vwind = 2.;
        d.rad = 300.;
        d.tdpt = 8.;
        d.prcp = 0.012;
        d.stmdur = 4. * 3600.;
        d.ip = 3.;
        d.timep = 0.5;
        let mut weather = WeatherMemory::default();
        for (water, expected) in [
            (&mut first, 0.012),
            (&mut middle, 0.014),
            (&mut last, 0.012),
        ] {
            let forcing = water.prepare(&d, 1, true, &mut weather).unwrap();
            assert!((forcing.liquid - expected).abs() <= 24. * f32::EPSILON * expected);
            assert_eq!(water.pack.swe(), 0.);
        }
        assert!(weather.melt && weather.warm_rain);
    }

    #[test]
    fn planned_winter_temperature_matches_snow_through_the_last_hour() {
        let (mut water, mut d) = channel_fixture();
        d.tmin = 0.;
        for (index, high) in [1_f32.next_down(), 1., 1_f32.next_up(), 12.]
            .into_iter()
            .enumerate()
        {
            d.tmax = high.into();
            let plan = water.plan(&d, 1);
            assert!(plan.winter);
            let expected = if high <= 1. {
                high / 2.
            } else {
                solar::hrtmp(24, plan.sky.halfdy, high, 0.)
            };
            water.prepare_planned(&d, 1, index == 0, plan).unwrap();
            assert_eq!(water.pack.previous_temp, expected);
        }
    }

    #[test]
    fn stored_channel_water_returns_across_the_hour() {
        let (mut water, ref d) = channel_fixture();
        let mut weather = WeatherMemory::default();
        let day = water.prepare(d, 1, true, &mut weather).unwrap();
        for layer in &mut water.column.layers {
            layer.st = layer.ul;
        }
        water.column.layers[0].st += 0.01;
        let flux = water
            .step(d, 1, day, 0., 0., 0., 0., 0., &mut weather)
            .unwrap();
        let hour = &flux.exchange_m3[..PER_HOUR];
        assert!(hour[0] > 0.);
        assert!(hour.iter().all(|x| *x == hour[0]));
        assert!(
            (flux.exchange_m3.iter().sum::<f64>() - water.returned).abs()
                <= 32. * f64::EPSILON * water.returned
        );
    }

    #[test]
    fn dry_upstream_flow_reaches_hourly_balance_before_surface_return() {
        // Grand Lake 2020/001, element 357.
        let (mut water, ref d) = channel_fixture();
        let mut weather = WeatherMemory::default();
        let day = water.prepare(d, 1, true, &mut weather).unwrap();
        assert_eq!(day.liquid, 0.);
        assert!(!weather.run_wshirs(0.));
        assert!(weather.run_wshirs(0.01));
        let flux = water
            .step(d, 1, day, 0., 3850.2642, 86400., 0., 0., &mut weather)
            .unwrap();
        assert_eq!(flux.local_m3, 0.);
        assert!((flux.loss_m3 - 1.51).abs() < 0.005, "{}", flux.loss_m3);
    }

    #[test]
    fn rain_or_melt_enables_wshirs_until_the_next_day() {
        let mut weather = WeatherMemory::default();
        weather.melt = true;
        assert!(weather.run_wshirs(0.));
        weather.start_day();
        assert!(!weather.run_wshirs(0.));
        weather.warm_rain = true;
        assert!(weather.run_wshirs(0.));
        weather.start_day();
        assert!(!weather.run_wshirs(0.));
    }

    #[test]
    fn channel_storage_limits_match_forest_grna_control() {
        // Forest tests/native/storage_driver.for: 20 mm rain, 4 mm pore
        // space, and 1 mm drainage in 1000 seconds produce 15 mm runoff.
        let profile = soil::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            soil::SoilParserOptions {
                mode: soil::ParserMode::Compatibility,
                ..Default::default()
            },
        )
        .unwrap();
        let mut column = Column::channel(&profile, 0).unwrap();
        assert!(column.layers.len() > 2);
        for layer in &mut column.layers {
            layer.ul = 0.04;
            layer.st = 0.;
            layer.ice = 0.;
            layer.ks = 1e-4;
        }
        column.layers[0].st = 0.035;
        column.layers[0].ice = 0.001;
        column.layers[1].st = 0.04;
        column.layers[2].ks = 1e-6;
        let storage = infiltration_storage(&column);
        for layer in &mut column.layers {
            layer.frost_k = layer.ks;
        }
        for (frozen, vertical, expected_mm) in [
            (false, 0., 15.),
            (true, 7.19169746e-9, 15.992808),
            (true, 0., 16.),
            (false, 0., 15.),
        ] {
            column.layers[2].frost_k = vertical;
            let drainage = column.storm_percolation(frozen);
            for length in [100., 1000.] {
                let (_, excess, _) = event::solve_plane_with_runon(
                    &[(500., 2e-5), (1000., 2e-5)],
                    1000.,
                    1e-4,
                    0.,
                    storage,
                    drainage,
                    0.,
                    0.,
                    length,
                    1.,
                    0.,
                    false,
                )
                .unwrap();
                assert!(
                    (excess * 1000. - expected_mm).abs() < 0.0001,
                    "length {length}, excess {excess}"
                );
            }
        }
    }
    #[test]
    fn late_runon_limits_loss_and_credits_only_the_receiving_soil() {
        for amount in [0.001, 100.] {
            let (mut w, d) = channel_fixture();
            let mut memory = WeatherMemory::default();
            let forcing = w.prepare(&d, 1, true, &mut memory).unwrap();
            let weather = memory.routing(&forcing, amount);
            let mut arrivals = [0.; INTERVALS];
            arrivals[141] = f64::from(amount);
            let soil = |w: &Water| w.column.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
            let opening = soil(&w);
            let f = w
                .step_on_grid(
                    &d, 1, forcing, weather, amount, 1800., 0., 0., &arrivals, &[0.; 24],
                )
                .unwrap();
            assert!(f.unmet_m3 > 0.);
            assert!(f.exchange_m3[..141].iter().all(|v| *v >= 0.));
            assert!(f.exchange_m3[141] < 0. && -f.exchange_m3[141] <= arrivals[141]);
            assert_eq!(f.local_m3, 0.);
            let loss = -f.exchange_m3.iter().sum::<f64>();
            assert!((loss - f64::from(f.loss_m3)).abs() <= loss.abs() * f64::from(f32::EPSILON));
            let observed = (soil(&w) - opening + f64::from(f.deep + f.ep + f.es))
                * f64::from(w.area)
                + f.drainage_m3.iter().sum::<f64>();
            let bound = 24. * f64::from(f32::EPSILON) * opening * f64::from(w.area);
            assert!(
                (observed - loss).abs() <= bound,
                "soil {observed} vs loss {loss}, bound {bound}"
            );
        }
    }
}

//! Hillslope water quality, translated and modified by Roger Lew, December 2026.
//! Based on Ryan P. McGehee's WEPP-WQ Fortran, including earlier work by
//! Reza Savabi and adaptations from SWAT 2012. See NOTICE and docs/attribution.md.
//! SPDX-License-Identifier: AGPL-3.0-only
//!
//! Continuous hillslope coupling. Forest contin.for and patched SRC/chemical.f90.
//! Internal inventories are kg element (or active ingredient) per local hectare.
mod carbon;
mod coupled;
mod input;
mod reaction;
pub(super) mod report;
mod runon;
mod surface;
mod transport;
use super::{Daily, Flow, soil::Layer};
use input::{Config, Event, Params, Site};
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Weather;
use std::{
    fs::File,
    io::{BufWriter, Write},
    path::Path,
};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

pub(super) enum Residue {
    Decay(f32, f32),
    Remove(f32, f32),
    Add(f32),
    Bury(f32, f32),
}
pub(super) struct Host {
    pub crop: String,
    pub root_mm: f64,
    pub biomass: f64,
    pub roots: f64,
    // Root depth (m), total dry mass and the 0–15, 15–30 and 30–60 cm stocks (kg/m²).
    pub terminated_roots: Option<(f32, [f32; 4])>,
    pub grazed: f64,
    pub prior_shoot: f64,
    pub returned_dry: f64,
    pub heat: f64,
    pub lai: f64,
    pub standing: f64,
    pub events: Vec<Residue>,
    pub lateral_map: Option<Box<super::d6::Overlap>>,
    pub flows: Vec<Flow>,
}

#[derive(Default, Copy, Clone)]
struct Pool {
    mobile: f64,
    ammonium: f64,
    fresh: f64,
    active: f64,
    microbial: f64,
    stable: f64,
    sorbed: f64,
    fixed: f64,
}
impl Pool {
    fn values(self) -> [f64; 7] {
        [
            self.mobile,
            self.ammonium,
            self.fresh,
            self.active + self.microbial,
            self.stable,
            self.sorbed,
            self.fixed,
        ]
    }
    fn total(self) -> f64 {
        self.values().iter().sum()
    }
}
#[derive(Default)]
struct Flux {
    layers: Vec<report::Crossings>,
    applied: f64,
    wet: f64,
    dry: f64,
    fixation: f64,
    added: f64,
    removed: f64,
    burial: f64,
    surface_in: f64,
    sediment_in: f64,
    suspended: f64,
    routed: f64,
    pending_dissolved_kg: f64,
    pending_attached_kg: f64,
    lateral_in: f64,
    runoff: f64,
    sediment: f64,
    tile: f64,
    lateral: f64,
    bottom: f64,
    denit: f64,
    volatile: f64,
    decay: f64,
    harvest: f64,
    grazed: f64,
    returned: f64,
    uptake: f64,
    mineral: f64,
    immobilized: f64,
    nitrified: f64,
    sorption: f64,
    wash: f64,
    demand: f64,
    vertical: f64,
    operations: usize,
}
struct Species {
    id: usize,
    soil: Vec<Pool>,
    plant: f64,
    snow: [f64; 2],
    surface: f64,
    stress: f64,
    flux: Flux,
    opening: f64,
}
impl Species {
    fn total(&self) -> f64 {
        self.plant
            + self.surface
            + self.snow.iter().sum::<f64>()
            + self.soil.iter().map(|s| s.total()).sum::<f64>()
    }
    fn balance(&self) -> (f64, f64, f64) {
        let f = &self.flux;
        let closing = self.total() + f.suspended + f.routed;
        let source = f.applied
            + f.wet
            + f.dry
            + f.fixation
            + f.added
            + f.surface_in
            + f.sediment_in
            + f.lateral_in;
        let sink = f.removed
            + f.runoff
            + f.sediment
            + f.lateral
            + f.tile
            + f.bottom
            + f.denit
            + f.volatile
            + f.decay
            + f.harvest
            + f.grazed;
        let residual = self.opening + source - sink - closing;
        let scale = (self.opening + source).max(1.);
        (closing, residual, scale)
    }
    fn write(&self, out: &mut impl Write, key: &str, tiles: bool, timed: bool) -> Result<()> {
        let f = &self.flux;
        let (closing, residual, scale) = self.balance();
        let mut stock = [0.; 7];
        for p in &self.soil {
            for (sum, x) in stock.iter_mut().zip(p.values()) {
                if !x.is_finite() || x < 0. {
                    return Err(format!("{key} invalid pool {x} for species {}", self.id).into());
                }
                *sum += x;
            }
        }
        if !residual.is_finite()
            || residual.abs() > 1e-12 * scale
            || self.plant < 0.
            || self.surface < 0.
        {
            return Err(format!(
                "{key} invalid species {} balance, residual {residual}",
                self.id
            )
            .into());
        }
        write!(out, "{key},{},{}", self.id, f.operations)?;
        for x in [
            self.opening,
            closing,
            f.applied,
            f.wet,
            f.dry,
            f.fixation,
            f.added,
            f.removed,
            f.burial,
            f.surface_in,
            f.sediment_in,
            f.lateral_in,
            f.runoff,
            f.sediment,
            f.lateral,
            f.bottom,
            f.denit + f.volatile,
            f.denit,
            f.volatile,
            f.decay,
            f.harvest,
            f.grazed,
            f.returned,
            f.uptake,
            f.mineral,
            f.immobilized,
            f.nitrified,
            f.sorption,
            f.wash,
            f.demand,
            f.vertical,
            self.plant,
            self.surface,
            self.snow.iter().sum(),
            self.stress,
            residual,
            residual / scale,
        ]
        .into_iter()
        .chain(stock)
        {
            if !x.is_finite() {
                return Err(format!("{key} nonfinite chemistry").into());
            }
            write!(out, ",{x:.16e}")?;
        }
        if tiles {
            write!(out, ",{:.16e}", f.tile)?;
        }
        if timed {
            for x in [
                f.suspended,
                f.routed,
                f.pending_dissolved_kg,
                f.pending_attached_kg,
            ] {
                if !x.is_finite() || x < 0. {
                    return Err(format!("{key} invalid routed mass {x}").into());
                }
                write!(out, ",{x:.16e}")?;
            }
        }
        writeln!(out)?;
        Ok(())
    }
}
struct State {
    runon: Vec<runon::Runon>,
    species: Vec<Species>,
    area: f64,
    albedo: f64,
    temp: Vec<f64>,
    residue: Vec<f64>,
    carbon: Vec<carbon::Layer>,
    litter: Option<surface::Litter>,
    last_biomass: f64,
    last_roots: f64,
    last_depth: f64,
}
pub(super) struct Simulation {
    tiles: bool,
    timed: bool,
    config: Config,
    sites: Vec<State>,
    annual: f64,
    january: f64,
    out: BufWriter<File>,
    profiles: Option<BufWriter<File>>,
    carbon_out: Option<BufWriter<File>>,
    surface_out: Option<BufWriter<File>>,
    routing: transport::Routing,
}
impl Simulation {
    pub fn open(
        dir: &Path,
        options: Option<&crate::runfile::WaterQuality>,
        tiles: bool,
        timed: bool,
        first: i32,
        years: usize,
        count: usize,
        annual: f64,
        january: f64,
    ) -> Result<Option<Self>> {
        let Some(options) = options else {
            return Ok(None);
        };
        let path = dir.join(&options.config);
        let config = Config::load(&path, first, years, count)
            .and_then(|config| {
                config.outputs.validate(&config, timed, tiles)?;
                Ok(config)
            })
            .map_err(|e| format!("{}: {e}", path.display()))?;
        if options.surface.is_some() && config.reaction.surface.is_none() {
            return Err("water_quality.surface requires [denitrification.surface]".into());
        }
        if options.carbon.is_some() && config.reaction.model != "coupled" {
            return Err("water_quality.carbon requires the coupled model".into());
        }
        let file = options
            .budget
            .as_ref()
            .map(|name| dir.join(name))
            .unwrap_or_else(|| path.with_extension("wq.csv"));
        let surface_out = if let Some(name) = &options.surface {
            let file = dir.join(name);
            let mut writer = BufWriter::new(
                File::create_new(&file)
                    .map_err(|e| format!("create WQ surface {}: {e}", file.display()))?,
            );
            writeln!(writer, "{}", surface::HEADER)?;
            Some(writer)
        } else {
            None
        };
        let carbon_out = if let Some(name) = &options.carbon {
            let file = dir.join(name);
            let mut writer = BufWriter::new(
                File::create_new(&file)
                    .map_err(|e| format!("create WQ carbon {}: {e}", file.display()))?,
            );
            writeln!(writer, "{}", carbon::HEADER)?;
            Some(writer)
        } else {
            None
        };
        let profiles = if let Some(name) = &options.layers {
            let file = dir.join(name);
            let mut writer = BufWriter::new(
                File::create_new(&file)
                    .map_err(|e| format!("create WQ layers {}: {e}", file.display()))?,
            );
            writeln!(
                writer,
                "year,month,day,julian_day,ofe,layer,bottom_mm,temp_c,species,mobile,ammonium,fresh,active_organic,stable_organic,sorbed,fixed{}",
                if config.reaction.model == "coupled" {
                    ",microbial_n"
                } else {
                    ""
                }
            )?;
            Some(writer)
        } else {
            None
        };
        let mut out = BufWriter::new(
            File::create_new(&file)
                .map_err(|e| format!("create WQ ledger {}: {e}", file.display()))?,
        );
        eprintln!(
            "WEPP-WQ {} daily kg/ha ledger {}",
            config.reaction.model,
            file.display()
        );
        writeln!(
            out,
            "year,month,day,julian_day,ofe,area_ha,outlet,top_temp_c,biomass_kg_ha,root_mm,species,operations,opening,closing,applied,wet,dry,fixation,residue_added,residue_removed,burial,surface_in,sediment_in,lateral_in,runoff,sediment,lateral_out,bottom,gas,denitrification,volatilization,decay,harvest,grazed,returned,uptake,mineralized,immobilized,nitrified,sorption,washoff,demand,vertical,plant,surface,snow,stress,residual,scaled_residual,mobile,ammonium,fresh,active_organic,stable_organic,sorbed,fixed{}{}",
            if tiles { ",tile" } else { "" },
            if timed {
                ",suspended,routed_dissolved,pending_dissolved_kg,pending_attached_kg"
            } else {
                ""
            }
        )?;
        Ok(Some(Self {
            tiles,
            timed,
            config,
            sites: vec![],
            annual,
            january,
            out,
            profiles,
            carbon_out,
            surface_out,
            routing: Default::default(),
        }))
    }
    pub fn finish(mut self) -> Result<()> {
        if let Some(w) = self.profiles.as_mut() {
            w.flush()?;
        }
        if let Some(w) = self.surface_out.as_mut() {
            w.flush()?;
        }
        if let Some(w) = self.carbon_out.as_mut() {
            w.flush()?;
        }
        Ok(self.out.flush()?)
    }
    pub fn stress(&self, i: usize) -> f32 {
        self.sites[i].species[..2]
            .iter()
            .map(|s| s.stress as f32)
            .fold(1., f32::min)
    }
    #[allow(clippy::too_many_arguments)]
    pub fn add<'a>(
        &mut self,
        layers: &[Layer],
        buried: f32,
        surface: f32,
        area: f64,
        albedo: f64,
        cells: usize,
        crops: impl Iterator<Item = &'a str>,
    ) -> Result<()> {
        let i = self.sites.len();
        let site = &self.config.sites[i];
        if layers.len() != site.fractions.len() || !area.is_finite() || area <= 0. {
            return Err(format!(
                "OFE {} requires {} chemistry layers and positive area",
                i + 1,
                layers.len()
            )
            .into());
        }
        for crop in crops {
            if !self.config.crops.contains_key(crop)
                && !self
                    .config
                    .crops
                    .contains_key(&crop.chars().take(8).collect::<String>())
            {
                return Err(format!("unmapped WQ crop {crop} on OFE {}", i + 1).into());
            }
        }
        let residue: Vec<_> = site
            .fractions
            .iter()
            .map(|v| v * buried as f64 * 10000.)
            .collect();
        let mut species = vec![];
        let init = &site.soil.initial;
        let p = &site.soil.parameters;
        let pai = p.get("pai", 0.1);
        for id in [1, 2]
            .into_iter()
            .chain(self.config.pesticides.keys().map(|k| k + 2))
        {
            let pest = site.soil.pesticide.iter().find(|x| x.id + 2 == id);
            let mut depth = 0.;
            let mut soil = vec![];
            let ratio = match id {
                1 => 0.0015,
                2 => 0.0003,
                _ => 0.,
            };
            for (j, l) in layers.iter().enumerate() {
                depth += l.dz as f64;
                let ppm = soil_mass(l) / 1e6;
                let value = |a: &Option<Vec<f64>>, default: f64| {
                    a.as_ref()
                        .map(|v| v[j])
                        .filter(|&v| v >= 0.)
                        .map_or(default, |v| v * ppm)
                };
                let n = value(&init.organic_n, soil_mass(l) * carbon(l) / 1400.);
                let mut pool = Pool::default();
                match id {
                    1 | 2 => {
                        let org = if id == 1 {
                            pool.mobile = value(&init.nitrate_n, 7. * (-depth).exp() * ppm);
                            pool.ammonium = value(&init.ammonium_n, 0.);
                            n
                        } else {
                            pool.mobile = value(&init.labile_p, 25. * ppm);
                            pool.sorbed = pool.mobile * (1. - pai) / pai;
                            pool.fixed = 4. * pool.sorbed;
                            value(&init.organic_p, n * (1. - p.rtn) / 8.)
                        };
                        pool.active = org * p.rtn;
                        pool.stable = org - pool.active;
                        pool.fresh = residue[j] * ratio;
                    }
                    _ => pool.mobile = pest.map_or(0., |x| x.soil_kg_ha[j]),
                }
                soil.push(pool);
            }
            species.push(Species {
                id,
                soil,
                plant: pest.map_or(0., |x| x.foliage_kg_ha),
                surface: surface as f64 * 10000. * ratio,
                stress: 1.,
                snow: [0.; 2],
                flux: Flux::default(),
                opening: 0.,
            });
        }
        let litter = self.config.reaction.surface.map(|composition| {
            let litter = surface::Litter::new(
                composition,
                self.config.reaction.coupled.unwrap_or_default(),
                surface as f64 * 10000.,
            );
            species[0].surface = litter.n();
            litter
        });
        self.sites.push(State {
            runon: vec![runon::Runon::new(cells); species.len()],
            litter,
            species,
            area,
            albedo,
            temp: vec![self.january; layers.len()],
            carbon: if self.carbon_out.is_some() {
                let cn = self
                    .config
                    .reaction
                    .coupled
                    .unwrap_or_default()
                    .microbial_cn;
                residue
                    .iter()
                    .map(|&dry| carbon::Layer::new(dry, cn))
                    .collect()
            } else {
                Vec::new()
            },
            residue,
            last_biomass: 0.,
            last_roots: 0.,
            last_depth: 0.,
        });
        Ok(())
    }
    pub fn advance(
        &mut self,
        i: usize,
        year: usize,
        julian: i32,
        d: &Weather,
        day: &Daily,
        sediment: f64,
        timed: Option<transport::Timed<'_>>,
    ) -> Result<()> {
        let outlet = i + 1 == self.sites.len();
        let state = &mut self.sites[i];
        let host = day.chemistry.as_ref().unwrap();
        let site = &self.config.sites[i];
        let crop =
            self.config.crops.get(&host.crop).unwrap_or_else(|| {
                &self.config.crops[&host.crop.chars().take(8).collect::<String>()]
            });
        for s in &mut state.species {
            s.opening = s.total();
            let mut layers = std::mem::take(&mut s.flux.layers);
            if self.config.outputs.soil_layers {
                layers.clear();
                layers.resize(s.soil.len(), report::Crossings::default());
            }
            s.flux = Flux {
                layers,
                ..Flux::default()
            };
            s.stress = 1.;
        }
        state.temperature(&day.layers, host, d, self.annual);
        state.crop(
            day,
            host,
            crop,
            site,
            self.config.reaction.model == "coupled",
        );
        if let Some(litter) = &mut state.litter {
            let key = format!(
                "{},{},{},{julian},{},{}",
                d.year,
                d.mon,
                d.day,
                i + 1,
                state.area
            );
            litter.finish(&key, self.surface_out.as_mut())?;
        }
        if let Some(events) = site.events.get(&(d.year, d.mon, d.day)) {
            for e in events {
                state.apply(e, &self.config, site, host.lai)
            }
        }
        state.react(
            &day.layers,
            site,
            &self.config,
            crop.residue_decay,
            self.config.air[year - 1],
            day,
        );
        if let Some(out) = self.carbon_out.as_mut() {
            for (j, c) in state.carbon.iter_mut().enumerate() {
                let key = format!(
                    "{},{},{},{julian},{},{},{}",
                    d.year,
                    d.mon,
                    d.day,
                    i + 1,
                    j + 1,
                    state.area
                );
                c.finish(
                    out,
                    &key,
                    state.residue[j],
                    state.species[0].soil[j].microbial,
                )?;
            }
        }
        self.routing
            .route(state, site, &self.config, day, sediment, outlet, timed)?;
        let key = format!(
            "{},{},{},{julian},{},{},{},{},{},{}",
            d.year,
            d.mon,
            d.day,
            i + 1,
            state.area,
            outlet as u8,
            state.temp[0],
            host.biomass,
            host.root_mm
        );
        for s in &state.species {
            s.write(&mut self.out, &key, self.tiles, self.timed)?;
            if let Some(w) = self.profiles.as_mut() {
                let mut bottom = 0.;
                for (j, pool) in s.soil.iter().enumerate() {
                    bottom += day.layers[j].dz as f64 * 1000.;
                    write!(
                        w,
                        "{},{},{},{julian},{},{},{bottom},{},{}",
                        d.year,
                        d.mon,
                        d.day,
                        i + 1,
                        j + 1,
                        state.temp[j],
                        s.id
                    )?;
                    for value in pool.values() {
                        write!(w, ",{value:.16e}")?;
                    }
                    if self.config.reaction.model == "coupled" {
                        write!(w, ",{:.16e}", pool.microbial)?;
                    }
                    writeln!(w)?;
                }
            }
        }
        Ok(())
    }
}
impl Params {
    fn get(&self, k: &str, default: f64) -> f64 {
        self.extra.get(k).copied().unwrap_or(default)
    }
}
fn carbon(l: &Layer) -> f64 {
    100. * l.organic as f64 / 1.73
}
fn soil_mass(l: &Layer) -> f64 {
    l.dry_density as f64 * l.dz as f64 * 10000.
}
fn take(pool: &mut f64, request: f64) -> f64 {
    let amount = request.max(0.).min(*pool);
    *pool -= amount;
    amount
}

#[cfg(test)]
fn test_layers() -> Vec<Layer> {
    use openwepp_input_contract::parsers::soil as input;
    let profile = input::parse_soil(
        include_str!("../../../examples/delicate-game/p1.sol"),
        input::SoilParserOptions {
            mode: input::ParserMode::Compatibility,
            ..Default::default()
        },
    )
    .unwrap();
    super::soil::Column::new(&profile, 0, true).unwrap().layers
}

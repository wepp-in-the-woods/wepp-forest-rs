//! Continuous Forest hillslope.
mod annual;
mod audit;
pub mod channel_water;
mod contour;
mod daily_et;
mod erosion;
mod forcing;
mod frost;
mod furrow;
mod hbp;
mod heat_units;
mod hourly;
mod interception;
mod irrigation;
mod parquet;
mod peakflow;
pub use parquet::{run_hillslopes, run_hillslopes_with, run_parquet, run_parquet_with_sources};
mod perennial;
mod plant;
mod portable;
mod precipitation;
pub(crate) use portable::pow as real_pow;
mod rap;
mod soil;
mod solar;
pub mod tile;
mod tillage;
mod wave;
mod winter;
mod wq;
use crate::event;
use openwepp_climate_runtime_adapter::build_forest_climate_runtime_request;
use openwepp_input_contract::parsers::{climate, management::*, pmetpara, slope, soil as input};
use std::{error::Error, fs, io::Write, path::Path};

#[derive(Clone, Copy)]
struct CropPhase<'a> {
    pipe: Option<tile::Pipe>,
    contour: Option<contour::Contour>,
    crop_type: usize,
    crop: &'a PlantCroplandData,
    coefficients: Option<(f32, f32)>,
    branch: &'a YearlyCroplandBranch,
    surface: Option<&'a SurfaceScenario>,
    fallow: bool,
    ridge_sequence: bool,
    heat_units: f32,
    last_day: usize,
}

impl<'a> CropPhase<'a> {
    fn dates(
        self,
    ) -> (
        Option<&'a YearlyAnnualFallowData>,
        Option<&'a YearlyPerennialData>,
    ) {
        match self.branch {
            YearlyCroplandBranch::AnnualOrFallow(a) => (Some(a), None),
            YearlyCroplandBranch::Perennial(p) => (None, Some(p)),
        }
    }

    // Only a rotation of entirely static perennials can skip DECOMP
    // and PTGRP. A zero-growth grass can inherit annual residue and
    // developing roots from an earlier phase on this OFE.
    fn needs_daily_updates(&self) -> bool {
        match self.branch {
            YearlyCroplandBranch::AnnualOrFallow(_) => true,
            YearlyCroplandBranch::Perennial(p) => {
                self.crop.canopy_line[2] != 0.
                    || self.crop.residue_line[0] != 0.
                    || p.jdplt > 0
                    || p.jdstop > 0
                    || matches!(p.mgtopt, 1 | 2)
                    || self.surface.is_some()
            }
        }
    }

    fn last_day_before(self, next: Self) -> usize {
        let end = match self.branch {
            YearlyCroplandBranch::AnnualOrFallow(a) => a.jdharv,
            YearlyCroplandBranch::Perennial(p) => p.jdstop,
        };
        let (planting, harvest) = match next.branch {
            YearlyCroplandBranch::AnnualOrFallow(a) => (a.jdplt, a.jdharv),
            YearlyCroplandBranch::Perennial(p) => {
                (p.jdplt, p.cut_days.first().copied().unwrap_or(p.jdharv))
            }
        };
        annual::switch_day(end, planting, harvest, next.surface)
    }
}

#[derive(Clone, Default)]
struct Transfer {
    audit: audit::Ledger,
    routed: bool,
    arrivals: Vec<wave::Arrival>,
    direct_m2: [f64; 24],
    hourly_volume: [f32; 24],
    hourly_return_volume: [f32; 24],
    sources: Option<Box<crate::pass_day::ForestSources>>,
    surface_volume: f32,
    storm_volume: f32,
    lateral_volume: f32,
    tile_volume: f32,
    recharge_volume: f32,

    length: f32,
    conductivity: f32,
    suction: f32,
    storage: f32,
    percolation: f32,
    depression: f32,
    alpha_integral: f32,
    excess: event::ExcessProfile,
    group_origin: Option<f64>,
    storm_duration: f32,
    melt_length: f32,
    melt_volume: [f32; 24],
}

// Both closures borrow the same OFE in different passes. Keep their inputs
// immutable so persistent updates are visible through the state argument.
struct Plane<'a, Prepare, Route> {
    initial: &'a InitialCroplandData,
    state: PlaneState,
    prepare: Prepare,
    route: Route,
}

impl Transfer {
    // The native outlet retains small flows below the old WSHPAS cutoffs
    // (Forest b96bfced, lines 170 and 260–264).
    // Surface water and sediment leave per metre of outlet
    // width, whereas lateral and accumulated tile are already in m³.
    fn outlet(&self, width: f64, sediment: f64) -> (f32, f32, f64) {
        let volume = self.surface_volume * width as f32;
        let mass = if volume > 0. { sediment * width } else { 0. };
        (volume, self.lateral_volume, mass)
    }
}

// Per-OFE history survives reporting, including the last day of the year.
struct PlaneState {
    event: precipitation::EventState,
    column: soil::Column,
    plant: plant::Plant,
    cover_state: plant::ResidueCover,
    annual_state: annual::Annual,
    perennial: Option<perennial::Perennial>,
    pack: winter::Snow,
    frost: Option<frost::Frost>,
    routing_spacing: f32,
    kinetic_energy: f32,
    soil_management: tillage::SoilState,
    temperatures: perennial::TemperatureHistory,
    prior_irrigation_m: f32,
    ifrost: erosion::ErosionIfrostCarry,
    daily_et: daily_et::DailyEt,
    stored_m: f64,
    rill_width_m: f32,
    top_width_m: f64,
}

// CONTIN finishes WINTER and IRRIG before IRS starts at the divide.
struct PreparedDay<'a> {
    phase: CropPhase<'a>,
    rap_day: Option<rap::Day<'a>>,
    means: (f32, f32),
    mean: f32,
    w: f32,
    residue_events: Vec<wq::Residue>,
    surface: event::Surface,
    contour: Option<contour::Contour>,
    cover: f32,
    sky: solar::SunmapResult,
    ridge_height: f64,
    age: f32,
    erosion_frost: erosion::ErosionFrostRegime,
    ks: f32,
    suction: f32,
    min_perc: f32,
    storm_duration: f32,
    hourly: [f32; 24],
    precip_mm: f32,
    winter_trace: f32,
    released_rain: bool,
    natural: f32,
    application: irrigation::Application,
    furrow: furrow::Event,
    weather: forcing::Weather,
}

struct Daily {
    history: Option<hourly::History>,
    flow: Option<Box<hourly::Flow>>,
    ks: f32,
    suction: f32,
    soil_evap: f32,
    residue_evap: f32,
    interception_storage: f32,
    lai: f32,
    canopy_cover: f32,
    live_biomass: f32,
    dead_biomass: f32,
    irrigation: f32,
    tailwater: f32,
    furrow_return: f32,
    nozzle_energy: f32,
    chemistry: Option<wq::Host>,
    contour: Option<contour::Contour>,
    harvest: Option<(usize, &'static str, f32)>,
    erosion_frost: erosion::ErosionFrostRegime,
    surface_frozen: bool,
    frost: Option<frost::PassFrost>,
    layers: Vec<soil::Layer>,
    snow_depth: f32,
    snow_density: f32,
    storm_duration: f32,
    surface: event::Surface,
    post_growth_canopy_height_m: f32,
    rows: Vec<event::Row>,
    top: soil::Layer,
    root: f64,
    dead_root: f64,
    buried_residue: f64,
    canopy: f32,
    age: f64,
    ridge_height: f64,
    effective: f32,
    equivalent_runoff: f32,
    group_forcing: Option<event::PeakForcing>,
    terminating_ponds: Option<bool>,
    duration: f32,
    melt: bool,
    q: f32,
    upstream: f32,
    winter_trace: f32,
    storage_change: f64,
    tile: f32,
    water: [f32; 13],
}

/// Forest INFILE checks HMAX before computing the cutting height fraction.
/// Check the value in the precision consumed by growth and harvest, including
/// crops used only as initial residue or in later rotations.
pub fn read_management(path: &Path) -> Result<ManagementParseOutput, Box<dyn Error>> {
    let management = parse_management_from_path(path, ParseMode::Compatibility)?;
    for (index, scenario) in management.registries.plants.iter().enumerate() {
        if let PlantScenarioData::Cropland(crop) = &scenario.data {
            let height = crop.growth_line[7] as f32;
            if !height.is_finite() || height <= 0. {
                return Err(format!(
                    "{}: crop {} ({}) maximum height HMAX must be finite and positive in metres, got {}",
                    path.display(), index + 1, scenario.meta.name, crop.growth_line[7],
                ).into());
            }
        }
    }
    Ok(management)
}

/// Read the positional input-file block after the output prompts. Output names
/// and extensions are arbitrary in a WEPP deck.
pub fn run(
    path: &Path,
    trace: Option<(usize, i32)>,
    out: &mut impl Write,
) -> Result<(), Box<dyn Error>> {
    use crate::runfile::{CsvView, Hillslope};
    let run = Hillslope::read(path)?;
    let mode = match run.outputs.csv_view {
        CsvView::Daily => Output::Daily,
        CsvView::Element => Output::Element,
        CsvView::Outlet => Output::Outlet,
        CsvView::Boundary => Output::Boundary,
        CsvView::Harvest => Output::Harvest,
    };
    run_loaded(path, &run, trace, mode, out)
}

pub fn write_pass(path: &Path, out: &mut impl Write) -> Result<(), Box<dyn Error>> {
    let run = crate::runfile::Hillslope::read(path)?;
    run_loaded(path, &run, None, pass_mode(&run), out)
}

fn pass_mode(run: &crate::runfile::Hillslope) -> Output {
    let id = run.hillslope_id as u32;
    match run.outputs.pass_layout {
        crate::runfile::PassLayout::Standard => Output::Pass(id),
        crate::runfile::PassLayout::ForestSources => Output::ForestPass(id),
    }
}

#[derive(Clone, Copy, PartialEq)]
pub enum Output {
    Boundary,
    Harvest,
    Pass(u32),
    ForestPass(u32),
    Daily,
    Element,
    Outlet,
}

pub fn run_output(
    path: &Path,
    trace: Option<(usize, i32)>,
    mode: Output,
    out: &mut impl Write,
) -> Result<(), Box<dyn Error>> {
    let run = crate::runfile::Hillslope::read(path)?;
    run_loaded(path, &run, trace, mode, out)
}

fn run_loaded(
    path: &Path,
    run: &crate::runfile::Hillslope,
    trace: Option<(usize, i32)>,
    mode: Output,
    out: &mut impl Write,
) -> Result<(), Box<dyn Error>> {
    if run.inputs.irrigation.is_some() {
        // Depletion and incompatible weather are known only while
        // simulating. Publish a complete irrigation history or an error.
        let mut rows = Vec::new();
        simulate(path, run, trace, mode, &mut rows, None)?;
        out.write_all(&rows)?;
        Ok(())
    } else {
        simulate(path, run, trace, mode, out, None)
    }
}

fn simulate(
    path: &Path,
    run: &crate::runfile::Hillslope,
    trace: Option<(usize, i32)>,
    mode: Output,
    out: &mut impl Write,
    mut reports: Option<&mut parquet::Hill>,
) -> Result<(), Box<dyn Error>> {
    use crate::runfile::{self, Balance, System};
    let dir = path.parent().unwrap_or(Path::new("."));
    let years = run.years as usize;
    let hourly_balance = run.water_balance == Balance::Hourly;
    let i = &run.inputs;
    let spatial_furrow = i
        .irrigation
        .as_ref()
        .is_some_and(|ir| ir.furrow_transport == Some(runfile::FurrowTransport::Spatial));
    if spatial_furrow {
        eprintln!(
            "Experimental spatial furrow transport. Absolute sediment yields are unvalidated."
        );
    }
    let cli = &i.climate;
    let irrigated = i.irrigation.is_some();
    let distributed = match std::env::var_os("WEPP_DISTRIBUTED") {
        None => false,
        Some(v) if v == "1" => true,
        _ => return Err("set WEPP_DISTRIBUTED=1 or unset it".into()),
    };
    // Physical spacing remains a scratch experiment. No run-file change.
    let target_m = None;
    if distributed {
        if !hourly_balance || irrigated {
            return Err(format!(
                "{}: distributed trial requires hourly balance without irrigation",
                path.display()
            )
            .into());
        }
        eprintln!(
            "distributed=upwind strips={} untimed_origin_s=0 deck={}",
            if target_m.is_none() {
                wave::CELLS.to_string()
            } else {
                "physical".into()
            },
            path.display()
        );
    }
    let (fixed, depletion, furrows) = i.irrigation.as_ref().map_or((None, None, false), |s| {
        (
            s.fixed.as_deref(),
            s.depletion.as_deref(),
            s.system == System::Furrow,
        )
    });
    let mut climate = climate::parse_climate_file(
        dir.join(cli),
        climate::ParserMode::Compatibility(Default::default()),
    )?;
    // The parser checks the complete file. CLIGEN records can extend
    // beyond the run, so only build forcing for the requested years.
    let last_year = climate
        .metadata
        .ibyear
        .checked_add(i32::try_from(years)? - 1)
        .ok_or("simulation year overflow")?;
    if let Some(end) = climate.daily_records.iter().position(|day| match day {
        climate::ClimateDailyRecord::NoBreakpoint(d) => d.year > last_year,
        climate::ClimateDailyRecord::Breakpoint(d) => d.year > last_year,
    }) {
        climate.daily_records.truncate(end);
    }
    let forcing = build_forest_climate_runtime_request(&climate)?;
    // A day index is an elapsed calendar day only after checking for gaps.
    let mut expected = (climate.metadata.ibyear, 1, 1);
    for record in &climate.daily_records {
        let date = match record {
            climate::ClimateDailyRecord::NoBreakpoint(d) => (d.year, d.mon, d.day),
            climate::ClimateDailyRecord::Breakpoint(d) => (d.year, d.mon, d.day),
        };
        if date != expected {
            return Err(format!("climate sequence expected {expected:?}, read {date:?}").into());
        }
        let (y, m, day) = date;
        let leap = y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
        let days = [
            31,
            28 + i32::from(leap),
            31,
            30,
            31,
            30,
            31,
            31,
            30,
            31,
            30,
            31,
        ];
        if day < days[(m - 1) as usize] {
            expected.2 += 1;
        } else if m < 12 {
            expected = (y, m + 1, 1);
        } else {
            expected = (y + 1, 1, 1);
        }
    }
    if expected.0 <= last_year {
        return Err("climate ended before requested years".into());
    }
    let slope = slope::parse_slope_file(
        &dir.join(&i.slope),
        slope::SlopeParserOptions::compatibility(),
    )?;
    let profile = input::parse_soil(
        &fs::read_to_string(dir.join(&i.soil))?,
        input::SoilParserOptions {
            mode: input::ParserMode::Compatibility,
            allow_legacy_aliases: true,
            ..Default::default()
        },
    )?;
    let mg = read_management(&dir.join(&i.management))?;
    if mg.topology_count != slope.ofes.len() || profile.ofes.len() != slope.ofes.len() || years == 0
    {
        return Err("management rotation does not cover this hillslope run".into());
    }
    let rap_run = rap::Run::read(
        dir,
        i.rap.as_ref(),
        climate.metadata.ibyear,
        years,
        slope.ofes.len(),
        mg.registries.plants.len(),
    )?;
    let schedule = irrigation::Schedule::read(dir, fixed, depletion, slope.ofes.len(), furrows)?;
    schedule.check_dates(climate.metadata.ibyear, years)?;
    let series = precipitation::Series::new(&climate, &i.rain_events, &schedule)?;
    let mut pm = runfile::pm(dir, i.pmetpara.as_deref())?;
    let snow_params = runfile::snow(i.snow.as_ref())?;
    let frost_params = runfile::frost(dir, i.frost.as_deref())?;
    let config = runfile::groundwater(dir, i.gwcoeff.as_deref())?;
    if let Some(hill) = reports.as_deref_mut() {
        hill.configure(&slope.ofes, climate.daily_records.len(), &config)?;
    }
    let pass_id = match mode {
        Output::Pass(id) | Output::ForestPass(id) => Some(id),
        _ => None,
    };
    let forest_sources = matches!(mode, Output::ForestPass(_));
    let pass_records = pass_id.is_some() || reports.is_some();
    if !run.panel.is_empty() {
        if !pass_records {
            return Err("pollutants require Parquet reports or write-pass".into());
        }
        if !hourly_balance || forest_sources {
            return Err("pollutant passes require paired hourly water and sediment".into());
        }
    }
    let mut writer = hbp::Writer::new(forest_sources, hourly_balance);
    let area = slope
        .ofes
        .iter()
        .map(|p| p.slplen as f32 * p.fwidth as f32)
        .sum::<f32>();
    let mut diam = [0.; 5];
    let slots_for = |index| {
        mg.schedule
            .slots
            .iter()
            .filter(move |slot| slot.ofe_index == index)
            .take(years)
    };
    let tiles = (0..slope.ofes.len()).flat_map(slots_for).flat_map(|slot| &slot.yearly_refs).any(|i| {
        matches!(&mg.registries.yearlies[i - 1].data, YearlyScenarioData::Cropland(y) if y.drset != 0)
    });
    let mut quality = wq::Simulation::open(
        dir,
        run.water_quality.as_ref(),
        tiles,
        distributed
            || furrows
            || (hourly_balance && (climate.mode.breakpoint_enabled || !i.rain_events.is_empty())),
        climate.metadata.ibyear,
        years,
        slope.ofes.len(),
        climate
            .monthly
            .obmaxt
            .iter()
            .chain(&climate.monthly.obmint)
            .sum::<f64>()
            / 24.,
        (climate.monthly.obmaxt[0] + climate.monthly.obmint[0]) as f64 / 2.,
    )?;
    let with_quality = quality.is_some();
    let calibrated = heat_units::calibrated(&mg, years, &climate.monthly)?;
    let mut planes = Vec::with_capacity(slope.ofes.len());
    let elevation = climate.metadata.elev as f32;
    let mut total_length = 0.;
    let mut total_area = 0.;
    let multiple_ofes = slope.ofes.len() > 1;
    for (index, plane) in slope.ofes.iter().enumerate() {
        let length = plane.slplen as f32;
        total_length += length;
        total_area += length * plane.fwidth as f32;
        // PROFIL integrates elevation from the outlet back to the divide.
        let distance = plane.points.last().unwrap().xinput as f32;
        let rise: f32 = plane
            .points
            .windows(2)
            .rev()
            .map(|p| {
                (p[1].xinput as f32 - p[0].xinput as f32)
                    * (p[0].slpinp as f32 + p[1].slpinp as f32)
                    / 2.
            })
            .sum();
        let gradient = rise / distance;
        let gradient = if gradient <= 0. { 0.000001 } else { gradient };
        let geo = solar::geometry(climate.metadata.deglat as f32, gradient, plane.azm as f32);
        let mut column = soil::Column::new(&profile, index, hourly_balance)?;
        let initial = &mg.registries.initials[mg.schedule.ofe_initial_refs[index] - 1].data;
        let InitialScenarioData::Cropland(ini) = initial else {
            return Err("expected cropland initial conditions".into());
        };
        let daily_et = daily_et::DailyEt::new(&column.layers[0], profile.ofes[index].salb as f32);
        let mut pack = winter::Snow::default();
        pack.depth = ini.thaw_line[0] as f32;
        pack.density = 100.; // INIDAT initializes the existing pack separately from fresh snow.
        let albedo = profile.ofes[index].salb as f32;
        let cec = profile.ofes[index].layers[0].cec_meq_100g as f32;
        let kinetic_energy = ini.residue_line[0] as f32 * 15.;
        // SCON enables cropland Ks adjustments when it estimates surface conductivity.
        let estimated_surface_ks = profile.datver == input::SoilDatver::V2006_2
            && profile.ofes.iter().any(|ofe| ofe.avke <= 0.);
        let mut frost = if profile.ksflag || estimated_surface_ks {
            Some(frost::Frost::new(
                &column,
                &climate.monthly,
                frost_params.clone(),
            ))
        } else {
            None
        };
        let depth: f32 = column.layers.iter().map(|l| l.dz).sum();
        if ini.base_line[4] != 0. || ini.thaw_line[1] != 0. {
            frost
                .as_mut()
                .ok_or("initial frost requires an active frost column")?
                .set_initial_front(ini.base_line[4] as f32, ini.thaw_line[1] as f32)?;
        }
        let mut crops = Vec::new();
        let mut heat_by_type = vec![None; mg.registries.plants.len()];
        for (year, slot) in slots_for(index).enumerate() {
            let mut phases = Vec::new();
            for index in &slot.yearly_refs {
                let YearlyScenarioData::Cropland(y) = &mg.registries.yearlies[index - 1].data
                else {
                    return Err("expected cropland rotation".into());
                };
                let scenario = &mg.registries.plants[y.itype - 1];
                let PlantScenarioData::Cropland(crop) = &scenario.data else {
                    return Err("expected cropland plant".into());
                };
                let crop = calibrated.get(&(year, y.itype)).unwrap_or(crop);
                let pipe = tile::select(&mg.registries.drains, y.drset, depth)?;
                if distributed && y.conset != 0 {
                    return Err(format!(
                        "{}: distributed trial excludes contour retry",
                        path.display()
                    )
                    .into());
                }
                let contour = if y.conset == 0 {
                    None
                } else {
                    if multiple_ofes {
                        return Err("contour routing requires a single OFE".into());
                    }
                    let row = &mg.registries.contours[y.conset - 1];
                    if !matches!(mg.datver.as_str(), "95.7" | "97.3" | "98.4")
                        && row.active_days.is_none()
                    {
                        return Err("post-98.4 Forest contours require start and end days".into());
                    }
                    Some(contour::Contour::new(row, gradient)?)
                };
                let surface = y.tilseq.checked_sub(1).map(|i| &mg.registries.surfaces[i]);
                let ridge_sequence = match surface {
                    Some(seq) => {
                        tillage::ridge_sequence(seq, &mg.registries.operations, &mg.datver)?
                    }
                    None => false,
                };
                let annual = match &y.branch {
                    YearlyCroplandBranch::Perennial(p)
                        if matches!(p.mgtopt, 1..=3)
                            && (p.mgtopt != 2 || perennial::valid_grazing_cycles(p)) =>
                    {
                        None
                    }
                    YearlyCroplandBranch::AnnualOrFallow(a)
                        if matches!(y.imngmt, 1 | 3)
                            && a.jdplt > 0
                            && a.jdharv > 0
                            && (matches!((a.resmgt, &a.extension), (6, None))
                                || matches!((a.resmgt, &a.extension),
                                    (2, Some(YearlyAnnualExtension::Burn { jdburn, fbmag, fbrnog }))
                                    if (1..=366).contains(jdburn) && (0.0..=1.0).contains(fbmag)
                                        && (0.0..=1.0).contains(fbrnog))
                                || matches!((a.resmgt, &a.extension),
                                    (4, Some(YearlyAnnualExtension::Cut { jdcut, frcut }))
                                    if (1..=366).contains(jdcut) && (0.0..=1.0).contains(frcut))
                                || (y.imngmt == 1
                                    && matches!(
                                        (a.resmgt, &a.extension),
                                        (1, Some(YearlyAnnualExtension::Herbicide { .. }))
                                            | (3, Some(YearlyAnnualExtension::Silage { .. }))
                                    ))) =>
                    {
                        Some(a)
                    }
                    _ => return Err("unsupported crop growth or management schedule".into()),
                };
                let coefficients = if pm.sidecar_present {
                    let p =
                        pm.lookup_record(&scenario.meta.name, pmetpara::ParseMode::Compatibility)?;
                    Some((p.kcb as f32, p.rawp as f32))
                } else {
                    None
                };
                let heat = if let Some(dates) = annual {
                    if y.imngmt == 3 {
                        0.
                    } else if let Some(value) = heat_by_type[y.itype - 1] {
                        value
                    } else {
                        let value = heat_units::required(crop, dates, &climate.monthly)?;
                        heat_by_type[y.itype - 1] = Some(value);
                        value
                    }
                } else if crop.growth_line[5] > 0. {
                    crop.growth_line[5] as f32
                } else {
                    heat_units::gdmax(1, 365, &climate.monthly, crop.canopy_line[3] as f32)?
                };
                phases.push(CropPhase {
                    pipe,
                    contour,
                    crop_type: y.itype,
                    branch: &y.branch,
                    crop,
                    coefficients,
                    surface,
                    fallow: y.imngmt == 3,
                    ridge_sequence,
                    heat_units: heat,
                    last_day: 366,
                });
            }
            if phases.is_empty() {
                return Err("year lacks a crop management phase".into());
            }
            for idx in 1..phases.len() {
                phases[idx - 1].last_day = phases[idx - 1].last_day_before(phases[idx]);
            }
            crops.push(phases);
        }
        if crops.len() != years {
            return Err("management rotation ended early".into());
        }
        let rap = rap_run.as_ref();
        let burn_code = rap::burn_code(profile.ofes[index].policy.as_ref());
        if rap.is_some() && crops.iter().flatten().any(|p| p.dates().0.is_some()) {
            return Err("RAP growth requires perennial management".into());
        }
        let first = crops[0][0];
        let (first_annual, first_perennial) = first.dates();
        let (spacing, width) = plant::rill_geometry(ini);
        let w = (spacing - width) / spacing;

        let PlantScenarioData::Cropland(res) = &mg.registries.plants[ini.iresd - 1].data else {
            return Err("expected crop residue".into());
        };
        let mut cover_state = plant::ResidueCover::new(ini, res);
        if let Some(annual) = first_annual {
            cover_state.set_row_width(res, annual::row_width(annual, first.crop));
        }
        let residue = cover_state.mass(w);
        let mut plant = if first_annual.is_some() || first_perennial.is_some_and(|p| p.jdplt > 0) {
            plant::Plant::unplanted(residue)
        } else {
            plant::Plant::new(
                first.crop,
                ini.base_line[1] as f32,
                residue,
                column.layers.iter().map(|l| l.dz).sum(),
            )
        };
        if rap.is_some() && first_perennial.is_some_and(|d| d.jdharv != 0) {
            plant.lai = first.crop.terminal_line[1] as f32 * plant.cover;
        }
        let cells = wave::cell_count(plane.slplen, target_m);
        let operations = &mg.registries.operations;
        let plants = &mg.registries.plants;
        if let Some(sim) = &mut quality {
            column.flows = Some(Vec::new());
            sim.add(
                &column.layers,
                cover_state.buried(),
                residue + cover_state.standing,
                plane.slplen * plane.fwidth / 10000.,
                profile.ofes[index].salb,
                cells,
                crops
                    .iter()
                    .flatten()
                    .map(|p| plants[p.crop_type - 1].meta.name.as_str()),
            )?;
        }
        let soil_management = tillage::SoilState::new(&mut column.layers, ini);
        let dynamic_perennials =
            rap.is_some() || crops.iter().flatten().any(CropPhase::needs_daily_updates);
        let perennial = None;
        let mut annual_state = annual::Annual::default();
        if first_perennial.is_some() && dynamic_perennials {
            annual_state.water_stress = 1.;
        }
        if let Some(dates) = first_annual {
            if !first.fallow && ini.base_line[1] > 0. {
                annual_state.establish(
                    &mut plant,
                    first.crop,
                    dates,
                    ini.base_line[1] as f32,
                    first.heat_units,
                    depth,
                );
            }
        }
        let rill_width_m = width.min(spacing);
        let snow_params = &snow_params;
        let schedule = &schedule;
        let routing_spacing = spacing;
        // Carry closing stocks across calendar years, including water held
        // outside the profile by interception and the winter routine.
        let stored_m = f64::from(column.total()) + f64::from(pack.swe());
        let mut event = precipitation::EventState::with_cells(index + 1, cells);
        event.surface.track_runon = with_quality && index > 0;
        let state = PlaneState {
            event,
            column,
            plant,
            cover_state,
            annual_state,
            perennial,
            pack,
            frost,
            routing_spacing,
            kinetic_energy,
            soil_management,
            temperatures: perennial::TemperatureHistory::default(),
            prior_irrigation_m: 0.,
            ifrost: erosion::ErosionIfrostCarry::unfrozen(),
            daily_et,
            stored_m,
            rill_width_m,
            top_width_m: f64::from(rill_width_m),
        };
        let prepare = move |state: &mut PlaneState,
                            d: &openwepp_climate_runtime_adapter::SharedNoBreakpointForcing,
                            year: usize,
                            julian: i32,
                            timed: Option<&precipitation::TimedRain>,
                            depletion_applied: &mut bool|
              -> Result<PreparedDay, Box<dyn Error>> {
            let PlaneState {
                column,
                plant,
                cover_state,
                annual_state,
                perennial,
                pack,
                frost,
                routing_spacing,
                kinetic_energy,
                soil_management,
                temperatures,
                prior_irrigation_m,
                ifrost,
                rill_width_m,
                ..
            } = state;
            let width = *rill_width_m;
            let w = (spacing - width) / spacing;
            let phase = *crops[year - 1]
                .iter()
                .find(|phase| julian as usize <= phase.last_day)
                .ok_or("crop management schedule ended early")?;
            // STMGET runs on every day, including annual crops before a perennial.
            let means = temperatures.observe(d.tmin as f32, d.tmax as f32);
            let (annual, perennial_dates) = phase.dates();
            let CropPhase {
                contour,
                crop_type,
                crop,
                surface: tillage,
                fallow,
                heat_units,
                ..
            } = phase;
            let rap_day = rap.map(|run| run.day(index, crop_type, year, julian, burn_code));
            let contour = contour.filter(|row| row.active(julian as usize));
            // CONTIN restores field spacing before SOIL on inactive days.
            if contour.is_none() {
                *routing_spacing = spacing;
            }
            if perennial_dates.is_some() && dynamic_perennials {
                perennial.get_or_insert_with(|| {
                    if year == 1 && julian == 1 {
                        perennial::Perennial::new(plant, crop, heat_units)
                    } else {
                        perennial::Perennial::from_annual(annual_state)
                    }
                });
            } else if let Some(prior) = perennial.take() {
                if fallow && (plant.mass > 0. || plant.root > 0.) {
                    return Err(format!("perennial stand still alive at transition on OFE {}, year {year}, day {julian}", index + 1).into());
                }
                annual_state.resume(prior);
            }
            let active_growth = annual.is_some() || perennial.is_some();
            let winter = d.tmin <= 0.
                || pack.depth > 0.
                || pack.pending()
                || frost.as_ref().is_some_and(|f| f.frozen())
                || timed.is_some_and(|rain| rain.winter);
            let input = winter.then(|| pack.receive(d, julian, timed));
            let precip_mm = input
                .as_ref()
                .map_or((d.prcp * 1000.) as f32, |i| i.precip_mm);
            let rain_m = precip_mm * 0.001;
            let winter_trace = input.as_ref().map_or(0., |i| i.omitted_m);
            let mut released_rain = false;
            let mean = (d.tmax as f32 + d.tmin as f32) / 2.;
            let todays_operations = tillage
                .into_iter()
                .flat_map(|seq| &seq.operations)
                .filter(|ev| ev.mdate == julian as usize)
                .map(|ev| {
                    let OperationScenarioData::Cropland(op) = &operations[ev.op_ref - 1].data;
                    (ev, op)
                });
            if trace == Some((year, julian)) {
                let implements: Vec<_> =
                    todays_operations.clone().map(|(ev, _)| ev.op_ref).collect();
                eprintln!(
                    "management ofe={} crop_type={crop_type} perennial={} fallow={fallow} operations={implements:?}",
                    index + 1,
                    perennial_dates.is_some()
                );
            }
            let mut residue_events = Vec::new();
            let (inter, rill) = if active_growth {
                let previous = cover_state.mass(w) + cover_state.standing;
                let frozen_depths = frost
                    .as_ref()
                    .map_or([0.; 2], frost::Frost::top_layer_frozen_depths_m);
                cover_state.decay(mean, rain_m, &column.layers, frozen_depths);
                if with_quality {
                    residue_events.push(wq::Residue::Decay(
                        previous,
                        cover_state.mass(w) + cover_state.standing,
                    ));
                }
                cover_state.flatten();
                if let Some(fraction) = rap_day.and_then(rap::Day::removal) {
                    let before = cover_state.mass(w) + cover_state.standing;
                    cover_state.remove_flat(fraction);
                    if with_quality {
                        residue_events.push(wq::Residue::Remove(
                            before,
                            cover_state.mass(w) + cover_state.standing,
                        ));
                    }
                }
                let previous = cover_state.mass(w) + cover_state.standing;
                match annual.and_then(|a| a.extension.as_ref()) {
                    Some(YearlyAnnualExtension::Cut { jdcut, frcut })
                        if *jdcut == julian as usize =>
                    {
                        cover_state.cut_standing(*frcut as f32);
                    }
                    Some(YearlyAnnualExtension::Burn {
                        jdburn,
                        fbmag,
                        fbrnog,
                    }) if *jdburn == julian as usize => {
                        cover_state.burn(*fbmag as f32, *fbrnog as f32);
                    }
                    _ => {}
                }
                if with_quality {
                    residue_events.push(wq::Residue::Remove(
                        previous,
                        cover_state.mass(w) + cover_state.standing,
                    ));
                }
                for (_, op) in todays_operations.clone() {
                    let before = cover_state.mass(w) + cover_state.standing;
                    if matches!(op.pcode, 10 | 12) {
                        let mut fields = op
                            .extension_lines
                            .iter()
                            .flat_map(|line| line.split_whitespace());
                        let kind = fields
                            .next()
                            .ok_or("missing added residue plant")?
                            .parse::<usize>()?;
                        let mass = fields
                            .next()
                            .ok_or("missing added residue mass")?
                            .replace(['d', 'D'], "e")
                            .parse::<f32>()?;
                        let added = kind
                            .checked_sub(1)
                            .and_then(|i| plants.get(i))
                            .ok_or("invalid added residue plant")?;
                        let PlantScenarioData::Cropland(added) = &added.data else {
                            return Err("expected cropland added residue".into());
                        };
                        if op.pcode == 12 {
                            let buried = cover_state.buried();
                            let available = cover_state.mass(w) + cover_state.standing;
                            cover_state.till(op, w);
                            if with_quality {
                                residue_events.push(wq::Residue::Bury(
                                    available,
                                    cover_state.buried() - buried,
                                ));
                            }
                        }
                        cover_state.add_residue(added, mass);
                        if with_quality {
                            residue_events.push(wq::Residue::Add(mass));
                        }
                    } else {
                        if matches!(op.pcode, 11 | 13) {
                            let fraction = op
                                .extension_lines
                                .first()
                                .and_then(|line| line.split_whitespace().next())
                                .and_then(|value| {
                                    value.replace(['d', 'D'], "e").parse::<f64>().ok()
                                })
                                .filter(|value| (0.0..=1.0).contains(value))
                                .ok_or("expected a residue removal fraction between 0 and 1")?;
                            cover_state.remove_flat(fraction as f32);
                            if with_quality {
                                residue_events.push(wq::Residue::Remove(
                                    before,
                                    cover_state.mass(w) + cover_state.standing,
                                ));
                            }
                            if op.pcode == 11 {
                                continue;
                            }
                        }
                        let buried = cover_state.buried();
                        let available = cover_state.mass(w) + cover_state.standing;
                        cover_state.till(op, w);
                        if with_quality {
                            residue_events
                                .push(wq::Residue::Bury(available, cover_state.buried() - buried));
                        }
                    }
                }
                cover_state.cover(plant, w)
            } else {
                cover_state.advance(plant, w)
            };
            let cover = plant::composite_cover(spacing, width, inter, rill);
            let mut width = width;
            soil_management.advance(
                &mut column.layers,
                todays_operations.clone(),
                cover_state.buried(),
                phase.ridge_sequence,
            );
            if todays_operations
                .clone()
                .any(|(ev, op)| ev.tildep > 0. && op.effect_line[6] > 0.)
            {
                if ini.rtyp == 1 {
                    width = 0.;
                }
                *kinetic_energy = 0.;
            }
            let sky = solar::sunmap(d.rad as f32, julian, geo);
            let current_rough = soil_management.roughness;
            let initial_rough = soil_management.initial_roughness;
            let ridge_height = f64::from(soil_management.ridge_height);
            let age = soil_management.disturbance_days;
            // SOIL precedes IRRIG, so RFCUM still sees yesterday's sprinkler.
            soil_management.end_day(rain_m, mean, *prior_irrigation_m);
            let erosion_frost = erosion::daily_frost(frost.as_mut(), &column.layers[0], ifrost)?;
            let frozen_surface = frost
                .as_ref()
                .is_some_and(|f| f.top_layer_frozen_depths_m()[0] > 0.);
            let (mut ks, suction, dtheta) =
                column.daily_parameters(cover, rap.is_some(), frozen_surface);
            if let Some(f) = frost
                .as_ref()
                .filter(|_| rap.is_none() && !column.cover_adjusted())
            {
                let warm = d.tmax + d.tmin > 0.;
                let rain = if winter { rain_m } else { d.prcp as f32 };
                let effective_cover = if warm && rain > 0.001 {
                    let canopy = plant.cover * (-0.3358 * plant.height / 2.).exp();
                    canopy + cover - canopy * cover
                } else {
                    cover
                };
                let sealing = soil::sealing(&column.layers[0], cec, *kinetic_energy, current_rough);
                ks = f.conductivity(
                    column,
                    sealing,
                    effective_cover,
                    if warm { rain } else { 0. },
                    match perennial_dates {
                        None => 1.,
                        Some(_) => perennial
                            .as_ref()
                            .map_or(1.81, |p| p.conductivity_factor(crop)),
                    },
                    f.cropland_floor(crop.canopy_line[9] as f32, crop.residue_line[7] as f32),
                );
            }
            let min_perc =
                column.storm_percolation(frost.as_ref().is_some_and(|f| f.has_frost_front()));
            let mut hourly = [0.; 24];
            let mut winter_input = false;
            let storm_duration = (d.stmdur / 3600.) as f32 * 3600.;
            if let Some(input) = input {
                if let Some(f) = frost.as_mut() {
                    f.ingress(column);
                }
                let residue_depth = cover_state.thermal_depth(w);
                let release = pack.step(
                    d,
                    julian,
                    sky,
                    geo.radlat,
                    plant.cover,
                    snow_params,
                    input,
                    trace == Some((year, julian)),
                    year == 1 && julian == 1,
                    |air, raw_air, radiation, snow, density| {
                        if let Some(f) = frost.as_mut() {
                            f.hour(
                                julian as u16,
                                air,
                                raw_air,
                                radiation,
                                sky.cloud_fraction,
                                d.vwind as f32,
                                albedo,
                                current_rough,
                                plant.height,
                                residue_depth,
                                snow,
                                density,
                            );
                        }
                    },
                );
                hourly = release.hourly;
                released_rain = release.released_rain;
                winter_input = !release.bare_rain;
                if let Some(f) = frost.as_mut() {
                    f.finish(column);
                }
            } else {
                pack.end_winter();
            }
            let natural = if winter_input {
                hourly.iter().sum()
            } else {
                rain_m
            };
            let application = if irrigated {
                let date = (year, julian);
                let request = schedule.application(
                    date,
                    index + 1,
                    &column.layers,
                    plant.root,
                    natural,
                    depletion_applied,
                )?;
                state.event.sprinklers.deliver(
                    date,
                    schedule.fixed_on(date),
                    request,
                    index + 1,
                    trace == Some(date),
                )
            } else {
                irrigation::Application::default()
            };
            if timed.is_some() && (application.depth > 0. || application.furrow.is_some()) {
                return Err(format!(
                    "simultaneous timed rain and irrigation on OFE {}, year {year}, day {julian}",
                    index + 1
                )
                .into());
            }
            let surface = event::Surface {
                canopy_height_m: plant.height,
                initial_roughness_m: initial_rough,
                interrill_cover: inter,
                max_height_m: crop.growth_line[7] as f32,
                max_live_friction: crop.growth_line[4] as f32,
                rill_cover: rill,
                rill_spacing_m: *routing_spacing,
                rill_width_m: width,
                roughness_m: current_rough,
                length_m: length,
                slope: gradient,
            };
            let mut furrow = furrow::Event::default();
            if let Some(supply) = application.furrow {
                if contour.is_some() {
                    return Err("contour furrow irrigation is unsupported".into());
                }
                let peak = if natural > 0.0001 {
                    natural / storm_duration * d.ip as f32
                } else {
                    0.
                };
                let row = annual.map_or(0., |dates| annual::row_width(dates, crop));
                let row_width = if row >= 0.2 { row } else { spacing.max(0.2) };
                if natural <= 0.001 && peak <= ks {
                    let field = furrow::Field {
                        length,
                        width: row_width,
                        ridge: ridge_height as f32,
                        slope: gradient.max(0.001),
                        ks,
                        sm: suction,
                        dtheta,
                        friction: event::rill_friction(&surface),
                    };
                    furrow = field
                        .irrigate(supply)
                        .map_err(|e| format!("year {year} day {julian}: {e}"))?;
                    if trace == Some((year, julian)) {
                        eprintln!("{field:?} {supply:?} {furrow:?}");
                    }
                }
                if furrow.applied == 0. {
                    let skipped = supply
                        .deficit
                        .unwrap_or(supply.flow * supply.duration / length / row_width);
                    let reason = if natural > 0.001 || peak > ks {
                        "rain"
                    } else {
                        "insufficient advance"
                    };
                    eprintln!(
                        "year {year} day {julian} OFE {} skipped furrow target_m={skipped} ({reason})",
                        index + 1
                    );
                }
            }
            let irrigation = application.depth + furrow.applied;
            if irrigation > 0. && winter_input && natural > 0. {
                return Err(format!(
                    "simultaneous irrigation and winter melt on OFE {}, year {year}, day {julian}",
                    index + 1
                )
                .into());
            }
            if application.depth > 0. && natural + irrigation > 0.5 {
                return Err("combined rain and sprinkler supply exceeds 500 mm".into());
            }
            *prior_irrigation_m = application.depth;

            let weather = forcing::Weather {
                overhead: natural + application.depth,
                melt: winter_input && irrigation == 0.,
            };
            Ok(PreparedDay {
                phase,
                rap_day,
                means,
                mean,
                w,
                residue_events,
                surface,
                contour,
                cover,
                sky,
                ridge_height,
                age,
                erosion_frost,
                ks,
                suction,
                min_perc,
                storm_duration,
                hourly,
                precip_mm,
                winter_trace,
                released_rain,
                natural,
                application,
                furrow,
                weather,
            })
        };
        let route = move |state: &mut PlaneState,
                          prepared: PreparedDay,
                          timed: Option<&precipitation::TimedRain>,
                          irs_active: bool,
                          d: &openwepp_climate_runtime_adapter::SharedNoBreakpointForcing,
                          year: usize,
                          julian: i32,
                          nutrient_limit: Option<f32>,
                          transfer: &mut Transfer,
                          inverse_origin: &mut f64|
              -> Result<Daily, Box<dyn Error>> {
            let PlaneState {
                column,
                plant,
                cover_state,
                annual_state,
                perennial,
                pack,
                frost,
                routing_spacing,
                kinetic_energy,
                daily_et,
                stored_m,
                ..
            } = state;
            let PreparedDay {
                phase,
                rap_day,
                means,
                mean,
                w,
                residue_events,
                mut surface,
                mut contour,
                cover,
                sky,
                ridge_height,
                age,
                erosion_frost,
                ks,
                suction,
                min_perc,
                storm_duration,
                hourly,
                precip_mm,
                winter_trace,
                released_rain: _,
                natural,
                application,
                furrow,
                weather,
            } = prepared;
            let (annual, perennial_dates) = phase.dates();
            let CropPhase {
                crop,
                crop_type,
                coefficients,
                fallow,
                heat_units,
                ..
            } = phase;
            let active_growth = annual.is_some() || perennial.is_some();
            let current_rough = surface.roughness_m;
            let irrigation = application.depth + furrow.applied;
            let liquid = natural + irrigation;
            let forcing::Weather {
                overhead,
                melt: melt_event,
            } = weather;
            let forcing::Storm {
                shape,
                depth: event_liquid,
                duration,
            } = if distributed && melt_event {
                forcing::Storm {
                    shape: Vec::new(),
                    depth: natural,
                    duration: hourly
                        .iter()
                        .rposition(|x| *x > 0.)
                        .map_or(0., |i| (i + 1) as f32 * 3600.),
                }
            } else {
                transfer.disaggregate(
                    length,
                    melt_event.then_some(&hourly),
                    forcing::Rain {
                        depth: if application.depth > 0. {
                            natural
                        } else {
                            precip_mm * 0.001
                        },
                        duration: storm_duration,
                        timep: d.timep as f32,
                        ip: d.ip as f32,
                    },
                    (application.depth > 0.).then_some((irrigation, application.rate)),
                    timed,
                )?
            };
            if frost.is_some() && !melt_event && overhead > 0. {
                soil::accumulate_rain_energy(kinetic_energy, &shape);
            }
            // IDAT uses the live shoots present at the start of the event.
            let carry = annual_state.carry;
            let (mut plant_int, mut residue_int, runon_supply) =
                weather.intercept(irs_active, carry, || {
                    let live_mass = if active_growth {
                        perennial
                            .as_ref()
                            .map_or(annual_state.live_mass, |p| p.live_mass)
                    } else {
                        plant.mass
                    };
                    let requested = event::interception(live_mass, plant.cover);
                    let residue = if pack.depth <= 0. {
                        event::interception(plant.residue, cover)
                    } else {
                        0.
                    };
                    (requested, residue)
                });
            if plant_int < 1e-8 && carry > 1e-8 {
                if plant.root > 0. && plant.lai > 0. {
                    plant_int = carry;
                } else {
                    residue_int += carry;
                }
            }
            // Restoring carry can reserve water already allocated to
            // residue (McMinnville road P1, 2001/122). Keep the canopy
            // priority, then limit residue to the remaining supply.
            if distributed && interception::remaining(liquid, carry, plant_int, residue_int) < 0. {
                (plant_int, residue_int, _) =
                    interception::allocate(liquid, carry, plant_int, residue_int);
            }
            let interception = -interception::remaining(0., carry, plant_int, residue_int) as f32;
            let throughfall = interception::remaining(liquid, carry, plant_int, residue_int) as f32;
            let layers: Vec<_> = column.layers.iter().map(|l| [l.ul, l.ice, l.st]).collect();
            let prior_length = if !distributed && transfer.surface_volume > 0. {
                transfer.length
            } else {
                0.
            };
            let mut effective = length + prior_length;
            // IRS and GRNA accumulate full OFE lengths even when ROCHEK
            // shortened the hydraulic distance reached by incoming flow.
            let accumulate = |value: f32, prior: f32| {
                if prior_length > 0. {
                    prior + value * length
                } else {
                    value * length
                }
            };
            let depression = (0.112 * current_rough + 3.1 * current_rough.powi(2)
                - 1.2 * current_rough * gradient)
                .max(0.);
            let capacity = layers
                .iter()
                .take(2)
                .map(|[limit, ice, water]| (limit - ice - water).max(0.))
                .sum();
            transfer.storage = accumulate(capacity, transfer.storage);
            transfer.depression = accumulate(depression, transfer.depression);
            transfer.percolation = accumulate(min_perc, transfer.percolation);
            transfer.conductivity = accumulate(ks, transfer.conductivity);
            transfer.suction = accumulate(suction, transfer.suction);
            let mut alpha = event::alpha(&surface);
            let upstream_integral = if prior_length == 0. {
                0.
            } else {
                transfer.alpha_integral
            };
            let distance = effective.powf(5. / 3.) - prior_length.powf(5. / 3.);
            let with_local_alpha = |value: f32| upstream_integral + distance / value.powf(2. / 3.);
            transfer.alpha_integral = with_local_alpha(alpha);
            let mut equivalent_alpha = if prior_length == 0. {
                alpha
            } else {
                (effective / transfer.alpha_integral).powf(1.5) * effective
            };
            let maximum_intensity = if melt_event || irrigation > 0. {
                let peak = if melt_event || natural == 0. {
                    0.
                } else {
                    d.stmget_peak_m_s
                };
                shape.iter().map(|pair| pair.1).fold(peak, f32::max)
            } else {
                d.stmget_peak_m_s
            };
            let opening = state.event.surface.mean();
            let initial_soil = if distributed { audit::soil(column) } else { 0. };
            let transit_in = state.event.transit.volume();
            let area = plane.fwidth as f32 * length;
            let start = application.furrow.map_or(0., |a| a.start);
            let today = state.event.today();
            let tail = state.event.furrow.advance(today, start, furrow)?;
            let tailwater = tail.iter().fold(0., |q, s| q + s.outlet) as f32;
            let furrow_day = furrow.applied > 0. || !tail.is_empty();
            let mut timed_day = None;
            let mut tile = 0.;
            let mut lateral = 0.;
            let mut deep = 0.;
            let mut returnflow = 0.;
            let mut return_depths = [0.; 24];
            let mut lateral_out = [0.; 24];
            let lateral_in = transfer.hourly_volume;
            let mut entered = 0.;
            // Commit hours 1..23 inside the wave. The final hour retains
            // Forest's evaporation before drainage in the common code below.
            let mut post = |h: usize, supply: f32| -> Result<f64, String> {
                if h == 23 {
                    return Ok(0.);
                }
                entered += supply;
                deep += column.percolate(supply + lateral_in[h] / area)?;
                let (lat, overflow, drained) =
                    column.drain_hourly(entered, gradient, length, phase.pipe.as_ref());
                tile += drained;
                lateral += lat;
                lateral_out[h] = lat * area;
                return_depths[h] = overflow;
                returnflow += overflow;
                Ok(column
                    .layers
                    .iter()
                    .take(2)
                    .map(|l| (f64::from(l.ul) - f64::from(l.ice) - f64::from(l.st)).max(0.))
                    .sum())
            };
            // Only commit the accepted contour or field solve. An overtopped
            // contour retries with different hydraulics from the same state.
            let mut solve = |flow_length, flow_alpha| {
                if transfer.routed {
                    // Follow each reach once. Connected runon encounters
                    // the receiver's own capacity and local travel length.
                    // DISAG compresses wet hours for the daily event solve.
                    // The persistent wave needs this receiver's local clock,
                    // including dry gaps and any release from its snowpack.
                    let slots;
                    let (origin, forcing) = if melt_event {
                        slots = std::array::from_fn::<_, 24, _>(|i| {
                            ((i + 1) as f32 * 3600., hourly[i] / 3600.)
                        });
                        (0., slots.as_slice())
                    } else {
                        (timed.map_or(0., |rain| rain.start_s), shape.as_slice())
                    };
                    let (day, rows, storm, q) = hourly::Timed::coupled(
                        state.event.surface.clone(),
                        event::ponding::Plane {
                            ks: f64::from(ks),
                            percolation: if distributed { 0. } else { f64::from(min_perc) },
                            suction: f64::from(suction.max(0.)),
                            depression: f64::from(depression),
                            length: flow_length,
                            alpha: flow_alpha,
                        },
                        capacity,
                        origin,
                        forcing,
                        throughfall,
                        f64::from(area),
                        state.event.transit,
                        &transfer.arrivals,
                        distributed.then_some(
                            &mut post as &mut dyn FnMut(usize, f32) -> Result<f64, String>,
                        ),
                    )?;
                    timed_day = Some(day);
                    Ok((rows, storm, q))
                } else if maximum_intensity > transfer.conductivity / effective {
                    event::solve_plane(
                        &shape,
                        duration,
                        transfer.conductivity / effective,
                        transfer.suction / effective,
                        transfer.storage / effective,
                        transfer.percolation / effective,
                        interception,
                        transfer.depression / effective,
                        flow_length,
                        flow_alpha,
                    )
                } else {
                    Ok((vec![event::Row::default()], 0., 0.))
                }
            };
            let routed_row = if let Some(row) = contour {
                row.route(&surface, *inverse_origin, melt_event, &mut solve)?
            } else {
                None
            };
            let (rows, mut storm, mut q) = if furrow_day && !transfer.routed {
                (vec![event::Row::default()], tailwater, tailwater)
            } else if let Some(row) = routed_row {
                *routing_spacing = row.next_spacing;
                surface = row.surface;
                alpha = event::alpha(&surface);
                equivalent_alpha = alpha;
                row.runoff
            } else {
                contour = None;
                *routing_spacing = spacing;
                if transfer.routed {
                    solve(length, alpha)?
                } else {
                    solve(effective, equivalent_alpha)?
                }
            };
            let mut history = None;
            let surface_runon = if let Some(day) = &mut timed_day {
                // The already-solved toe discharge bypasses the rain wave.
                storm += tailwater;
                q += tailwater;
                for step in &tail {
                    day.partition.direct[(step.end / hourly::HOUR).ceil() as usize - 1] +=
                        step.outlet;
                }
                if trace == Some((year, julian)) {
                    if distributed {
                        eprintln!(
                            "ofe={} net_m={throughfall} first_arrival={:?} closing={:?} shape={shape:?}",
                            index + 1,
                            day.history.intake.first(),
                            day.closing.mean()
                        );
                    }
                    eprintln!(
                        "ofe={} accepted_m3={} transit_m3={} reinfiltration_m={} capture_m={} direct_m={:?} first_departure={:?}",
                        index + 1,
                        day.accepted_m3,
                        day.transit.volume(),
                        day.reinfiltration,
                        day.capture,
                        day.partition.direct,
                        day.departures.first()
                    );
                }
                std::mem::swap(&mut state.event.surface, &mut day.closing);
                history = Some(std::mem::take(&mut day.history));
                state.event.transit = day.transit;
                transfer.arrivals = std::mem::take(&mut day.departures);
                (day.accepted_m3 / f64::from(area)) as f32
            } else {
                transfer.surface_volume / length
            };
            // IRS clears P and interval rainfall on a locally dry plane,
            // leaving the preceding IDAT duration available to ROCHEK.
            if event_liquid > 0. {
                transfer.storm_duration = duration;
            }
            if !transfer.routed
                && storm == 0.
                && prior_length > 0.
                && transfer.storm_duration > 0.
                && suction > 0.
            {
                let time = transfer.storm_duration * ks / suction;
                let potential = (suction
                    * (time + (2. * time).sqrt() - 0.02987 * time.powf(0.7913))
                    + depression)
                    * length;
                let available = transfer.surface_volume + runon_supply * length;
                q = ((available - potential) / effective).max(0.);
                if available < potential {
                    effective = (length * available / potential).max(f32::MIN_POSITIVE);
                }
            }
            if trace == Some((year, julian)) {
                eprintln!(
                    "hourly_liquid_m={hourly:?}\ninterception_m={interception} ks_m_s={ks} suction_m={suction} layers_ul_ice_st_m={layers:?}"
                );
                eprintln!("time_s,liquid_m,infiltration_m,excess_m");
                for r in &rows {
                    eprintln!("{},{},{},{}", r.time, r.liquid, r.infiltration, r.excess);
                }
            }
            let storm_volume = q * if transfer.routed { length } else { effective };
            let fin = if let Some(day) = &timed_day {
                // Avoid cancellation when nearly all net rain is retained.
                day.partition.soil.iter().sum()
            } else if furrow_day {
                // FURRUN already assigned the entire applied volume between
                // entry and tail. Later toe discharge costs no new FIN.
                throughfall - furrow.runoff
            } else {
                throughfall + (transfer.storm_volume - storm_volume) / length
            };
            let mut ep = 0.;
            let mut es = 0.;
            let mut er = 0.;
            let subsurface_runon = transfer.lateral_volume / area;
            let mut daily_fin = if hourly_balance || furrow_day {
                fin
            } else {
                throughfall + subsurface_runon + (transfer.surface_volume - storm_volume) / length
            };
            // WATBAL_HOURLY debits routed upstream return in the hours that
            // delivered it. Only an unfunded deficit is drawn from soil.
            let incoming_return = if hourly_balance && fin < 0. {
                transfer
                    .hourly_return_volume
                    .iter()
                    .map(|&v| f64::from(v))
                    .sum::<f64>()
                    / f64::from(area)
            } else {
                0.
            };
            let funded = incoming_return.min(-f64::from(fin)).max(0.);
            let return_fraction = if funded > 0. {
                funded / incoming_return
            } else {
                0.
            };
            let partition = if hourly_balance || furrow_day {
                let clock = if melt_event {
                    hourly::Clock::Melt(&hourly)
                } else {
                    // Untimed CLIGEN rain retains the midnight assumption.
                    hourly::Clock::Elapsed(timed.map_or(0., |rain| rain.start_s))
                };
                let direct = storm_volume / length;
                let connect = |local: hourly::Partition, duration, clock| {
                    local.connected(
                        &rows,
                        duration,
                        clock,
                        transfer.direct_m2.map(|x| x / f64::from(length)),
                        transfer
                            .hourly_return_volume
                            .map(|v| return_fraction * f64::from(v) / f64::from(area)),
                        funded,
                        fin,
                        direct,
                    )
                };
                let split = if let Some(day) = timed_day {
                    Ok(day.partition)
                } else if furrow_day {
                    hourly::Partition::furrow(start, furrow.supply_seconds, fin, &tail)
                } else if prior_length > 0. {
                    // DISAG fits the connected melt profile. Local infiltration
                    // and rain energy must use this OFE's own liquid supply.
                    let local = if melt_event {
                        hourly::Partition::melt(&hourly, throughfall.max(0.))
                    } else {
                        hourly::Partition::new(
                            &[],
                            &shape,
                            duration,
                            interception,
                            throughfall.max(0.),
                            0.,
                            clock,
                        )
                    };
                    local.and_then(|local| {
                        let connected_clock = if melt_event {
                            hourly::Clock::Melt(&transfer.melt_volume)
                        } else {
                            clock
                        };
                        connect(local, duration, connected_clock)
                    })
                } else {
                    hourly::Partition::new(
                        &rows,
                        &shape,
                        duration,
                        interception,
                        fin.max(0.),
                        direct,
                        clock,
                    )
                };
                Some(split.map_err(|e| {
                    format!(
                        "{e} on OFE {}, {} day {julian}, FIN={fin}, storm={direct}, net={throughfall}",
                        index + 1,
                        d.year
                    )
                })?)
            } else {
                None
            };
            if furrow_day {
                let h = history.get_or_insert_with(Default::default);
                h.area_m2 = f64::from(area);
                h.spatial_furrow = spatial_furrow;
                h.furrow = tail;
            }
            if (transfer.routed || furrow_day || application.depth > 0.)
                && trace == Some((year, julian))
                && let Some(p) = &partition
            {
                eprintln!("ofe={} hourly_net_rain_m={:?}", index + 1, p.rain);
                eprintln!(
                    "ofe={} opening_surface={opening:?} hourly_soil_m={:?}",
                    index + 1,
                    p.soil
                );
            }
            let substeps = if hourly_balance { 24 } else { 1 };
            for hour in (if distributed { 23 } else { 0 })..substeps {
                if hourly_balance {
                    // Negative FIN debits existing stores, never rainfall.
                    let hour_input = if funded > 0. {
                        let available = f64::from(transfer.hourly_volume[hour])
                            - return_fraction * f64::from(transfer.hourly_return_volume[hour]);
                        ((f64::from(fin) + funded) / 24. + available / f64::from(area)) as f32
                    } else if fin < 0. {
                        fin / 24. + transfer.hourly_volume[hour] / area
                    } else {
                        partition.as_ref().unwrap().soil[hour] + transfer.hourly_volume[hour] / area
                    };
                    deep += column.percolate(hour_input).map_err(|e| {
                        format!(
                            "{} day {julian} OFE {} hour {}: {e}",
                            d.year,
                            index + 1,
                            hour + 1
                        )
                    })?;
                } else {
                    deep = column.percolate_daily(daily_fin);
                }
                if hour + 1 == substeps {
                    if let Some((kcb, rawp)) = coefficients {
                        (ep, es) = plant.evaporation(
                            d,
                            elevation,
                            sky.radpot_ly,
                            kcb,
                            rawp,
                            residue_int,
                            &mut column.layers,
                        );
                    } else {
                        let (potential, soil_evap, residue_evap) = daily_et.evaporate(
                            plant,
                            d,
                            elevation,
                            &sky,
                            &mut daily_fin,
                            residue_int,
                            &mut column.layers,
                            climate.mode.iwind == 0,
                        );
                        ep = potential;
                        es = soil_evap;
                        er = residue_evap;
                    }
                }
                let (lat, overflow, drained) = if hourly_balance {
                    column.drain_hourly(daily_fin, gradient, length, phase.pipe.as_ref())
                } else {
                    column.drain_daily(daily_fin, gradient, length, phase.pipe.as_ref())
                };
                tile += drained;
                lateral += lat;
                returnflow += overflow;
                if hourly_balance {
                    return_depths[hour] = overflow;
                    lateral_out[hour] = if transfer.routed {
                        lat * area
                    } else {
                        (lat + overflow) * area
                    };
                }
            }
            if hourly_balance {
                for (hour, overflow) in return_depths.into_iter().enumerate() {
                    // Forest WATBAL_HOURLY adds SURDRA to the *outlet*
                    // after this hour's soil update. It cannot also enter
                    // the downstream soil as lateral inflow.
                    if transfer.routed {
                        if overflow > 0. {
                            history.as_mut().unwrap().returns_m3[hour] =
                                f64::from(overflow) * f64::from(area);
                            transfer.arrivals.push(wave::Arrival {
                                at_s: (hour + 1) as f64 * hourly::HOUR,
                                direct_m3: 0.,
                                return_m3: f64::from(overflow) * f64::from(area),
                            });
                        }
                    }
                    transfer.hourly_volume[hour] = lateral_out[hour];
                    transfer.hourly_return_volume[hour] = overflow * area;
                }
            }
            if furrow_day
                && !transfer.routed
                && let Some(hist) = &mut history
            {
                // Daily WATBAL computes return only at the close of the day.
                if !hourly_balance {
                    return_depths[23] = returnflow;
                }
                hist.returns_m3 = return_depths.map(|v| f64::from(v) * f64::from(area));
            }
            if transfer.routed && returnflow > 0. {
                transfer.arrivals.sort_by(|a, b| a.at_s.total_cmp(&b.at_s));
            }
            let surface_volume = storm_volume + returnflow * length;
            q = if furrow_day {
                storm + returnflow
            } else if transfer.routed {
                // A per-width depth from the last plane represents its
                // own width, even when the profile narrows downstream.
                surface_volume * plane.fwidth as f32 / total_area
            } else {
                surface_volume / total_length
            };
            let flow = if let Some(partition) = partition {
                transfer.direct_m2 = partition.direct.map(|x| x * f64::from(length));
                let bins = partition.finish(return_depths, surface_volume / length)?;
                if trace == Some((year, julian)) {
                    eprintln!(
                        "ofe={} hourly_outlet_m={:?} hourly_return_m={return_depths:?}",
                        index + 1,
                        bins.water
                    );
                }
                Some(Box::new(bins))
            } else {
                None
            };
            let root_fraction = if plant.root > 0.6 {
                0.42
            } else if plant.root > 0.3 {
                0.45
            } else if plant.root > 0.15 {
                0.6
            } else {
                1.
            };
            let upstream_volume = transfer.surface_volume;
            transfer.length = effective;
            transfer.surface_volume = surface_volume;
            transfer.storm_volume = storm_volume;
            // WSHPAS multiplies in this order. Collect each local outlet once,
            // independent of the lateral water passed to the next OFE.
            transfer.tile_volume += tile * length * plane.fwidth as f32;
            transfer.lateral_volume = lateral * area;
            transfer.recharge_volume += deep * plane.fwidth as f32 * length;
            let prior_cover = plant.cover;
            let prior_roots = perennial
                .as_ref()
                .map_or(annual_state.root_15, |s| s.root_15);
            let dead_root = if active_growth {
                cover_state.dead_root() as f64
            } else {
                ini.terminal_line[0]
            };
            let buried_residue = if active_growth {
                cover_state.buried() as f64
            } else {
                ini.terminal_line[1]
            };
            if active_growth && trace == Some((year, julian)) {
                eprintln!(
                    "before_growth ofe={} canopy={} height_m={} lai={} root_m={} biomass_kg_m2={} standing_kg_m2={} flat_kg_m2={} buried_kg_m2={} interrill_cover={} roughness_m={}",
                    index + 1,
                    plant.cover,
                    plant.height,
                    plant.lai,
                    plant.root,
                    plant.mass,
                    plant.standing,
                    plant.residue,
                    buried_residue,
                    surface.interrill_cover,
                    current_rough
                );
            }
            let shoot = plant.mass;
            let before_growth = cover_state.standing + cover_state.mass(w);
            let root_depth = plant.root;
            let root_stocks = perennial.as_ref().map_or(
                [
                    annual_state.root_mass,
                    prior_roots,
                    annual_state.root_30,
                    annual_state.root_60,
                ],
                |s| [s.root_mass, prior_roots, s.root_30, s.root_60],
            );
            cover_state.transferred_roots = false;
            annual_state.nutrient_limit = nutrient_limit;
            let mut harvest = None;
            if let Some(a) = annual {
                if !fallow {
                    harvest = annual_state
                        .step(
                            plant,
                            cover_state,
                            crop,
                            a,
                            julian as usize,
                            mean,
                            d.rad as f32,
                            depth,
                            heat_units,
                        )
                        .map(|(operation, mass)| (crop_type, operation, mass));
                }
            } else if let (Some(state), Some(dates)) = (perennial.as_mut(), perennial_dates) {
                state.nutrient_limit = nutrient_limit;
                harvest = state
                    .step(
                        plant,
                        cover_state,
                        crop,
                        dates,
                        julian as usize,
                        heat_units,
                        depth,
                        means,
                        d.tmin as f32,
                        d.tmax as f32,
                        d.rad as f32,
                        annual_state.water_stress,
                        rap_day,
                    )
                    .map_err(|e| {
                        format!(
                            "{e} on OFE {}, simulation year {year}, day {julian}",
                            index + 1
                        )
                    })?
                    .map(|mass| (crop_type, "cutting", mass));
            }
            if !active_growth {
                plant.update(crop);
            }
            let (event_duration, group_forcing, terminating_ponds) = if let Some(bins) = &flow {
                // The equivalent rectangular duration is a report field only.
                // Width, shear and sediment use the actual hourly discharges.
                let peak = bins.peak();
                let seconds = if peak > 0. {
                    (surface_volume / length / peak).min(86400.)
                } else {
                    0.
                };
                transfer.sources = if forest_sources && contour.is_none() && returnflow > 0. {
                    Some(Box::new(crate::pass_day::ForestSources {
                        storm_volume: storm_volume * plane.fwidth as f32,
                        storm_peak: (transfer.direct_m2.iter().copied().fold(0., f64::max)
                            * plane.fwidth
                            / hourly::HOUR) as f32,
                        return_volume: returnflow * area,
                        weights: return_depths,
                    }))
                } else {
                    None
                };
                (seconds, None, None)
            } else {
                let surplus_depth = returnflow * length / effective;
                // IRS adds WATBAL return to the equivalent-plane peak solve on
                // a wet multi-OFE day, including when GRNA already produced runoff.
                let peak_surplus = forcing::peak_surplus(surplus_depth);
                let augmented = peak_surplus > 0.;
                let peak_volume = if augmented {
                    surface_volume
                } else {
                    storm_volume
                };
                if augmented {
                    alpha = forcing::return_flow_alpha(&surface, plant.height);
                    // EPLANE on the next connected OFE reads the new ALPHAY.
                    transfer.alpha_integral = with_local_alpha(alpha);
                }
                let surplus_duration = if prior_length > 0. {
                    duration.max(transfer.excess.duration)
                } else {
                    duration
                };
                // A connected multi-OFE runoff group has a single IRS peak solve.
                // Its per-OFE evaluations cannot advance the shared inverse state.
                if prior_length == 0.
                    && let Some(origin) = transfer.group_origin.take()
                {
                    *inverse_origin = origin;
                }
                let saved_origin = *inverse_origin;
                let mut candidate = saved_origin;
                let forcing = event::PeakForcing {
                    alpha: if augmented { alpha } else { equivalent_alpha },
                    length: contour.map_or(effective, |row| row.length),
                    local_length: surface.length_m,
                    // CONRUN solves the crest peak before QINF removes recession water.
                    storm: if contour.is_some() {
                        storm
                    } else {
                        storm_volume / effective
                    },
                    surplus: peak_surplus,
                    rain_duration: surplus_duration,
                };
                let ponds = event::multiple_ponds(&rows) || (contour.is_some() && melt_event);
                let (rain_peak, excess_profile) =
                    if storm == 0. && prior_length > 0. && storm_volume > 0. && !augmented {
                        transfer.excess.runon(
                            upstream_volume / prior_length,
                            storm_volume / effective,
                            effective,
                            alpha,
                        )
                    } else {
                        // IRS clears DURRE when GRNA produces no local runoff.
                        // ROCHEK runon can still supply volume for the peak solve.
                        let peak_rows = if storm > 0. { rows.as_slice() } else { &[] };
                        forcing.solve_irs(peak_rows, ponds, &mut candidate)
                    };
                // On total reinfiltration ROCHEK backs KPLANE up one OFE. If
                // GRNA ran on the receiver, TP(2) is now the receiver's flag.
                let terminating_ponds =
                    (prior_length > 0. && storm == 0. && q == 0. && rows.len() > 1)
                        .then_some(ponds);
                let group_forcing = (multiple_ofes && storm > 0. && q > 0.).then_some(forcing);
                if q > 0. {
                    transfer.group_origin = Some(candidate);
                }
                transfer.excess = excess_profile;
                let event_duration = if rain_peak > 0. {
                    (peak_volume / effective / rain_peak).clamp(1., 86400.)
                } else if duration > 0. {
                    duration
                } else {
                    86400.
                };
                (event_duration, group_forcing, terminating_ponds)
            };
            let chemistry = column.flows.as_mut().map(|log| {
                let (heat, roots) = perennial
                    .as_ref()
                    .map_or((annual_state.heat, annual_state.root_mass), |s| {
                        (s.heat, s.root_mass)
                    });
                wq::Host {
                    crop: plants[crop_type - 1].meta.name.clone(),
                    root_mm: plant.root as f64 * 1000.,
                    grazed: perennial.as_ref().map_or(0., |s| s.grazed as f64 * 10000.),
                    roots: roots as f64 * 10000.,
                    terminated_roots: cover_state
                        .transferred_roots
                        .then_some((root_depth, root_stocks)),
                    biomass: (plant.mass + roots) as f64 * 10000.,
                    prior_shoot: shoot as f64 * 10000.,
                    returned_dry: (cover_state.standing + cover_state.mass(w) - before_growth)
                        .max(0.) as f64
                        * 10000.,
                    heat: if heat_units > 0. {
                        (heat / heat_units).clamp(0., 1.) as f64
                    } else {
                        0.
                    },
                    lai: plant.lai as f64,
                    standing: cover_state.standing as f64 * 10000.,
                    events: residue_events,
                    flows: std::mem::take(log),
                }
            });
            let water = plant.water_use(&mut column.layers, ep, plant_int, crop.residue_line[3]);
            annual_state.carry = water.carry;
            annual_state.water_stress = water.stress;
            ep = water.et;
            let surface_stock = state.event.surface.mean();
            let closing = f64::from(column.total())
                + surface_stock.retained_m
                + surface_stock.mobile_m
                + state.event.furrow.depth()
                + f64::from(pack.swe())
                + f64::from(annual_state.carry)
                + f64::from(frost.as_ref().map_or(0., frost::Frost::thaw_storage));
            let storage_change = closing - *stored_m;
            *stored_m = closing;
            if distributed {
                let h = history.as_ref().unwrap();
                let a = f64::from(area);
                let to_m3 = |v: f32| f64::from(v) * a;
                let flow = flow.as_ref().unwrap();
                let entry = rows.last().unwrap().infiltration;
                let bypass = if rows.last().unwrap().liquid == 0. {
                    throughfall
                } else {
                    0.
                };
                let et = f64::from(ep) + f64::from(es) + f64::from(er) + f64::from(water.carry)
                    - f64::from(plant_int)
                    - f64::from(residue_int);
                transfer.audit.plane(
                    (d.year, julian, index + 1),
                    a,
                    f64::from(throughfall),
                    f64::from(entry) + f64::from(bypass),
                    h.intake.iter().map(|x| x.volume()).sum(),
                    opening.mobile_m + opening.retained_m,
                    surface_stock.mobile_m + surface_stock.retained_m,
                    transit_in,
                    state.event.transit.volume(),
                    flow.water.iter().sum::<f64>() * a,
                    h.returns_m3.iter().sum(),
                    lateral_in.iter().map(|v| to_m3(v / area)).sum(),
                    to_m3(lateral),
                    deep.into(),
                    tile.into(),
                    et,
                    initial_soil,
                    audit::soil(column),
                    h.steps.len(),
                    state.event.surface.len(),
                )?;
            }
            Ok(Daily {
                history,
                flow,
                ks,
                suction,
                soil_evap: es,
                residue_evap: er,
                interception_storage: annual_state.carry,
                lai: plant.lai,
                canopy_cover: plant.cover,
                live_biomass: plant.mass,
                dead_biomass: plant.standing + plant.residue,
                irrigation,
                tailwater,
                furrow_return: if furrow_day { returnflow } else { 0. },
                nozzle_energy: if furrow.applied > 0. {
                    0.
                } else {
                    application.energy(natural)
                },
                winter_trace,
                storage_change,
                tile,
                contour,
                harvest,
                chemistry,
                erosion_frost,
                // PARAM reads the front depths after today's WINTER step.
                surface_frozen: frost.as_ref().is_some_and(frost::Frost::surface_frozen),
                frost: frost
                    .as_ref()
                    .filter(|_| pass_records)
                    .map(|f| f.pass_state(hourly_balance || fin + subsurface_runon > 0.)),
                layers: if pass_records || with_quality {
                    column.layers.clone()
                } else {
                    vec![]
                },
                snow_depth: pack.depth,
                snow_density: pack.density,
                storm_duration: if furrow_day && natural == 0. {
                    event_duration
                } else if transfer.sources.is_some() && !irs_active {
                    0.
                } else {
                    duration
                },
                post_growth_canopy_height_m: plant.height,
                surface,
                rows,
                top: column.layers[0].clone(),
                root: if active_growth {
                    prior_roots.into()
                } else {
                    root_fraction * crop.residue_line[7]
                },
                dead_root,
                buried_residue,
                ridge_height,
                canopy: prior_cover,
                age: age.into(),
                effective,
                equivalent_runoff: surface_volume / effective,
                group_forcing,
                terminating_ponds,
                duration: event_duration,
                melt: melt_event,
                q,
                upstream: upstream_volume,
                water: [
                    precip_mm,
                    q * 1000.,
                    pack.swe() * 1000.,
                    lateral * 1000.,
                    column.total() * 1000.,
                    liquid * 1000.,
                    storm * 1000.,
                    ep * 1000.,
                    (es + er) * 1000.,
                    deep * 1000.,
                    surface_runon * 1000.,
                    subsurface_runon * 1000.,
                    surface_volume / length * 1000.,
                ],
            })
        };
        planes.push(Plane {
            initial: ini,
            state,
            prepare,
            route,
        });
    }
    let mut year = 0;
    let mut julian = 0;
    let mut trace_written = false;
    let mut inverse_origin = 0.;
    let mut groundwater = 0.;
    let mut previous_base = 0.;
    let mut previous_seepage = 0.;
    let mut groundwater_rates = None;
    // Only report the single-plane configuration of the P6b experiment. Never
    // substitute the estimate into erosion, inter-OFE transfer or HBP.
    let report_peak = hourly_balance
        && !multiple_ofes
        && !irrigated
        && (reports.is_some() || (!pass_records && mode != Output::Harvest));
    let peak_header = if report_peak { ",peak_5min_mm_h" } else { "" };
    if pass_records || mode == Output::Boundary {
        if let (Some(depth), Some(base), Some(seepage)) =
            (config.igwstrd, config.bfcoeff, config.dscoeff)
        {
            groundwater = depth as f32 / 1000. * area;
            groundwater_rates = Some((base as f32, seepage as f32));
        }
        if !pass_records {
            writeln!(
                out,
                "year,day,surface_m3,lateral_m3,baseflow_m3,sediment_kg{}{}",
                if tiles { ",tile_m3" } else { "" },
                if report_peak { ",peak_5min_m3_s" } else { "" }
            )?;
        }
    } else if mode == Output::Harvest {
        writeln!(
            out,
            "ofe,simulation_year,julian_day,crop_type,operation,harvested_kg_m2"
        )?;
    } else if mode == Output::Outlet {
        writeln!(
            out,
            "simulation_year,julian_day,runoff_mm,sed_delivery_kg_m{peak_header}"
        )?;
    } else {
        writeln!(
            out,
            "ofe,simulation_year,julian_day,precipitation_mm,runoff_mm,snow_water_mm,lateral_flow_mm,soil_water_total_mm,liquid_input_mm,storm_runoff_mm,transpiration_mm,evaporation_mm,deep_percolation_mm,surface_runon_mm,subsurface_runon_mm,qofe_mm,rill_width_m,sed_leave_kg_m,peak_mm_h{}{}{peak_header}",
            if tiles || furrows {
                ",storage_change_mm,winter_trace_mm,tile_mm"
            } else {
                ""
            },
            if furrows {
                ",irrigation_mm,rain_runoff_mm,snow_runoff_mm,irrigation_runoff_mm,furrow_return_mm"
            } else if irrigated {
                ",irrigation_mm"
            } else {
                ""
            }
        )?;
    }

    let mut ledger = audit::Ledger::default();
    let mut prepared = Vec::with_capacity(planes.len());

    if let Some(hill) = reports.as_deref_mut() {
        hill.completed(0, false)?;
    }
    for (day_index, forcing_day) in forcing.daily_forcing.into_iter().enumerate() {
        let local_area =
            |i: usize| f64::from(slope.ofes[i].slplen as f32 * slope.ofes[i].fwidth as f32);
        let opening = distributed.then(|| {
            planes
                .iter()
                .enumerate()
                .map(|(i, p)| audit::stock(&p.state, local_area(i)))
                .collect::<Vec<_>>()
        });
        let final_day = day_index + 1 == climate.daily_records.len();
        // All OFEs receive the same weather. Each owns its own position in
        // that series, independently of surface and subsurface runon.
        let cold = match &climate.daily_records[day_index] {
            climate::ClimateDailyRecord::NoBreakpoint(d) => d.tmin <= 0.,
            climate::ClimateDailyRecord::Breakpoint(d) => d.tmin <= 0.,
        };
        // A supplied clock is common to connected OFEs. If any needs
        // hourly phase, integrate its exact overlaps for all of them.
        let winter = cold
            || planes.iter().any(|p| {
                p.state.pack.pending()
                    || p.state.pack.depth > 0.
                    || p.state.frost.as_ref().is_some_and(|f| f.frozen())
            });
        let mut timed = None;
        for (index, plane) in planes.iter_mut().enumerate() {
            let rain = plane.state.event.receive(&series, day_index, winter)?;
            if index == 0 {
                timed = rain;
            } else if rain != timed {
                return Err(format!(
                    "inconsistent rainfall on OFE {}, simulation day {}",
                    index + 1,
                    day_index + 1
                )
                .into());
            }
        }
        let d = &precipitation::weather(forcing_day, timed.as_ref());
        if (d.mon, d.day) == (1, 1) {
            year += 1;
            julian = 0;
        }
        julian += 1;

        trace_written |= trace == Some((year, julian));
        if trace == Some((year, julian))
            && let Some(rain) = &timed
        {
            eprintln!(
                "rain_start_s={} rain_shape_s_m_s={:?}",
                rain.start_s, rain.shape
            );
        }
        // An unfinished dose occupies the depletion scheduler through
        // its final receiving day. Fixed applications still take priority.
        let mut depletion_applied = planes
            .iter()
            .any(|p| p.state.event.sprinklers.pending() > 0.);
        for plane in &mut planes {
            let prepare = &plane.prepare;
            prepared.push(prepare(
                &mut plane.state,
                d,
                year,
                julian,
                timed.as_ref(),
                &mut depletion_applied,
            )?);
        }
        // A downstream melt can activate IRS even at the first OFE.
        // Furrow runoff follows its separate event path without overhead water.
        let receding = planes.iter().any(|p| p.state.event.furrow.depth() > 0.);
        let wet_recession = receding
            && prepared
                .iter()
                .any(|p| p.natural > 0. && p.furrow.applied == 0.);
        if wet_recession
            && (!hourly_balance
                || prepared
                    .iter()
                    .any(|p| p.weather.melt || p.contour.is_some()))
        {
            return Err(
                "rain during furrow recession requires hourly, non-contour, snow-free routing"
                    .into(),
            );
        }
        if prepared.iter().any(|p| p.furrow.applied > 0.)
            && planes.iter().any(|p| p.state.event.surface.active())
        {
            return Err("furrow supply during active timed rain routing is unsupported".into());
        }
        let irs_active = receding
            || prepared.iter().any(|day| {
                day.released_rain || day.weather.starts_irs() || day.furrow.applied > 0.
            });
        // All connected OFEs use the same transfer protocol, including
        // a dry receiver or an upstream OFE that has already drained.
        let routed = hourly_balance
            && (distributed
                || wet_recession
                || timed.is_some()
                || planes.iter().any(|p| {
                    p.state.event.surface.active() || p.state.event.transit.volume() > 0.
                }))
            && prepared.iter().all(|p| p.furrow.applied == 0.);
        let mut transfer = Transfer {
            audit: ledger,
            routed,
            ..Default::default()
        };
        let mut days: Vec<Daily> = Vec::with_capacity(planes.len());
        for (plane, input) in planes.iter_mut().zip(prepared.drain(..)) {
            let route = &plane.route;
            let day = route(
                &mut plane.state,
                input,
                timed.as_ref(),
                irs_active,
                d,
                year,
                julian,
                quality.as_ref().map(|sim| sim.stress(days.len())),
                &mut transfer,
                &mut inverse_origin,
            )?;
            if let Some(ponds) = day.terminating_ponds
                && let Some(source) = days.last_mut()
                && let Some(forcing) = source.group_forcing
                && ponds != event::multiple_ponds(&source.rows)
            {
                let mut candidate = inverse_origin;
                let (peak, _) = forcing.solve_irs(&source.rows, ponds, &mut candidate);
                source.duration = ((forcing.storm + forcing.surplus) / peak).clamp(1., 86400.);
                transfer.group_origin = Some(candidate);
            }
            days.push(day);
        }
        if let Some(opening) = opening {
            let rain = if timed.is_some() {
                series.supplied(day_index + 1)
            } else {
                d.prcp
            };
            ledger = transfer.audit;
            for (i, (p, day)) in planes.iter().zip(&days).enumerate() {
                let a = local_area(i);
                let loss = f64::from(day.tile)
                    + f64::from(day.winter_trace)
                    + (f64::from(day.water[7]) + f64::from(day.water[8]) + f64::from(day.water[9]))
                        * 0.001;
                ledger.external(opening[i], audit::stock(&p.state, a), rain * a, loss * a);
            }
            ledger.finish_day((d.year, julian, planes.len()))?;
            if final_day {
                ledger.report();
            }
        }
        if let Some(origin) = transfer.group_origin {
            inverse_origin = origin;
        }
        if !hourly_balance {
            for index in (1..days.len()).rev() {
                if days[index].upstream > 0. && days[index].q > 0. {
                    days[index - 1].duration = days[index].duration;
                }
            }
            for index in 1..days.len() {
                if days[index].upstream > 0. && days[index].q == 0. {
                    days[index].duration = days[index - 1].duration;
                }
            }
        }
        let mut chain = erosion::HourlyChain::default();
        let mut timed_chain = erosion::timed::Chain::default();
        let mut profile_length = 0.;
        let mut profile_area = 0.;
        let mut boundary = None;
        let (mut radius, mut friction, mut gradient, mut det, mut dep) = (0., 0., 0., 0., 0.);
        let mut sediment = 0.;
        let mut inflow = 0.;
        let event_day = days.iter().any(|day| day.q > 0.);
        let mut event = parquet::EventProfile::default();
        let element_day = event_day || d.day == 1 || d.day == 15;
        for (index, (day, plane)) in days.iter().zip(&mut planes).enumerate() {
            let state = &mut plane.state;
            // SOIL may reset the rill at tillage even on a dry day without IRS.
            if day.surface.rill_width_m == 0. {
                state.top_width_m = 0.;
            }
            state.rill_width_m = day.surface.rill_width_m;
            profile_length += slope.ofes[index].slplen as f32;
            let local_area = slope.ofes[index].slplen as f32 * slope.ofes[index].fwidth as f32;
            profile_area += local_area;
            let peak = if let Some(flow) = &day.flow {
                if let Some(history) = &day.history {
                    (state.rill_width_m, sediment, boundary) = timed_chain
                        .route(
                            (index + 1, day_index + 1),
                            &mut state.event.sediment,
                            &slope.ofes[index],
                            &profile.ofes[index],
                            plane.initial,
                            day,
                            flow,
                            history,
                            &mut state.top_width_m,
                            trace == Some((year, julian)),
                        )
                        .map_err(|e| {
                            format!("{e} on OFE {}, {} day {julian}", index + 1, d.year)
                        })?;
                } else if irs_active {
                    (state.rill_width_m, sediment, boundary) = chain
                        .route(
                            &slope.ofes[index],
                            &profile.ofes[index],
                            plane.initial,
                            day,
                            flow,
                            &mut state.top_width_m,
                            trace == Some((year, julian)),
                        )
                        .map_err(|e| {
                            format!("{e} on OFE {}, {} day {julian}", index + 1, d.year)
                        })?;
                }
                if transfer.routed {
                    flow.peak() * (local_area / profile_area)
                } else {
                    flow.peak() * (slope.ofes[index].slplen as f32 / profile_length)
                }
            } else if irs_active {
                (state.rill_width_m, sediment) = erosion::route(
                    &slope.ofes[index],
                    &profile.ofes[index],
                    plane.initial,
                    day,
                    inflow,
                    sediment,
                    &mut state.top_width_m,
                    &mut boundary,
                )?;
                day.q / day.duration
            } else {
                0.
            };
            if final_day && reports.is_none() && mode != Output::Daily && state.pack.swe() > 0. {
                eprintln!(
                    "hill={} ofe={} snow_water_m={}",
                    run.hillslope_id,
                    index + 1,
                    state.pack.swe()
                );
            }
            if (trace == Some((year, julian)) || final_day) && state.pack.pending() {
                state
                    .pack
                    .report(&format!("hill={} ofe={}", run.hillslope_id, index + 1));
            }
            if trace == Some((year, julian)) || (final_day && state.event.unfinished()) {
                state
                    .event
                    .report(run.hillslope_id, &mut std::io::stderr().lock())?;
            } else if final_day {
                // Completed soil additions remain reportable after the wave drains.
                let bed = state.event.sediment.deposits();
                if bed != [0.; 5] {
                    eprintln!("hill={} ofe={} bed_kg={bed:?}", run.hillslope_id, index + 1);
                }
            }
            if let Some(sim) = &mut quality {
                timed_chain.exchange.closing_water_m3 = (state.event.surface.mean().mobile_m
                    + state.event.furrow.depth())
                    * f64::from(local_area);
                sim.advance(
                    index,
                    year,
                    julian,
                    d,
                    day,
                    sediment * slope.ofes[index].fwidth,
                    day.history
                        .as_ref()
                        .map(|_| ((index + 1, day_index + 1), &timed_chain.exchange)),
                )?;
            }
            let geometry = &slope.ofes[index];
            let estimate = if report_peak {
                peakflow::estimate(day, geometry.slplen, &profile.ofes[index], irs_active)
            } else {
                None
            };
            let area_m2 = geometry.slplen * geometry.fwidth;
            if let Some(hill) = reports.as_deref_mut() {
                let date = crate::interchange::Date::new(d, julian, day_index)?;
                hill.plane(
                    date,
                    index,
                    day,
                    &slope.ofes[index],
                    &profile.ofes[index],
                    state.rill_width_m,
                    peak,
                    sediment,
                    boundary.as_ref(),
                    element_day,
                    event_day,
                    &mut event,
                )?;
                if index + 1 == days.len() {
                    if let Some(sim) = &quality {
                        hill.chemistry(date, sim, &days, climate.daily_records.len())?;
                    }
                    hill.peak(date, estimate, area_m2)?;
                    hill.outlet(date, day, sediment, boundary.as_ref(), event_day, &event)?;
                    if final_day {
                        hill.loss(day)?;
                    }
                }
            }
            inflow = f64::from(peak * day.effective);
            if pass_records || mode == Output::Boundary {
                let len = slope.ofes[index].slplen as f32;
                if let Some(b) = &boundary {
                    radius += b.radius as f32 * len;
                    friction += b.friction as f32 * len;
                    det += b.det;
                    dep += b.dep;
                }
                gradient += day.surface.slope * len;
                if index + 1 == days.len() {
                    // Anurag Srivastava's groundwater storage, baseflow and deep
                    // seepage in Forest src/contin.for. See docs/attribution.md.
                    if let Some((base, seepage)) = groundwater_rates {
                        groundwater = groundwater + transfer.recharge_volume
                            - previous_base
                            - previous_seepage;
                        previous_base = base * groundwater;
                        previous_seepage = seepage * groundwater;
                    }
                    let width = slope.ofes[index].fwidth as f32;
                    // Forest WATBAL_HOURLY, CONTIN and WSHPAS. The pass
                    // depth applies to the active length, while volume
                    // already includes that length exactly once.
                    let runoff = if day.contour.is_some() {
                        day.q
                    } else {
                        day.equivalent_runoff
                    };
                    // SLOSS uses the input field width in double precision.
                    let sediment_width = if hourly_balance {
                        slope.ofes[index].fwidth
                    } else {
                        f64::from(width)
                    };
                    let (volume, lateral, mass) = transfer.outlet(sediment_width, sediment);
                    let event = volume > 0.;
                    if pass_records {
                        let length = slope.ofes.iter().map(|p| p.slplen as f32).sum::<f32>();
                        let mann =
                            (friction / length * (radius / length).cbrt() / (8. * 9.807)).sqrt();
                        // An admitted return or dry-day recession can have
                        // no rain duration. Use the outlet rectangle in that
                        // case. SRC3 retains zero storm time for pure return.
                        let support = if day.storm_duration > 0. {
                            day.storm_duration
                        } else {
                            day.duration
                        };
                        let return_only = transfer.sources.is_some() && transfer.storm_volume == 0.;
                        let tcs = if event && runoff > 0. && support > 0. && gradient > 0. {
                            0.0216
                                * (day.contour.map_or(length, |row| row.length) * mann).powf(0.75)
                                / ((runoff / support * 3.6e6).powf(0.25)
                                    * (gradient / length).powf(0.375))
                        } else {
                            0.
                        };
                        let fractions = boundary.as_ref().map_or([0.; 5], |b| b.fractions);
                        let mut r = hbp::Record {
                            hourly: day
                                .flow
                                .as_ref()
                                .filter(|_| hourly_balance && event && !forest_sources)
                                .map(|flow| {
                                    let total: f64 = flow.water.iter().sum();
                                    let volumes = flow.water.map(|q| q / total * f64::from(volume));
                                    let masses = if day.history.is_some() {
                                        timed_chain.hourly_kg
                                    } else {
                                        chain.exports().map(|x| x * sediment_width)
                                    };
                                    (volumes, masses)
                                }),
                            runoff_m: if event { runoff } else { 0. },
                            tile_volume: transfer.tile_volume,
                            year: d.year,
                            day: julian as u16,
                            flux: crate::pass_day::HillDay {
                                intervals: None,
                                hourly: None,
                                sources: transfer.sources.take(),
                                surface: volume,
                                lateral,
                                base: previous_base,
                                duration: if return_only {
                                    day.storm_duration
                                } else {
                                    support
                                },
                                peak: if event && peak == 0. && support > 0. {
                                    volume / support
                                } else {
                                    peak * area
                                },
                                classes: fractions.map(|f| f * mass),
                            },
                            seep: previous_seepage,
                            tcs,
                            fractions,
                            area,
                            det,
                            // Forest SRC3 reports signed deposition. The hourly HBP
                            // contract reports its magnitude (SC-INFILE-HBP-001).
                            dep: if forest_sources { -dep } else { dep },
                        };
                        if pass_id.is_some() || !run.panel.is_empty() {
                            if let Some((water, _)) = &r.hourly {
                                let mut rows = if day.history.is_some() {
                                    timed_chain
                                        .arrivals
                                        .take()
                                        .ok_or("missing timed departures")?
                                } else {
                                    chain.arrivals(&days, &slope.ofes, sediment_width)
                                };
                                for (bins, &volume) in
                                    rows.chunks_exact_mut(hourly::PER_HOUR).zip(water)
                                {
                                    let sum = bins.iter().map(|r| r[0]).sum::<f64>();
                                    if sum > 0. {
                                        for bin in bins {
                                            bin[0] *= volume / sum;
                                        }
                                    } else if volume > 0. {
                                        return Err("missing interval discharge".into());
                                    }
                                }
                                r.flux.intervals = Some(rows);
                            }
                        }
                        if let Some(hill) = reports.as_deref_mut() {
                            hill.pass(
                                crate::interchange::Date::new(d, julian, day_index)?,
                                &r,
                                day.history.is_some(),
                            )?;
                        }
                        if pass_id.is_some() {
                            if day.history.is_some() && !forest_sources {
                                r.det = timed_chain.completed(det, dep)?;
                            }
                            diam = erosion::particles(&day.top)?.map(|p| p.dia_m as f32 as f64);
                            let state = hbp::states(&days, groundwater);
                            writer.append(&r, &state, climate.metadata.ibyear, r.day)?;
                            // Pad only a common year, after its last real date.
                            if julian == 365 && (d.mon, d.day) == (12, 31) {
                                writer.append(&r, &state, climate.metadata.ibyear, 366)?;
                            }
                        }
                    } else {
                        write!(
                            out,
                            "{},{julian},{volume},{lateral},{previous_base},{mass}",
                            d.year
                        )?;
                        if tiles {
                            write!(out, ",{}", transfer.tile_volume)?;
                        }
                        if report_peak {
                            peakflow::write_cell(out, estimate.map(|p| p.discharge(area_m2)))?;
                        }
                        writeln!(out)?;
                    }
                }
                continue;
            }
            if mode == Output::Harvest {
                if let Some((crop, operation, mass)) = day.harvest {
                    writeln!(
                        out,
                        "{},{year},{julian},{crop},{operation},{mass}",
                        index + 1
                    )?;
                }
                continue;
            }
            if mode == Output::Outlet {
                if event_day && index + 1 == days.len() {
                    write!(out, "{year},{julian},{},{}", day.water[1], sediment)?;
                    if report_peak {
                        peakflow::write_cell(out, estimate.map(peakflow::Peak::mm_h))?;
                    }
                    writeln!(out)?;
                }
                continue;
            }
            if mode == Output::Element && !element_day {
                continue;
            }
            write!(out, "{},{year},{julian}", index + 1)?;
            // Scheduled CONTIN rows print rain after winter partitioning.
            // SEDOUT event rows and daily WAT use total precipitation.
            let mut water = day.water;
            if mode == Output::Element && !event_day && day.melt {
                water[0] = 0.;
            }
            for value in water {
                write!(out, ",{}", value)?;
            }
            write!(out, ",{},{},{}", state.rill_width_m, sediment, peak * 3.6e6)?;
            if tiles || furrows {
                write!(
                    out,
                    ",{},{},{}",
                    day.storage_change * 1000.,
                    day.winter_trace * 1000.,
                    day.tile * 1000.
                )?;
            }
            if irrigated {
                write!(out, ",{}", day.irrigation * 1000.)?;
                if furrows {
                    let [rain, snow, irr] = irrigation::partition(
                        day.q,
                        day.tailwater,
                        day.furrow_return,
                        day.melt && day.water[5] > 0.,
                    );
                    write!(
                        out,
                        ",{},{},{},{}",
                        rain * 1000.,
                        snow * 1000.,
                        irr * 1000.,
                        day.furrow_return * 1000.
                    )?;
                }
            }
            if report_peak {
                peakflow::write_cell(out, estimate.map(peakflow::Peak::mm_h))?;
            }
            writeln!(out)?;
        }
        if let Some(hill) = reports.as_deref_mut() {
            hill.completed(day_index + 1, final_day)?;
        }
    }
    if let Some(sim) = quality {
        sim.finish()?;
    }
    if let Some(id) = pass_id {
        writer.finish(
            out,
            id,
            &format!("H{id}.hbp"),
            cli,
            climate.metadata.ibyear,
            slope.ofes.len() as u16,
            area,
            diam,
            &run.panel,
        )?;
    }
    if trace.is_some() && !trace_written {
        return Err("trace date is outside the simulation".into());
    }
    Ok(())
}

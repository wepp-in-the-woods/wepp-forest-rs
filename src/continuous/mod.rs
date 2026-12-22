//! Continuous Forest hillslope.
mod annual;
mod audit;
pub mod channel_water;
mod contour;
mod daily_et;
mod driver;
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

impl Transfer {
    // WATBAL_HOURLY adds SURDRA at the toe after the soil update.
    // A routed receiver gets it only on the surface. Stable ordering
    // leaves direct discharge first at shared endpoints.
    fn post_hourly(
        &mut self,
        area: f32,
        lateral: [f32; 24],
        returns: [f32; 24],
        history: Option<&mut hourly::History>,
    ) {
        self.hourly_volume = lateral;
        self.hourly_return_volume = returns.map(|depth| depth * area);
        if let Some(history) = history {
            history.returns_m3 = returns.map(|v| f64::from(v) * f64::from(area));
            if self.routed {
                let direct = self.arrivals.len();
                for (h, &return_m3) in history.returns_m3.iter().enumerate() {
                    if return_m3 > 0. {
                        self.arrivals.push(wave::Arrival {
                            at_s: (h + 1) as f64 * hourly::HOUR,
                            direct_m3: 0.,
                            return_m3,
                        });
                    }
                }
                if self.arrivals.len() > direct {
                    self.arrivals.sort_by(|a, b| a.at_s.total_cmp(&b.at_s));
                }
            }
        }
    }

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
    reports: Option<&mut parquet::Hill>,
) -> Result<(), Box<dyn Error>> {
    let distributed = match std::env::var_os("WEPP_DISTRIBUTED") {
        None => false,
        Some(v) if v == "1" => true,
        _ => return Err("set WEPP_DISTRIBUTED=1 or unset it".into()),
    };
    driver::simulate(path, run, trace, mode, out, reports, distributed)
}

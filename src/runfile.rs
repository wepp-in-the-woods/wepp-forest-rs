//! Forest v1. Adapted from the hillslope and watershed run-file contracts
//! in openWEPP ce22bcd2. A run has exactly one schema and one input root.
use openwepp_input_contract::parsers::{frost, gwcoeff, pmetpara, snow};
use serde::{Deserialize, de::DeserializeOwned};
use std::{error::Error, fs, path::Path};

type Result<T> = std::result::Result<T, Box<dyn Error>>;
pub use openwepp_input_contract::parsers::hbp::Constituent;
const POLLUTANTS: &str = "wepp-forest-pollutants-v1";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Panel {
    schema: String,
    constituent: Vec<Constituent>,
}

fn panel(path: &Path) -> Result<Vec<Constituent>> {
    let source = fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut input: Panel = toml::from_str(&source)
        .map_err(|e| format!("{}: expected TOML {POLLUTANTS}.\n{e}", path.display()))?;
    if input.schema != POLLUTANTS {
        return Err(format!("{}: expected {POLLUTANTS}", path.display()).into());
    }
    input.constituent.sort_unstable_by(|a, b| a.id.cmp(&b.id));
    openwepp_input_contract::parsers::hbp::validate_panel(&input.constituent)
        .map_err(|e| format!("{}: {e}", path.display()))?;
    Ok(input.constituent)
}

pub fn same_panel(a: &[Constituent], b: &[Constituent]) -> bool {
    a.iter()
        .map(|c| (&c.id, &c.name))
        .eq(b.iter().map(|c| (&c.id, &c.name)))
}

pub const VERSION: u32 = 1;
pub const RECHARGE_WATERSHED: &str = "wepp-forest-watershed-runfile-v3";
pub const RECHARGE_HILL: &str = "wepp-forest-hillslope-runfile-v2";
pub const HILLSLOPE: &str = "wepp-forest-hillslope-runfile-v1";
pub const WATERSHED: &str = "wepp-forest-watershed-runfile-v1";

fn read<T: DeserializeOwned>(file: &Path, schema: &str) -> Result<T> {
    let source = fs::read_to_string(file).map_err(|e| format!("{}: {e}", file.display()))?;
    toml::from_str(&source).map_err(|e| format!(
        "{}: expected TOML {schema}. Convert positional controls with tools/convert_run.py.\n{e}",file.display()).into())
}

fn check_header(schema: &str, expected: &str, name: &str, units: &str, years: i32) -> Result<()> {
    if schema != expected {
        return Err(format!("expected schema {expected}, got {schema}").into());
    }
    if name.trim().is_empty() || units != "metric" || years < 1 {
        return Err("require a nonempty run_name, metric unit_system and positive years".into());
    }
    Ok(())
}

fn paths(names: &[&str]) -> Result<()> {
    if names
        .iter()
        .any(|n| n.trim().is_empty() || n.contains('\0'))
    {
        return Err("input paths must be nonempty and contain no NUL".into());
    }
    Ok(())
}

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Balance {
    Hourly,
    Daily,
}

#[derive(Clone, Copy, Default, Deserialize, Debug, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum SubsurfaceSolver {
    #[default]
    D6,
    HsbSemiImplicit,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Hillslope {
    schema: String,
    run_name: String,
    unit_system: String,
    pub hillslope_id: i32,
    pub years: i32,
    pub water_balance: Balance,
    #[serde(default = "distributed_default")]
    pub distributed_hydrology: bool,
    #[serde(default)]
    pub subsurface_solver: SubsurfaceSolver,
    #[serde(default)]
    rock_fragment_porosity: Option<bool>,
    pub inputs: HillInputs,
    #[serde(skip)]
    pub panel: Vec<Constituent>,
    pub water_quality: Option<WaterQuality>,
    #[serde(default)]
    pub outputs: HillOutputs,
}

#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub struct HillOutputs {
    #[serde(default)]
    pub totalwatsed3: bool,
    pub pass: Option<String>,
    #[serde(default)]
    pub format: HillFormat,
    #[serde(default)]
    pub csv_view: CsvView,
    pub pass_layout: Option<HillLayout>,
}
#[derive(Clone, Copy, Default, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum CsvView {
    #[default]
    Daily,
    Element,
    Boundary,
    Outlet,
    Harvest,
}

#[derive(Clone, Copy, Default, Deserialize, Debug, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum HillLayout {
    #[default]
    Standard,
    ForestSources,
    IntervalRecharge,
}

// Keep legacy watershed parsing closed to the new hill layout.
#[derive(Clone, Copy, Default, Deserialize, Debug, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum PassLayout {
    #[default]
    Standard,
    ForestSources,
}

impl PassLayout {
    pub fn event_layout(self) -> openwepp_input_contract::parsers::hbp::EventLayout {
        use openwepp_input_contract::parsers::hbp::EventLayout;
        match self {
            Self::Standard => EventLayout::HourlySurfaces,
            Self::ForestSources => EventLayout::ForestSources,
        }
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WaterQuality {
    pub config: String,
    pub budget: Option<String>,
    pub layers: Option<String>,
    pub carbon: Option<String>,
    pub surface: Option<String>,
}

#[derive(Deserialize, Default)]
#[serde(rename_all = "lowercase")]
pub enum HillFormat {
    #[default]
    Parquet,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct HillInputs {
    pub pollutants: Option<String>,
    pub management: String,
    pub slope: String,
    pub climate: String,
    // Omission allows embedded hourly air to take precedence over daily reconstruction.
    pub hourly_temperature: Option<HourlyTemperature>,
    #[serde(default)]
    pub rain_events: Vec<RainEvent>,
    pub soil: String,
    pub pmetpara: Option<String>,
    pub gwcoeff: Option<String>,
    pub frost: Option<String>,
    pub snow: Option<Snow>,
    pub irrigation: Option<Irrigation>,
    pub rap: Option<Rap>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RainEvent {
    pub start_day: usize,
    pub start_s: f64,
    pub duration_s: f64,
    pub depth_mm: f64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Rap {
    pub cover: String,
    pub firedate: Option<String>,
    #[serde(default)]
    pub simulated_fire: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Irrigation {
    pub furrow_transport: Option<FurrowTransport>,
    pub system: System,
    pub fixed: Option<String>,
    pub depletion: Option<String>,
}

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum FurrowTransport {
    Mixed,
    Spatial,
}

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum System {
    Sprinkler,
    Furrow,
}

fn distributed_default() -> bool {
    true
}

impl Hillslope {
    pub fn rock_fragment_porosity(&self) -> bool {
        self.rock_fragment_porosity
            .unwrap_or(self.distributed_hydrology)
    }

    pub fn recharge(&self) -> bool {
        self.schema == RECHARGE_HILL
    }

    pub fn read(file: &Path) -> Result<Self> {
        let mut run: Self = read(file, HILLSLOPE)?;
        // A schema change is explicit. Never reinterpret a v1 project as recharge.
        let expected = if run.recharge() {
            if run
                .outputs
                .pass_layout
                .is_some_and(|v| v != HillLayout::IntervalRecharge)
            {
                return Err("hillslope v2 requires interval_recharge".into());
            }
            RECHARGE_HILL
        } else {
            if run.outputs.pass_layout == Some(HillLayout::IntervalRecharge) {
                return Err("interval_recharge requires hillslope v2".into());
            }
            HILLSLOPE
        };
        check_header(
            &run.schema,
            expected,
            &run.run_name,
            &run.unit_system,
            run.years,
        )?;
        let i = &run.inputs;
        if run.recharge()
            && (!run.distributed_hydrology
                || run.outputs.pass.is_none()
                || run.outputs.totalwatsed3
                || i.gwcoeff.is_some()
                || i.pollutants.is_some()
                || run.water_quality.is_some())
        {
            return Err("interval_recharge requires distributed hourly hydrology, a pass destination and no gwcoeff, pollutants, water_quality or totalwatsed3".into());
        }
        check_snow_precision(i.snow.as_ref(), run.distributed_hydrology)?;
        paths(&[&i.management, &i.slope, &i.climate, &i.soil])?;
        if run.distributed_hydrology
            && (run.water_balance != Balance::Hourly || i.irrigation.is_some())
        {
            return Err(format!(
                "{}: distributed_hydrology requires hourly water_balance without irrigation. Set distributed_hydrology = false for standard hydrology",
                file.display()
            )
            .into());
        }
        if run.subsurface_solver == SubsurfaceSolver::HsbSemiImplicit && !run.distributed_hydrology
        {
            return Err(format!(
                "{}: subsurface_solver = \"hsb_semi_implicit\" requires distributed_hydrology = true",
                file.display()
            )
            .into());
        }
        if let Some(ir) = &i.irrigation {
            if ir.system != System::Furrow && ir.furrow_transport.is_some() {
                return Err("furrow_transport requires furrow irrigation".into());
            }
            if ir.fixed.is_none() && ir.depletion.is_none() {
                return Err("inputs.irrigation requires fixed or depletion".into());
            }
            for path in ir.fixed.iter().chain(&ir.depletion) {
                paths(&[path])?;
            }
        }
        if let Some(rap) = &i.rap {
            paths(&[&rap.cover])?;
            if let Some(date) = &rap.firedate {
                paths(&[date])?;
            }
        }
        if let Some(wq) = &run.water_quality {
            paths(&[&wq.config])?;
            let mut outputs = std::collections::HashSet::new();
            if wq.budget.is_none() {
                outputs.insert(Path::new(&wq.config).with_extension("wq.csv"));
            }
            for name in [&wq.budget, &wq.layers, &wq.carbon, &wq.surface]
                .into_iter()
                .flatten()
            {
                paths(&[name])?;
                if !outputs.insert(std::path::PathBuf::from(name)) {
                    return Err("water_quality outputs must have distinct paths".into());
                }
            }
        }
        if run.hillslope_id <= 0 {
            return Err("hillslope_id must be positive".into());
        }
        let pass = format!("H{}.hbp", run.hillslope_id);
        if run.outputs.pass.as_ref().is_some_and(|p| p != &pass) {
            return Err(format!("outputs.pass must be {pass} for this hillslope_id").into());
        }
        if let Some(name) = &i.pollutants {
            paths(&[name])?;
            run.panel = panel(&file.parent().unwrap_or(Path::new(".")).join(name))?;
        }
        Ok(run)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Watershed {
    schema: String,
    run_name: String,
    unit_system: String,
    pub years: i32,
    pub inputs: WatershedInputs,
    #[serde(default)]
    pub routing: Routing,
    #[serde(default)]
    pub outputs: WatershedOutputs,
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum SedimentMode {
    #[default]
    Auto,
    Daily,
    Runoff,
    Hourly,
}

#[derive(Clone, Copy, Default, PartialEq, Debug, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SourceSampling {
    #[default]
    Point,
    IntervalAverage,
}

#[derive(Deserialize, Default)]
#[serde(default, deny_unknown_fields)]
pub struct Routing {
    pub source_sampling: SourceSampling,
    pub sediment_mode: Option<SedimentMode>,
    pub trace_hillslope_sediment: bool,
    pub hillslope_event_threshold_kg: f64,
}

#[derive(Deserialize, Default, Clone, Copy)]
#[serde(default, deny_unknown_fields)]
pub struct ChannelTrace {
    pub mc4: bool,
    pub sediment: bool,
    pub frost: bool,
    pub recession: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WatershedInputs {
    pub pass_layout: Option<PassLayout>,
    pub structure: String,
    pub channel: String,
    pub chaninp: String,
    pub management: String,
    pub slope: String,
    pub climate: String,
    // Omission allows embedded hourly air to take precedence over daily reconstruction.
    pub hourly_temperature: Option<HourlyTemperature>,
    pub soil: String,
    pub pmetpara: Option<String>,
    pub gwcoeff: Option<String>,
    pub frost: Option<String>,
    pub snow: Option<Snow>,
    pub channel_sediment: Option<ExchangeParameters>,
    pub r3_response: Option<R3Response>,
    pub hillslopes_block: Vec<Pass>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pass {
    pub hillslope_id: i32,
    pub pass_file: String,
}

#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub struct WatershedOutputs {
    #[serde(default)]
    pub format: Format,
    #[serde(default)]
    pub trace: ChannelTrace,
    #[serde(default)]
    pub outlet_timing: bool,
    #[serde(default)]
    pub channel_sediment: Reports,
}

#[derive(Deserialize, Default, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Format {
    #[default]
    Parquet,
    Text,
}

#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub struct Reports {
    pub budget: Option<String>,
    pub storage: Option<String>,
    pub steps: Option<String>,
}
impl Reports {
    pub fn requested(&self) -> bool {
        self.budget.is_some() || self.storage.is_some() || self.steps.is_some()
    }
    fn validate(&self) -> Result<()> {
        let mut seen = std::collections::HashSet::new();
        for name in self.budget.iter().chain(&self.storage).chain(&self.steps) {
            if !name.ends_with(".csv")
                || name.len() <= 4
                || name.contains(['/', '\\', ':', '\0'])
                || name.eq_ignore_ascii_case("water_events.csv")
                || !seen.insert(name.to_ascii_lowercase())
            {
                return Err(format!("expected distinct, unreserved .csv file names in outputs.channel_sediment, got {name}").into());
            }
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ExchangeParameters {
    #[serde(rename = "settling_factor")]
    pub settling: f64,
    #[serde(rename = "remobilization_share")]
    pub release_share: f64,
}
impl Default for ExchangeParameters {
    fn default() -> Self {
        Self {
            settling: 1.,
            release_share: 1.,
        }
    }
}
impl ExchangeParameters {
    fn validate(&self) -> Result<()> {
        if !self.settling.is_finite()
            || self.settling < 0.
            || !(0.0..=1.).contains(&self.release_share)
        {
            return Err(
                "expected finite settling_factor >= 0 and remobilization_share between 0 and 1"
                    .into(),
            );
        }
        Ok(())
    }
}

/// Optional modifiers of R3 pickup and settling. All parameters are dimensionless.
#[derive(Clone, Copy, Debug, PartialEq, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct R3Response {
    pub loose_critical_ratio: f64,
    pub onset_ratio: f64,
    pub pickup_limit_ratio: f64,
    pub settling_exponent: f64,
}

impl Default for R3Response {
    fn default() -> Self {
        Self {
            loose_critical_ratio: 1.,
            onset_ratio: 1.,
            pickup_limit_ratio: 1.,
            settling_exponent: 0.,
        }
    }
}

impl R3Response {
    fn validate(self) -> Result<()> {
        if !(0.0..=1.).contains(&self.loose_critical_ratio) {
            return Err("inputs.r3_response.loose_critical_ratio must be between 0 and 1".into());
        }
        if !self.onset_ratio.is_finite() || self.onset_ratio <= 0. {
            return Err("inputs.r3_response.onset_ratio must be finite and positive".into());
        }
        if !self.pickup_limit_ratio.is_finite() || self.pickup_limit_ratio < 0. {
            return Err(
                "inputs.r3_response.pickup_limit_ratio must be finite and nonnegative".into(),
            );
        }
        if !self.settling_exponent.is_finite() || self.settling_exponent < 0. {
            return Err(
                "inputs.r3_response.settling_exponent must be finite and nonnegative".into(),
            );
        }
        Ok(())
    }

    pub fn active(self) -> bool {
        self.loose_critical_ratio != 1.
            || self.pickup_limit_ratio != 1.
            || self.settling_exponent != 0.
    }

    /// Multipliers for loose pickup demand and effective settling area.
    /// Use the same stress units for both inputs. This changes neither
    /// substrate critical stress nor the threshold for loose entrainment.
    pub fn factors(self, shear: f64, critical: f64) -> (f64, f64) {
        let onset = critical * self.onset_ratio;
        if !self.active() || shear <= onset {
            return (1., 1.);
        }
        let ratio = onset / shear;
        let pickup = if self.pickup_limit_ratio == 1. {
            1.
        } else {
            ratio + (1. - ratio) * self.pickup_limit_ratio
        };
        (pickup, ratio.powf(self.settling_exponent))
    }
}

impl Watershed {
    pub fn recharge(&self) -> bool {
        self.schema == RECHARGE_WATERSHED
    }

    pub fn read(file: &Path) -> Result<Self> {
        let mut run: Self = read(file, WATERSHED)?;
        let expected = if run.recharge() {
            if run.inputs.gwcoeff.is_some()
                || run.inputs.pass_layout.is_some()
                || run.routing.sediment_mode.is_some()
                || run.outputs.format != Format::Parquet
            {
                return Err("recharge requires Parquet with no gwcoeff, pass_layout or sediment_mode override".into());
            }
            RECHARGE_WATERSHED
        } else {
            WATERSHED
        };
        check_header(
            &run.schema,
            expected,
            &run.run_name,
            &run.unit_system,
            run.years,
        )?;
        let threshold = run.routing.hillslope_event_threshold_kg;
        if !threshold.is_finite() || threshold < 0. {
            return Err(
                "routing.hillslope_event_threshold_kg must be finite and nonnegative".into(),
            );
        }
        let i = &mut run.inputs;
        check_snow_precision(i.snow.as_ref(), false)?;
        paths(&[
            &i.structure,
            &i.channel,
            &i.chaninp,
            &i.management,
            &i.slope,
            &i.climate,
            &i.soil,
        ])?;
        if let Some(p) = i.channel_sediment {
            p.validate()?;
        }
        if let Some(response) = i.r3_response {
            response.validate()?;
        }
        if i.pass_layout == Some(PassLayout::ForestSources) {
            if !matches!(
                run.routing.sediment_mode.unwrap_or_default(),
                SedimentMode::Auto | SedimentMode::Daily
            ) {
                return Err("forest_sources passes require daily sediment".into());
            }
            run.routing.sediment_mode = Some(SedimentMode::Daily);
        }
        run.outputs.channel_sediment.validate()?;
        i.hillslopes_block.sort_unstable_by_key(|h| h.hillslope_id);
        if i.hillslopes_block.is_empty() {
            return Err("missing hillslope passes".into());
        }
        for (index, h) in i.hillslopes_block.iter().enumerate() {
            if h.hillslope_id as usize != index + 1 {
                return Err("hillslope_id must occur exactly once for each ID from 1 through the pass count".into());
            }
            paths(&[&h.pass_file])?;
        }
        Ok(run)
    }
}

// Forest melt.for includes this reflected fraction in its 0.0607 coefficient.
const fn forest_snow_albedo() -> f64 {
    0.50
}

fn read_albedo<'de, D: serde::Deserializer<'de>>(input: D) -> std::result::Result<f64, D::Error> {
    let value = f64::deserialize(input)?;
    if !(0.0..=1.0).contains(&value) {
        return Err(serde::de::Error::custom(
            "inputs.snow.albedo must be a finite fraction from 0 to 1",
        ));
    }
    Ok(value)
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum HourlyTemperature {
    #[default]
    Smoothed,
    LegacyHrtmp,
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum PrecipitationPhase {
    LegacyRst,
    #[default]
    HarderPomeroyHourly,
}

#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SnowpackModel {
    LegacyForest,
    #[default]
    SingleLayerHourly,
}

// Forest SNOWD bounds bulk density. Use the same ceiling for fresh input.
pub(crate) const MAX_FRESH_KG_M3: f64 = 522.;

fn check_snow_precision(snow: Option<&Snow>, distributed: bool) -> Result<()> {
    if let Some(s) = snow
        && s.snowpack_model == SnowpackModel::SingleLayerHourly
    {
        // The new-volume calculation multiplies water by this specific volume.
        let representable = if distributed {
            (1000. / s.newsnw).is_finite()
        } else {
            (1000. / s.newsnw as f32).is_finite()
        };
        if !representable {
            return Err("inputs.snow.fresh_snow_density_kg_m3 cannot represent fresh volume in the selected water precision".into());
        }
    }
    Ok(())
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct SnowTable {
    snowpack_model: Option<SnowpackModel>,
    compaction_rate_multiplier: Option<f64>,
    #[serde(alias = "rain_snow_threshold_c")]
    rst: Option<f64>,
    #[serde(alias = "fresh_snow_density_kg_m3")]
    newsnw: Option<f64>,
    #[serde(alias = "settling_density_threshold_kg_m3")]
    ssd: Option<f64>,
    #[serde(default = "forest_snow_albedo", deserialize_with = "read_albedo")]
    albedo: f64,
    precipitation_phase: Option<PrecipitationPhase>,
    #[serde(default)]
    hp_phase_temperature_offset_c: f64,
}

#[derive(Clone, Deserialize)]
#[serde(try_from = "SnowTable")]
pub struct Snow {
    pub(crate) rst: f64,
    pub(crate) newsnw: f64,
    pub(crate) ssd: f64,
    pub(crate) albedo: f64,
    pub snowpack_model: SnowpackModel,
    pub compaction_rate_multiplier: f64,
    pub precipitation_phase: PrecipitationPhase,
    pub hp_phase_temperature_offset_c: f64,
}

impl Snow {
    pub(crate) fn solar_ratio(&self) -> f32 {
        ((1. - self.albedo) / (1. - forest_snow_albedo())) as f32
    }
}

impl From<snow::SnowParseOutput> for Snow {
    fn from(parsed: snow::SnowParseOutput) -> Self {
        Self {
            rst: parsed.rst,
            newsnw: parsed.newsnw,
            ssd: parsed.ssd,
            albedo: forest_snow_albedo(),
            snowpack_model: SnowpackModel::default(),
            compaction_rate_multiplier: 1.,
            precipitation_phase: PrecipitationPhase::default(),
            hp_phase_temperature_offset_c: 0.,
        }
    }
}

impl TryFrom<SnowTable> for Snow {
    type Error = Box<dyn Error>;

    fn try_from(s: SnowTable) -> Result<Self> {
        if !s.hp_phase_temperature_offset_c.is_finite() {
            return Err("inputs.snow.hp_phase_temperature_offset_c must be finite".into());
        }
        // The N5 "both" pairing is mandatory for Harder–Pomeroy.
        // A legacy phase request alone restores the historical pair.
        let precipitation_phase = s.precipitation_phase.unwrap_or_default();
        let snowpack_model = match (precipitation_phase, s.snowpack_model) {
            (PrecipitationPhase::HarderPomeroyHourly, Some(SnowpackModel::LegacyForest)) =>
                return Err("harder_pomeroy_hourly requires single_layer_hourly. For legacy_forest set inputs.snow.precipitation_phase = 'legacy_rst'".into()),
            (PrecipitationPhase::LegacyRst, None) => SnowpackModel::LegacyForest,
            (_, model) => model.unwrap_or_default(),
        };
        if snowpack_model == SnowpackModel::SingleLayerHourly {
            if s.ssd.is_some() {
                return Err("inputs.snow.ssd (settling_density_threshold_kg_m3) requires legacy_forest. Remove it for single_layer_hourly or select legacy_rst with the legacy pack".into());
            }
            let defaults = snow(None)?;
            let newsnw = s.newsnw.unwrap_or(defaults.newsnw);
            if !(newsnw > 0. && newsnw <= MAX_FRESH_KG_M3) {
                return Err(
                    "inputs.snow.fresh_snow_density_kg_m3 must be positive and at most 522".into(),
                );
            }
            let rst = s.rst.unwrap_or(defaults.rst);
            if !rst.is_finite() {
                return Err("inputs.snow.rain_snow_threshold_c must be finite".into());
            }
            let multiplier = s
                .compaction_rate_multiplier
                .unwrap_or(defaults.compaction_rate_multiplier);
            if !multiplier.is_finite() || multiplier <= 0. {
                return Err(
                    "inputs.snow.compaction_rate_multiplier must be finite and positive".into(),
                );
            }
            return Ok(Self {
                snowpack_model,
                compaction_rate_multiplier: multiplier,
                newsnw,
                rst,
                albedo: s.albedo,
                precipitation_phase,
                hp_phase_temperature_offset_c: s.hp_phase_temperature_offset_c,
                ..defaults
            });
        }
        if s.compaction_rate_multiplier.is_some() {
            return Err(
                "inputs.snow.compaction_rate_multiplier requires single_layer_hourly".into(),
            );
        }
        // Selecting a phase model alone inherits the same Forest parameters
        // as an omitted table. Never silently complete a partial parameter set.
        let params = match (s.rst, s.newsnw, s.ssd) {
            (None, None, None) => snow(None)?,
            (Some(rst), Some(newsnw), Some(ssd)) => {
                if !rst.is_finite()
                    || !newsnw.is_finite()
                    || !ssd.is_finite()
                    || newsnw <= 0.
                    || ssd <= 0.
                {
                    return Err(
                        "inputs.snow requires finite rst and positive finite newsnw and ssd".into(),
                    );
                }
                snow::parse_snow_from_str(
                    &format!("{rst}\n{newsnw}\n{ssd}"),
                    snow::SnowParseOptions {
                        mode: snow::ParseMode::Compatibility,
                    },
                )?
                .into()
            }
            _ => return Err("inputs.snow requires rst, newsnw and ssd together".into()),
        };
        Ok(Self {
            albedo: s.albedo,
            precipitation_phase,
            hp_phase_temperature_offset_c: s.hp_phase_temperature_offset_c,
            snowpack_model,
            ..params
        })
    }
}

pub(crate) fn snow(s: Option<&Snow>) -> Result<Snow> {
    if let Some(s) = s {
        return Ok(s.clone());
    }
    let options = snow::SnowParseOptions {
        mode: snow::ParseMode::Compatibility,
    };
    Ok(snow::parse_snow_file("", options)?.into())
}

// The pinned parsers expose the Forest defaults through their missing-file
// branches. An empty OS path cannot name a file. Never probe the run directory
// for implicit sidecars. Explicit paths must read successfully.
fn optional(dir: &Path, name: Option<&str>) -> Result<Option<String>> {
    name.map(|name| {
        paths(&[name])?;
        let path = dir.join(name);
        fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()).into())
    })
    .transpose()
}
pub(crate) fn pm(dir: &Path, name: Option<&str>) -> Result<pmetpara::PmetparaFile> {
    let options = pmetpara::PmetparaParseOptions {
        mode: pmetpara::ParseMode::Compatibility,
        require_sidecar: false,
    };
    Ok(match optional(dir, name)? {
        Some(text) => pmetpara::parse_pmetpara_from_str(&text, options)?,
        None => pmetpara::parse_pmetpara_file("", options)?,
    })
}
pub fn groundwater(dir: &Path, name: Option<&str>) -> Result<gwcoeff::GwcoeffFile> {
    let options = gwcoeff::GwcoeffParseOptions::compatibility();
    Ok(match optional(dir, name)? {
        Some(text) => gwcoeff::parse_gwcoeff_from_str(&text, options)?,
        None => gwcoeff::parse_gwcoeff_from_path("", options)?,
    })
}
pub(crate) fn frost(dir: &Path, name: Option<&str>) -> Result<frost::FrostParseOutput> {
    let mode = frost::ParseMode::Compatibility;
    Ok(match optional(dir, name)? {
        Some(text) => frost::parse_frost_from_str(&text, mode)?,
        None => frost::FrostParseOutput::defaults_for_missing_file(mode),
    })
}

/// A standalone export selects contributors by native identity only.
pub(crate) fn report_selection(path: &Path) -> Result<std::collections::BTreeSet<i32>> {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Selection {
        schema: String,
        wepp_ids: Vec<i32>,
    }
    const SCHEMA: &str = "wepp-forest-totalwatsed3-subset-v1";
    let selection: Selection = read(path, SCHEMA)?;
    if selection.schema != SCHEMA
        || selection.wepp_ids.is_empty()
        || selection.wepp_ids.iter().any(|id| *id <= 0)
    {
        return Err("expected a nonempty WEPP hillslope selection".into());
    }
    Ok(selection.wepp_ids.into_iter().collect())
}

#[cfg(test)]
mod response_checks {
    use super::R3Response;

    #[test]
    fn pickup_and_settling_change_continuously_above_onset() {
        let response = R3Response {
            pickup_limit_ratio: 2.,
            settling_exponent: 2.,
            onset_ratio: 0.5,
            ..Default::default()
        };
        assert_eq!(response.factors(1.0_f64.next_down(), 2.), (1., 1.));
        assert_eq!(response.factors(1., 2.), (1., 1.));
        let (pickup, settling) = response.factors(1.0_f64.next_up(), 2.);
        assert!(pickup > 1. && settling < 1.);
        assert_eq!(response.factors(2., 2.), (1.5, 0.25));
    }

    #[test]
    fn runfile_defaults_and_validation() {
        let parse = |text: &str| toml::from_str::<R3Response>(text);
        assert_eq!(parse("").unwrap(), R3Response::default());
        let partial = parse("settling_exponent = 2.0").unwrap();
        assert_eq!(partial.factors(2., 1.), (1., 0.25));
        assert!(parse("settling_exp = 2.0").is_err());
        for text in [
            "loose_critical_ratio=-1",
            "loose_critical_ratio=1.1",
            "loose_critical_ratio=nan",
            "onset_ratio=0",
            "onset_ratio=nan",
            "onset_ratio=-1",
            "pickup_limit_ratio=inf",
            "pickup_limit_ratio=-1",
            "settling_exponent=-1",
            "settling_exponent=nan",
        ] {
            assert!(parse(text).unwrap().validate().is_err(), "{text}");
        }
        assert!(parse("pickup_limit_ratio=0.0").unwrap().validate().is_ok());
    }
}

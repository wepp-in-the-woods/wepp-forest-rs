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

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Hillslope {
    schema: String,
    run_name: String,
    unit_system: String,
    pub hillslope_id: i32,
    pub years: i32,
    pub water_balance: Balance,
    pub inputs: HillInputs,
    #[serde(skip)]
    pub panel: Vec<Constituent>,
    #[serde(default)]
    pub outputs: HillOutputs,
}

#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
pub struct HillOutputs {
    pub pass: Option<String>,
    #[serde(default)]
    pub format: HillFormat,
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
pub struct Rap {
    pub cover: String,
    pub firedate: Option<String>,
    #[serde(default)]
    pub simulated_fire: bool,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Irrigation {
    pub system: System,
    pub fixed: Option<String>,
    pub depletion: Option<String>,
}

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum System {
    Sprinkler,
    Furrow,
}

impl Hillslope {
    pub fn read(file: &Path) -> Result<Self> {
        let mut run: Self = read(file, HILLSLOPE)?;
        check_header(
            &run.schema,
            HILLSLOPE,
            &run.run_name,
            &run.unit_system,
            run.years,
        )?;
        let i = &run.inputs;
        paths(&[&i.management, &i.slope, &i.climate, &i.soil])?;
        if let Some(ir) = &i.irrigation {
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
    pub outputs: WatershedOutputs,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct WatershedInputs {
    pub structure: String,
    pub channel: String,
    pub chaninp: String,
    pub management: String,
    pub slope: String,
    pub climate: String,
    pub soil: String,
    pub pmetpara: Option<String>,
    pub gwcoeff: Option<String>,
    pub frost: Option<String>,
    pub snow: Option<Snow>,
    pub channel_sediment: Option<ExchangeParameters>,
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

impl Watershed {
    pub fn read(file: &Path) -> Result<Self> {
        let mut run: Self = read(file, WATERSHED)?;
        check_header(
            &run.schema,
            WATERSHED,
            &run.run_name,
            &run.unit_system,
            run.years,
        )?;
        let i = &mut run.inputs;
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

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Snow {
    rst: f64,
    newsnw: f64,
    ssd: f64,
}

pub(crate) fn snow(s: Option<&Snow>) -> Result<snow::SnowParseOutput> {
    let options = snow::SnowParseOptions {
        mode: snow::ParseMode::Compatibility,
    };
    let Some(s) = s else {
        return Ok(snow::parse_snow_file("", options)?);
    };
    if !s.rst.is_finite()
        || !s.newsnw.is_finite()
        || !s.ssd.is_finite()
        || s.newsnw <= 0.
        || s.ssd <= 0.
    {
        return Err("inputs.snow requires finite rst and positive finite newsnw and ssd".into());
    }
    Ok(snow::parse_snow_from_str(
        &format!("{}\n{}\n{}", s.rst, s.newsnw, s.ssd),
        options,
    )?)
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

//! Immutable inputs for both TotalWatSed3 paths. A generation is identified
//! by its actual source bytes and admitted model settings, never by path/mtime.
use super::*;
use openwepp_input_contract::parsers::gwcoeff::GwcoeffFile;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    io::Read,
};
mod daily;
mod scan;
mod schema;

pub(crate) const TOTAL: &str = "totalwatsed3.parquet";
pub(crate) const RECEIPT: &str = "H.reporting.json";
const SOURCES: [&str; 5] = [
    Wat::FILE,
    Pass::FILE,
    Soil::FILE,
    Element::FILE,
    Annual::FILE,
];
type Progress<'a> = dyn FnMut(Value) -> Result<()> + 'a;

#[derive(Serialize, Deserialize, PartialEq, Copy, Clone)]
#[serde(deny_unknown_fields)]
enum Groundwater {
    Disabled,
    Linear {
        initial_mm: f64,
        bfcoeff: f64,
        dscoeff: f64,
    },
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct HillSource {
    id: i32,
    ofes: usize,
    days: usize,
    groundwater: Groundwater,
}

impl HillSource {
    pub(crate) fn new(id: i32, ofes: usize, days: usize, config: &GwcoeffFile) -> Result<Self> {
        let groundwater = match (
            config.gwcoeff_file_present,
            config.igwstrd,
            config.bfcoeff,
            config.dscoeff,
        ) {
            (false, None, None, None) => Groundwater::Disabled,
            (true, Some(initial_mm), Some(bfcoeff), Some(dscoeff)) => Groundwater::Linear {
                initial_mm,
                bfcoeff,
                dscoeff,
            },
            _ => return Err("incomplete groundwater settings".into()),
        };
        Ok(Self {
            id,
            ofes,
            days,
            groundwater,
        })
    }
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Generation {
    version: u32,
    hills: Vec<HillSource>,
    sha256: BTreeMap<String, String>,
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Receipt {
    generation: Generation,
    digest: String,
}

fn regular(path: &Path) -> Result<File> {
    if !path.symlink_metadata()?.is_file() {
        return Err(format!("expected regular source {}", path.display()).into());
    }
    Ok(File::open(path)?)
}
fn digest(value: &impl Serialize) -> Result<String> {
    Ok(format!("{:x}", Sha256::digest(serde_json::to_vec(value)?)))
}

fn hashes(dir: &Path, event: &str, progress: &mut Progress) -> Result<BTreeMap<String, String>> {
    let mut hashes = BTreeMap::new();
    let mut buffer = vec![0u8; 1 << 20];
    for name in SOURCES {
        let mut file = regular(&dir.join(name)).map_err(|e| format!("{name}: {e}"))?;
        let mut sha = Sha256::new();
        let mut bytes = 0u64;
        loop {
            let n = file.read(&mut buffer)?;
            if n == 0 {
                break;
            }
            sha.update(&buffer[..n]);
            bytes += n as u64;
            progress(json!({"event":event,"table":name,"bytes":bytes}))?;
        }
        hashes.insert(name.to_string(), format!("{:x}", sha.finalize()));
    }
    Ok(hashes)
}

pub(crate) fn bind(
    dataset: &Dataset,
    hills: Vec<HillSource>,
    inline: bool,
    progress: &mut Progress,
) -> Result<()> {
    let dir = dataset.staged();
    let generation = Generation {
        version: 1,
        hills,
        sha256: hashes(&dir, "fingerprint", progress)?,
    };
    let receipt = Receipt {
        digest: digest(&generation)?,
        generation,
    };
    serde_json::to_writer(File::create_new(dir.join(RECEIPT))?, &receipt)?;
    if inline {
        receipt.calculate(&dir, dataset, None, progress)?;
    }
    Ok(())
}

impl Receipt {
    fn calculate(
        &self,
        dir: &Path,
        dataset: &Dataset,
        selection: Option<BTreeSet<i32>>,
        progress: &mut Progress,
    ) -> Result<()> {
        let mut hills = BTreeMap::new();
        for h in &self.generation.hills {
            if h.id <= 0 || h.days == 0 || h.ofes == 0 || hills.insert(h.id, h).is_some() {
                return Err("invalid native reporting topology".into());
            }
        }
        let selected = selection.unwrap_or_else(|| hills.keys().copied().collect());
        if selected.is_empty() || selected.iter().any(|id| !hills.contains_key(id)) {
            return Err("empty or unknown WEPP hillslope selection".into());
        }
        let first = hills[selected.first().unwrap()];
        for id in &selected {
            let h = hills[id];
            if h.days != first.days || h.groundwater != first.groundwater {
                return Err(format!(
                    "incompatible reporting period or groundwater at hillslope {id}"
                )
                .into());
            }
        }
        if let Groundwater::Linear {
            initial_mm,
            bfcoeff,
            dscoeff,
        } = first.groundwater
            && (initial_mm < 0. || bfcoeff < 0. || dscoeff < 0. || bfcoeff + dscoeff > 1.)
        {
            return Err("unsupported groundwater storage or daily withdrawal fractions".into());
        }
        let days = scan::reduce(dir, &hills, &selected, progress)?;
        let mut table = Table::<schema::Total>::with_metadata(
            dataset,
            &[
                ("totalwatsed3_schema", "wepp-forest-totalwatsed3-v1"),
                ("generation_sha256", &self.digest),
                ("selection_sha256", &digest(&selected)?),
            ],
        )?;
        daily::write(days, first.groundwater, &mut table, progress)?;
        table.finish()?;
        progress(json!({"event":"finalize","table":TOTAL}))
    }
}

fn check_layout(dir: &Path) -> Result<()> {
    // A dangling canonical link could otherwise start resolving to a new
    // subset, even though the subset destination itself was fresh.
    if dir.is_symlink()
        || dir.join(TOTAL).is_symlink()
        || !dir.join(MANIFEST).symlink_metadata()?.is_file()
        || fs::read_to_string(dir.join(MANIFEST))? != VERSION
    {
        return Err("expected native interchange 1.2 without symlink aliases".into());
    }
    Ok(())
}

/// Read the single native layout. A channel selection file and a fresh
/// destination are an inseparable pair. Never extend or rewrite the manifest.
pub fn standalone(
    output: &Path,
    subset: Option<(&Path, &Path)>,
    progress: &mut Progress,
) -> Result<()> {
    let dir = output.join("interchange");
    check_layout(&dir)?;
    let full = dir.join(TOTAL);
    let (selection, dest) = if let Some((path, dest)) = subset {
        let ids = crate::runfile::report_selection(path)?;
        let parent = dest
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new("."))
            .canonicalize()?;
        if parent.starts_with(dir.canonicalize()?)
            || dest.extension().is_none_or(|e| e != "parquet")
        {
            return Err(
                "subset requires a separate .parquet destination outside interchange".into(),
            );
        }
        (
            Some(ids),
            parent.join(dest.file_name().ok_or("missing subset filename")?),
        )
    } else {
        (None, full)
    };
    if dest.try_exists()? || dest.is_symlink() {
        return Err(format!("destination exists: {}", dest.display()).into());
    }
    let receipt: Receipt =
        serde_json::from_reader(std::io::BufReader::new(regular(&dir.join(RECEIPT))?))?;
    if receipt.generation.version != 1 || receipt.digest != digest(&receipt.generation)? {
        return Err("invalid reporting generation".into());
    }
    if receipt.generation.sha256 != hashes(&dir, "fingerprint", progress)? {
        return Err("stale or mixed hillslope source files".into());
    }
    // Keep the staged inode on the destination filesystem. No rollback
    // touches the public namespace, even if another process wins the link.
    let stage_root = if selection.is_some() {
        dest.parent().unwrap()
    } else {
        output
    };
    let dataset = Dataset::new(stage_root)?;
    receipt.calculate(&dir, &dataset, selection, progress)?;
    if receipt.generation.sha256 != hashes(&dir, "verify", progress)? {
        return Err("stale or mixed hillslope source files".into());
    }
    check_layout(&dir)?;
    let current: Receipt =
        serde_json::from_reader(std::io::BufReader::new(regular(&dir.join(RECEIPT))?))?;
    if current.digest != receipt.digest || current.digest != digest(&current.generation)? {
        return Err("reporting generation changed during aggregation".into());
    }
    fs::hard_link(dataset.staged().join(TOTAL), dest)?;
    Ok(())
}

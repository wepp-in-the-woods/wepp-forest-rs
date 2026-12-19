//! Forest src/wepp_wq/{forest_wq_manifest,readSoilChemicalInputFile}.f90
//! and assembled SRC/read*DatabaseFile, readChemicalManagementInputFile.
use super::*;
use serde::Deserialize;
use std::{collections::BTreeMap, fs, path::Path};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    schema_version: u32,
    #[serde(default, deserialize_with = "output_table")]
    outputs: report::Selection,
    files: Files,
    denitrification: Reaction,
    ofe: Vec<Profile>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Files {
    crop_database: String,
    pesticide_database: String,
    fertilizer_database: String,
    atmospheric_deposition: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Reaction {
    pub model: String,
    pub stock_rate: Option<f64>,
    pub soiln_rate: Option<f64>,
    pub coupled: Option<coupled::Parameters>,
    pub surface: Option<surface::Composition>,
}
impl<'de> Deserialize<'de> for coupled::Parameters {
    fn deserialize<D: serde::Deserializer<'de>>(de: D) -> std::result::Result<Self, D::Error> {
        use serde::de::Error;
        #[derive(Deserialize)]
        #[serde(deny_unknown_fields)]
        struct Overrides {
            decay_multiplier: Option<f64>,
            efficiency: Option<f64>,
            microbial_cn: Option<f64>,
            turnover_rate: Option<f64>,
            turnover_return: Option<f64>,
            fresh_retained: Option<f64>,
            ammonium_share: Option<f64>,
            gas_rate: Option<f64>,
        }
        let o = Overrides::deserialize(de)?;
        let mut p = Self::default();
        for (name, target, value, max) in [
            (
                "decay_multiplier",
                &mut p.decay_multiplier,
                o.decay_multiplier,
                f32::MAX as f64,
            ),
            ("gas_rate", &mut p.gas_rate, o.gas_rate, f32::MAX as f64),
            ("efficiency", &mut p.efficiency, o.efficiency, 1.),
            ("turnover_rate", &mut p.turnover_rate, o.turnover_rate, 1.),
            (
                "turnover_return",
                &mut p.turnover_return,
                o.turnover_return,
                1.,
            ),
            (
                "fresh_retained",
                &mut p.fresh_retained,
                o.fresh_retained,
                1.,
            ),
            (
                "ammonium_share",
                &mut p.ammonium_share,
                o.ammonium_share,
                1.,
            ),
        ] {
            if let Some(v) = value {
                if !(0.0..=max).contains(&v) {
                    return Err(D::Error::custom(format!(
                        "coupled.{name} must be finite in [0, {max}]"
                    )));
                }
                *target = v;
            }
        }
        if let Some(v) = o.microbial_cn {
            if !valid(v) || v < f32::MIN_POSITIVE as f64 {
                return Err(D::Error::custom(
                    "coupled.microbial_cn must be positive, finite and within normal f32 range",
                ));
            }
            p.microbial_cn = v;
        }
        Ok(p)
    }
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Profile {
    id: usize,
    management: String,
    soil_chemistry: String,
    buried_residue_fractions: Vec<f64>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Soil {
    schema_version: u32,
    pub parameters: Params,
    #[serde(default)]
    pub initial: Initial,
    #[serde(default)]
    pub pesticide: Vec<Pest>,
}
#[derive(Deserialize, Default)]
#[serde(default, deny_unknown_fields)]
pub(super) struct Initial {
    pub nitrate_n: Option<Vec<f64>>,
    pub ammonium_n: Option<Vec<f64>>,
    pub organic_n: Option<Vec<f64>>,
    pub labile_p: Option<Vec<f64>>,
    pub organic_p: Option<Vec<f64>>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Pest {
    pub id: usize,
    pub foliage_kg_ha: f64,
    pub enrichment_ratio: f64,
    pub soil_kg_ha: Vec<f64>,
}
#[derive(Deserialize)]
pub(super) struct Params {
    pub rtn: f64,
    pub rtof: f64,
    #[serde(flatten)]
    pub extra: BTreeMap<String, f64>,
}

pub(super) type Db = BTreeMap<usize, Vec<f64>>;
pub(super) struct Crop {
    pub legume: bool,
    pub yield_fraction: [f64; 2],
    pub tissue: [[f64; 3]; 2],
    pub residue_decay: f64,
}
#[derive(Default)]
pub(super) struct Compound {
    pub koc: f64,
    pub wash: f64,
    pub foliar_half_days: f64,
    pub soil_half_days: f64,
    pub efficiency: f64,
    pub solubility_mg_l: f64,
}
pub(super) struct Config {
    pub outputs: report::Selection,
    pub reaction: Reaction,
    pub crops: BTreeMap<String, Crop>,
    pub pesticides: BTreeMap<usize, Compound>,
    pub air: Vec<[f64; 4]>,
    pub sites: Vec<Site>,
}
pub(super) struct Site {
    pub soil: Soil,
    pub fractions: Vec<f64>,
    pub events: BTreeMap<(i32, i32, i32), Vec<Event>>,
}
pub(super) enum Event {
    Fert {
        top: f64,
        mass: f64,
        composition: [f64; 5],
        compost: bool,
    },
    Spray(usize, f64),
}

fn read(path: &Path) -> Result<String> {
    Ok(fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?)
}
fn parse<T: serde::de::DeserializeOwned>(path: &Path) -> Result<T> {
    Ok(toml::from_str(&read(path)?).map_err(|e| format!("{}: {e}", path.display()))?)
}
fn valid(x: f64) -> bool {
    (0.0..=f32::MAX as f64).contains(&x)
}
fn fraction(x: f64) -> bool {
    (0.0..=1.0).contains(&x)
}
fn numbers(line: &str) -> Result<Vec<f64>> {
    line.split_whitespace()
        .map(|s| {
            let x = s.replace(['D', 'd'], "e").parse::<f64>()?;
            if !x.is_finite() {
                return Err(format!("nonfinite {s}").into());
            }
            Ok(x)
        })
        .collect()
}
fn database(path: &Path, n: usize) -> Result<Db> {
    let mut db = Db::new();
    for (i, line) in read(path)?.lines().enumerate().skip(10) {
        if line.trim().is_empty() {
            continue;
        }
        let mut fields = line.split_whitespace();
        let id = fields.next().unwrap().parse::<usize>()?;
        fields.next();
        let values = numbers(&fields.collect::<Vec<_>>().join(" "))?;
        if id == 0
            || id > i32::MAX as usize
            || values.len() < n
            || db.contains_key(&id)
            || values.iter().any(|x| !valid(x.abs()))
        {
            return Err(format!("{}:{} invalid database record", path.display(), i + 1).into());
        }
        db.insert(id, values);
    }
    Ok(db)
}
fn atmosphere(path: &Path, years: usize) -> Result<Vec<[f64; 4]>> {
    let raw = read(path)?;
    let lines: Vec<_> = raw.lines().collect();
    let line = |i: usize| lines.get(i).copied().ok_or("truncated atmospheric file");
    let scalar = |i: usize| -> Result<f64> {
        let row = numbers(line(i)?)?;
        if row.len() != 1 || !valid(row[0]) {
            return Err(format!("invalid atmospheric record {}", i + 1).into());
        }
        Ok(row[0])
    };
    let method = scalar(9)?;
    let mut air = vec![[0.; 4]; years];
    let mut start = 13;
    for ion in 0..2 {
        let (dry, constant, first, last) = (
            scalar(start)?,
            scalar(start + 1)?,
            scalar(start + 2)?,
            scalar(start + 3)?,
        );
        let mut annual = vec![];
        start += 5;
        while annual.len() < years {
            annual.extend(numbers(line(start)?)?);
            start += 1;
        }
        if !annual.iter().copied().all(valid) {
            return Err("invalid annual deposition".into());
        }
        for (i, row) in air.iter_mut().enumerate() {
            row[ion] = dry;
            row[ion + 2] = match method {
                0. => 0.,
                1. => constant,
                2. => first + (last - first) * i as f64 / (years - 1).max(1) as f64,
                3. => annual[i],
                _ => return Err("wet deposition method must be 0..3".into()),
            };
        }
        start += 3;
    }
    Ok(air)
}
fn composition(c: [f64; 5]) -> Result<[f64; 5]> {
    if !c.iter().copied().all(fraction) || c[..4].iter().sum::<f64>() > 1.000001 {
        return Err("invalid fertilizer elemental fractions".into());
    }
    Ok(c)
}
fn schedule(
    path: &Path,
    first: i32,
    years: usize,
    fert: &Db,
    pest: &Db,
) -> Result<BTreeMap<(i32, i32, i32), Vec<Event>>> {
    let raw = read(path)?;
    let lines: Vec<_> = raw.lines().collect();
    let count = lines
        .get(6)
        .ok_or("missing WQ operation count")?
        .trim()
        .parse::<usize>()?;
    if lines.len().checked_sub(10) != Some(count) {
        return Err("WQ operation count mismatch".into());
    }
    let mut events = BTreeMap::new();
    for (i, line) in lines.iter().enumerate().skip(10) {
        let x = numbers(line)?;
        if x.len() != 15
            || !x.iter().copied().all(valid)
            || [0, 1, 2, 4, 6, 10].iter().any(|&j| x[j].fract() != 0.)
            || x[3] != 0.
        {
            return Err(format!("invalid dated operation at line {}", i + 1).into());
        }
        let (y, m, d) = (x[0] as i32, x[1] as i32, x[2] as i32);
        let leap = y % 4 == 0 && (y % 100 != 0 || y % 400 == 0);
        if y < first
            || y >= first + years as i32
            || !(1..=12).contains(&m)
            || d < 1
            || d > [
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
            ][m as usize - 1]
        {
            return Err(format!("invalid or out-of-run date {y}-{m}-{d}").into());
        }
        let event = match x[4] {
            3. if fraction(x[5]) => {
                let c = if x[6] == 0. {
                    [x[8], x[9], x[11], x[12], x[13]].map(|v| v / 100.)
                } else {
                    let v = fert.get(&(x[6] as usize)).ok_or("unknown fertilizer ID")?;
                    [v[0], v[1], v[2], v[3], v[4]]
                };
                Event::Fert {
                    top: x[5],
                    mass: x[7],
                    composition: composition(c)?,
                    compost: x[14] > 0.,
                }
            }
            4. if pest.contains_key(&(x[10] as usize)) => Event::Spray(x[10] as usize, x[7]),
            _ => {
                return Err(format!(
                    "unsupported operation, layer fraction or pesticide ID at line {}",
                    i + 1
                )
                .into());
            }
        };
        events.entry((y, m, d)).or_insert_with(Vec::new).push(event);
    }
    Ok(events)
}
// Serde's derived struct reader also accepts positional sequences. Require
// a TOML table even for an empty selection with all defaults.
fn output_table<'de, D: serde::Deserializer<'de>>(
    de: D,
) -> std::result::Result<report::Selection, D::Error> {
    let table = toml::Table::deserialize(de)?;
    table.try_into().map_err(serde::de::Error::custom)
}

pub(super) fn selection(path: &Path, mut protect: impl FnMut(&Path)) -> Result<report::Selection> {
    let m = parse::<Manifest>(path)?;
    let dir = path.parent().unwrap_or(Path::new("."));
    let f = &m.files;
    for file in [
        &f.crop_database,
        &f.pesticide_database,
        &f.fertilizer_database,
        &f.atmospheric_deposition,
    ] {
        protect(&dir.join(file));
    }
    protect(&dir.join("cropReferenceNumbers.dat"));
    for profile in &m.ofe {
        protect(&dir.join(&profile.management));
        protect(&dir.join(&profile.soil_chemistry));
    }
    Ok(m.outputs)
}

impl Config {
    pub fn load(path: &Path, first: i32, years: usize, count: usize) -> Result<Self> {
        let mut m: Manifest = parse(path)?;
        let dir = path.parent().unwrap_or(Path::new("."));
        let r = m.denitrification;
        if let Some(surface) = r.surface {
            if r.model != "coupled" {
                return Err("[denitrification.surface] requires the coupled model".into());
            }
            surface.validate()?;
        }
        if r.coupled.is_some() && r.model != "coupled" {
            return Err("[denitrification.coupled] requires model = \"coupled\"".into());
        }
        if m.schema_version != 1
            || m.ofe.len() != count
            || !matches!(r.model.as_str(), "soiln" | "stock" | "coupled")
            || ![r.stock_rate, r.soiln_rate]
                .into_iter()
                .flatten()
                .all(valid)
        {
            return Err(
                "expected WQ schema 1, one entry per OFE and stock/soiln/coupled with nonnegative rates"
                    .into(),
            );
        }
        let f = m.files;
        let db = database(&dir.join(f.crop_database), 30)?;
        let fert = database(&dir.join(f.fertilizer_database), 8)?;
        let mut pesticides = database(&dir.join(f.pesticide_database), 7)?;
        let mut crops = BTreeMap::new();
        for line in read(&dir.join("cropReferenceNumbers.dat"))?
            .lines()
            .filter(|s| !s.trim().is_empty())
        {
            let (name, id) = line
                .trim()
                .rsplit_once(char::is_whitespace)
                .ok_or("invalid crop mapping")?;
            let name = name.trim().trim_matches(['\'', '"']);
            let v = db.get(&id.parse()?).ok_or("unknown crop reference ID")?;
            if name.is_empty()
                || v[0].fract() != 0.
                || !(0.0..=7.0).contains(&v[0])
                || !v[13..21].iter().copied().all(fraction)
                || !fraction(v[29])
                || crops.contains_key(name)
            {
                return Err(
                    format!("invalid crop fractions or duplicate mapping for {name}").into(),
                );
            }
            crops.insert(
                name.to_owned(),
                Crop {
                    legume: (1.0..=3.0).contains(&v[0]),
                    yield_fraction: [v[13], v[14]],
                    tissue: [[v[15], v[16], v[17]], [v[18], v[19], v[20]]],
                    residue_decay: v[29],
                },
            );
        }
        let air = atmosphere(&dir.join(&f.atmospheric_deposition), years)
            .map_err(|e| format!("{}: {e}", f.atmospheric_deposition))?;
        let mut active = std::collections::BTreeSet::new();
        let mut sites = vec![];
        m.ofe.sort_by_key(|p| p.id);
        for p in m.ofe {
            let soil: Soil = parse(&dir.join(&p.soil_chemistry))?;
            let mut fractions = p.buried_residue_fractions;
            let n = fractions.len();
            if p.id != sites.len() + 1
                || soil.schema_version != 1
                || !fractions.iter().copied().all(fraction)
                || (fractions.iter().sum::<f64>() - 1.).abs() > 1e-6
            {
                return Err(format!(
                    "invalid schema, OFE id or residue fractions on OFE {}",
                    p.id
                )
                .into());
            }
            // Roundoff in accepted decimal weights must not create nutrients.
            let sum = fractions.iter().sum::<f64>();
            for x in &mut fractions {
                *x /= sum;
            }
            let i = &soil.initial;
            for v in [
                &i.nitrate_n,
                &i.ammonium_n,
                &i.organic_n,
                &i.labile_p,
                &i.organic_p,
            ]
            .into_iter()
            .flatten()
            {
                if v.len() != n || !v.iter().all(|&x| valid(x) || x == -1.) {
                    return Err(format!(
                        "{}: invalid initial profile length or concentration",
                        p.soil_chemistry
                    )
                    .into());
                }
            }
            let mut seen = std::collections::BTreeSet::new();
            for x in &soil.pesticide {
                if !seen.insert(x.id)
                    || !pesticides.contains_key(&x.id)
                    || x.soil_kg_ha.len() != n
                    || !x
                        .soil_kg_ha
                        .iter()
                        .copied()
                        .chain([x.enrichment_ratio, x.foliage_kg_ha])
                        .all(valid)
                {
                    return Err("invalid pesticide profile, duplicate or unknown ID".into());
                }
                active.insert(x.id);
            }
            let par = &soil.parameters;
            if !fraction(par.rtn) || !fraction(par.rtof) {
                return Err("invalid rtn/rtof".into());
            }
            for (k, &x) in &par.extra {
                if !valid(x)
                    || !match k.as_str() {
                        "cmn" | "ubn" | "ubp" => true,
                        "pperco" | "phoskd" => x > 0.,
                        "pai" => x > 0. && fraction(x),
                        "nperco" | "percop" | "anion_excl" => fraction(x),
                        _ => false,
                    }
                {
                    return Err(format!("unknown or invalid soil chemistry parameter {k}").into());
                }
            }
            let events = schedule(&dir.join(&p.management), first, years, &fert, &pesticides)
                .map_err(|e| format!("{}: {e}", p.management))?;
            for e in events.values().flatten() {
                if let Event::Spray(id, _) = e {
                    active.insert(*id);
                }
            }
            sites.push(Site {
                soil,
                fractions,
                events,
            });
        }
        for v in fert.values() {
            composition([v[0], v[1], v[2], v[3], v[4]])?;
        }
        for v in pesticides.values() {
            if !v.iter().copied().all(valid) || !fraction(v[1]) || !fraction(v[4]) {
                return Err("invalid pesticide properties".into());
            }
        }
        pesticides.retain(|k, _| active.contains(k));
        let pesticides = pesticides
            .into_iter()
            .map(|(id, v)| {
                (
                    id,
                    Compound {
                        koc: v[0],
                        wash: v[1],
                        foliar_half_days: v[2],
                        soil_half_days: v[3],
                        efficiency: v[4],
                        solubility_mg_l: v[5],
                    },
                )
            })
            .collect();
        Ok(Self {
            outputs: m.outputs,
            reaction: r,
            crops,
            pesticides,
            air,
            sites,
        })
    }
}

#[cfg(test)]
mod calibration_tests {
    use super::*;

    #[test]
    fn baseline_profile_matches_coupled_defaults() {
        #[derive(Deserialize)]
        struct Profile {
            denitrification: Reaction,
        }
        let profile: Profile =
            toml::from_str(include_str!("../../../examples/wq/coupled.toml")).unwrap();
        let r = profile.denitrification;
        assert_eq!(r.model, "coupled");
        assert_eq!(r.coupled, Some(coupled::Parameters::default()));
        let surface = r.surface.unwrap();
        surface.validate().unwrap();
        assert_eq!(surface.turnover_rate, Some(0.022));
    }

    #[test]
    fn optional_calibration_preserves_defaults_and_rejects_bad_values() {
        let defaults = coupled::Parameters::default();
        let parse =
            |s: &str| toml::from_str::<Reaction>(&format!("model='coupled'\n[coupled]\n{s}"));
        assert_eq!(parse("").unwrap().coupled, Some(defaults));
        let p = parse("efficiency=0.7").unwrap().coupled.unwrap();
        assert_eq!(
            p,
            coupled::Parameters {
                efficiency: 0.7,
                ..defaults
            }
        );
        for bad in [
            "decay_multiplier=-1",
            "efficiency=1.1",
            "microbial_cn=0",
            "turnover_rate=nan",
            "turnover_return=-0.1",
            "fresh_retained=1.01",
            "ammonium_share=inf",
            "gas_rate=-0.001",
            "unknown=0.5",
        ] {
            assert!(parse(bad).is_err(), "{bad}");
        }
    }
}

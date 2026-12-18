//! Reporting only. See docs/run-files/v1/water-quality.md for the physical
//! boundaries and aggregation rules. A process mean is not outlet delivery.
use super::*;
use crate::interchange::{Dataset, Date, Row, Table, Wq};
use crate::runfile::Hillslope;
use serde::Deserialize;
use std::collections::{BTreeMap, BTreeSet};

const DEFAULTS: [&str; 6] = [
    "runoff_n",
    "sediment_n",
    "vertical_n",
    "runoff_p",
    "sediment_p",
    "vertical_p",
];

#[derive(Deserialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub(super) struct Selection {
    measures: Vec<String>,
    ofes: bool,
    pub soil_layers: bool,
}

impl Default for Selection {
    fn default() -> Self {
        Self {
            measures: DEFAULTS.map(String::from).into(),
            ofes: false,
            soil_layers: false,
        }
    }
}

#[derive(Default, Clone)]
pub(super) struct Crossings {
    pub down: f64,
    pub up: f64,
    pub lateral: f64,
    pub tile: f64,
}

#[derive(Clone, Copy)]
enum Kind {
    Surface(fn(&Flux) -> f64),
    Bottom,
    Lateral,
    Tile,
    Down,
    Up,
    Pool(fn(&Pool) -> f64),
    Profile(fn(&Species) -> f64),
    TimedStock(fn(&Flux) -> f64),
    Stress,
    Pending(fn(&Flux) -> f64),
}

struct Measure {
    name: String,
    species: usize,
    kind: Kind,
    units: String,
    description: String,
}

impl Measure {
    fn parse(name: &str) -> Result<Self> {
        use Kind::*;
        let unknown = || format!("unknown WQ measure {name}");
        let (key, species, label, element) = if let Some(key) = name.strip_suffix("_n") {
            (key, 1, "N".to_owned(), "N")
        } else if let Some(key) = name.strip_suffix("_p") {
            (key, 2, "P".to_owned(), "P")
        } else {
            let (key, token) = name.rsplit_once("_pesticide_").ok_or_else(unknown)?;
            let id: i32 = token.parse().map_err(|_| unknown())?;
            if id <= 0 || id.to_string() != token {
                return Err(unknown().into());
            }
            (
                key,
                id as usize + 2,
                format!("pesticide {id} active ingredient"),
                "a.i.",
            )
        };
        let nutrient = species <= 2;
        let (kind, text) = match key {
            "runoff" => (
                Surface(|f| f.runoff),
                match species {
                    1 => "surface runoff nitrate",
                    2 => "surface runoff labile phosphorus",
                    _ => "dissolved surface runoff",
                },
            ),
            "sediment" => (
                Surface(|f| f.sediment),
                match species {
                    1 => "sediment organic nitrogen",
                    2 => "sediment organic plus mineral phosphorus",
                    _ => "sediment attached",
                },
            ),
            "vertical" => (Bottom, "mobile loss below the soil profile"),
            "lateral" => (Lateral, "mobile lateral outflow"),
            "tile" => (Tile, "tile drain outflow"),
            "down" => (Down, "transfer to next deeper layer from donor"),
            "up" => (Up, "transfer to next shallower layer from donor"),
            "surface_in" => (Profile(|s| s.flux.surface_in), "accepted dissolved runon"),
            "sediment_in" => (Profile(|s| s.flux.sediment_in), "accepted sediment load"),
            "lateral_in" => (Profile(|s| s.flux.lateral_in), "accepted lateral input"),
            "applied" => (Profile(|s| s.flux.applied), "delivered application"),
            "uptake" if nutrient => (Profile(|s| s.flux.uptake), "soil to plant uptake"),
            "harvest" => (Profile(|s| s.flux.harvest), "harvest removal"),
            "mineralized" if nutrient => (Profile(|s| s.flux.mineral), "mineral release"),
            "immobilized" if species == 1 => (Profile(|s| s.flux.immobilized), "immobilization"),
            "fixation" if species == 1 => (Profile(|s| s.flux.fixation), "biological fixation"),
            "denitrification" if species == 1 => {
                (Profile(|s| s.flux.denit), "denitrification loss")
            }
            "nitrified" if species == 1 => (Profile(|s| s.flux.nitrified), "nitrate production"),
            "volatilization" if species == 1 => {
                (Profile(|s| s.flux.volatile), "volatilization loss")
            }
            "sorption" if species == 2 => (
                Profile(|s| s.flux.sorption),
                "net adsorption from labile pool",
            ),
            "decay" if !nutrient => (Profile(|s| s.flux.decay), "parent degradation"),
            "washoff" if !nutrient => (Profile(|s| s.flux.wash), "foliage to soil wash-off"),
            "mobile" => (
                Pool(|p| p.mobile),
                match species {
                    1 => "closing soil nitrate",
                    2 => "closing soil labile phosphorus",
                    _ => "closing soil parent inventory",
                },
            ),
            "ammonium" if species == 1 => (Pool(|p| p.ammonium), "closing soil ammonium"),
            "organic" if nutrient => (
                Pool(|p| p.fresh + p.active + p.microbial + p.stable),
                "closing soil organic inventory",
            ),
            "sorbed" if species == 2 => (Pool(|p| p.sorbed), "closing sorbed inventory"),
            "fixed" if species == 2 => (Pool(|p| p.fixed), "closing fixed inventory"),
            "plant" => (Profile(|s| s.plant), "closing plant or foliage inventory"),
            "opening" => (
                Profile(|s| s.opening),
                "opening local inventory including routed stocks",
            ),
            "closing" => (
                Profile(|s| s.balance().0),
                "closing local inventory including routed stocks",
            ),
            "residual" => (
                Profile(|s| s.balance().1),
                "opening plus sources minus sinks and closing",
            ),
            "suspended" => (TimedStock(|f| f.suspended), "closing suspended stock"),
            "routed" => (TimedStock(|f| f.routed), "closing routed dissolved stock"),
            "stress" if nutrient => (Stress, "growth multiplier"),
            "pending_dissolved" => (
                Pending(|f| f.pending_dissolved_kg),
                "closing incoming dissolved link mass",
            ),
            "pending_attached" => (
                Pending(|f| f.pending_attached_kg),
                "closing incoming attached link mass",
            ),
            _ => return Err(unknown().into()),
        };
        let units = match kind {
            Stress => "1".to_string(),
            Pending(_) => format!("kg {element}"),
            _ => format!("kg {element}/ha"),
        };
        Ok(Self {
            name: name.to_owned(),
            species,
            kind,
            units,
            description: format!("Daily {label} {text}"),
        })
    }

    fn summary(&self) -> bool {
        !matches!(
            self.kind,
            Kind::Down | Kind::Up | Kind::Stress | Kind::Pending(_)
        )
    }

    fn value(&self, site: &State, layer: Option<usize>) -> Result<Option<f64>> {
        use Kind::*;
        let s = site
            .species
            .iter()
            .find(|s| s.id == self.species)
            .ok_or_else(|| format!("missing species for {}", self.name))?;
        let f = &s.flux;
        let last = s.soil.len().checked_sub(1).ok_or("empty WQ profile")?;
        let value = match (self.kind, layer) {
            (Surface(get), None | Some(0)) => get(f),
            (Bottom, _) if layer.is_none_or(|j| j == last) => f.bottom,
            (Lateral, None) => f.lateral,
            (Tile, None) => f.tile,
            (Lateral, Some(j)) => f.layers[j].lateral,
            (Tile, Some(j)) => f.layers[j].tile,
            (Down, Some(j)) if j < last => f.layers[j].down,
            (Up, Some(j)) if j > 0 => f.layers[j].up,
            (Pool(get), Some(j)) => get(&s.soil[j]),
            (Pool(get), None) => s.soil.iter().map(get).sum(),
            (Profile(get), None) => get(s),
            (Stress, None) => s.stress,
            (Pending(get) | TimedStock(get), None) => get(f),
            _ => return Ok(None),
        };
        if !value.is_finite() {
            return Err(format!("nonfinite WQ {}", self.name).into());
        }
        Ok(Some(value))
    }
}

impl Selection {
    fn measures(&self) -> Result<Vec<Measure>> {
        let mut seen = BTreeSet::new();
        let mut measures = vec![];
        for name in &self.measures {
            if !seen.insert(name) {
                return Err(format!("duplicate WQ measure {name}").into());
            }
            let m = Measure::parse(name)?;
            match m.kind {
                Kind::Down | Kind::Up if !self.soil_layers => {
                    return Err(format!("{name} requires soil_layers").into());
                }
                Kind::Stress | Kind::Pending(_) if !self.ofes => {
                    return Err(format!("{name} requires ofes").into());
                }
                _ => (),
            }
            measures.push(m);
        }
        if !measures.iter().any(Measure::summary) {
            return Err("outputs.measures requires at least one hillslope measure".into());
        }
        if self.soil_layers
            && measures.iter().all(|m| {
                matches!(
                    m.kind,
                    Kind::Profile(_) | Kind::TimedStock(_) | Kind::Stress | Kind::Pending(_)
                )
            })
        {
            return Err("soil_layers requires a layer or boundary measure".into());
        }
        Ok(measures)
    }

    pub(super) fn validate(&self, config: &Config, timed: bool, tiles: bool) -> Result<()> {
        for m in self.measures()? {
            if m.species > 2 && !config.pesticides.contains_key(&(m.species - 2)) {
                return Err(format!("{} requires an active pesticide", m.name).into());
            }
            if matches!(m.kind, Kind::Tile) && !tiles {
                return Err(format!("{} requires tile drainage", m.name).into());
            }
            if matches!(m.kind, Kind::Pending(_)) && config.sites.len() < 2 {
                return Err(format!("{} requires multiple OFEs", m.name).into());
            }
            if !timed && matches!(m.kind, Kind::Pending(_) | Kind::TimedStock(_)) {
                return Err(format!("{} requires timed routing", m.name).into());
            }
        }
        Ok(())
    }
}

pub(in crate::continuous) struct Report {
    table: Table<Wq>,
    columns: Vec<Measure>,
    plans: BTreeMap<i32, Selection>,
    days: usize,
}

impl Report {
    pub(in crate::continuous) fn prepare<'a>(
        dataset: &Dataset,
        decks: impl Iterator<Item = (i32, &'a Path, &'a Hillslope, bool)> + Clone,
    ) -> Result<Option<Self>> {
        let mut union = BTreeMap::new();
        let mut plans = BTreeMap::new();
        // An all-off generation must not inherit a stale WQ table when
        // extending an existing watershed directory.
        let output = dataset.output().canonicalize()?;
        let target = output.join("interchange");
        let interchange = if target.try_exists()? {
            target.canonicalize()?
        } else {
            target
        };
        let table = interchange.join(Wq::FILE);
        if table.try_exists()? || table.is_symlink() {
            return Err(format!("cannot publish over existing {}", table.display()).into());
        }
        if !decks
            .clone()
            .any(|(_, _, run, _)| run.water_quality.is_some())
        {
            return Ok(None);
        }
        let mut diagnostics: BTreeSet<_> = decks
            .clone()
            .filter(|job| job.3)
            .map(|job| output.join(format!("H{}.hbp", job.0)))
            .collect();
        for (id, deck, run, _) in decks {
            let Some(wq) = &run.water_quality else {
                continue;
            };
            let dir = deck.parent().unwrap_or(Path::new("."));
            let path = dir.join(&wq.config);
            let selection = input::selection(&path)
                .map_err(|e| format!("hillslope {id} ({}): {e}", deck.display()))?;
            for m in selection
                .measures()
                .map_err(|e| format!("hillslope {id} ({}): {e}", path.display()))?
            {
                let rank = DEFAULTS.iter().position(|&name| name == m.name);
                union.insert((rank.unwrap_or(DEFAULTS.len()), m.name.clone()), m);
            }
            plans.insert(id, selection);
            let budget = wq
                .budget
                .as_ref()
                .map(|p| dir.join(p))
                .unwrap_or_else(|| path.with_extension("wq.csv"));
            for file in std::iter::once(budget).chain(
                [&wq.layers, &wq.carbon, &wq.surface]
                    .into_iter()
                    .flatten()
                    .map(|p| dir.join(p)),
            ) {
                let name = file
                    .file_name()
                    .ok_or("expected a WQ diagnostic filename")?;
                let parent = file
                    .parent()
                    .filter(|p| !p.as_os_str().is_empty())
                    .unwrap_or(Path::new("."));
                let key = parent
                    .canonicalize()
                    .map_err(|e| format!("hillslope {id} WQ diagnostic {}: {e}", file.display()))?
                    .join(name);
                if key.starts_with(&interchange) || !diagnostics.insert(key) || file.try_exists()? {
                    return Err(format!(
                        "hillslope {id} duplicate, reserved or existing WQ diagnostic {}",
                        file.display()
                    )
                    .into());
                }
            }
        }
        let columns: Vec<_> = union.into_values().collect();
        let table = Table::chemistry(
            dataset,
            columns
                .iter()
                .map(|m| (m.name.as_str(), m.units.as_str(), m.description.as_str())),
        )?;
        Ok(Some(Self {
            table,
            columns,
            plans,
            days: 0,
        }))
    }

    pub(in crate::continuous) fn day(
        &mut self,
        id: i32,
        date: Date,
        sim: &Simulation,
        days: &[Daily],
    ) -> Result<()> {
        let selection = &sim.config.outputs;
        if self.plans.get(&id) != Some(selection) || date.sim_day_index as usize != self.days + 1 {
            return Err("changed WQ selection or missing WQ day".into());
        }
        let date = chrono::NaiveDate::from_ymd_opt(
            date.year.into(),
            date.month as u32,
            date.day_of_month as u32,
        )
        .ok_or("invalid WQ calendar date")?;
        let sites = &sim.sites;
        if sites.len() != sim.config.sites.len() || days.len() != sites.len() {
            return Err("incomplete WQ OFE coverage".into());
        }
        let area = sites.iter().map(|site| site.area).sum::<f64>();
        if !area.is_finite() || area <= 0. {
            return Err("invalid modeled WQ area".into());
        }
        let selected: Vec<_> = self
            .columns
            .iter()
            .map(|m| selection.measures.contains(&m.name))
            .collect();
        let summary = self
            .columns
            .iter()
            .zip(&selected)
            .map(|(m, &requested)| {
                if !requested || !m.summary() {
                    return Ok(None);
                }
                let mut kg = 0.;
                for site in sites {
                    kg += site.area * m.value(site, None)?.ok_or("missing WQ OFE contribution")?;
                }
                let mean = kg / area;
                if !mean.is_finite() {
                    return Err(format!("invalid area mean for {}", m.name).into());
                }
                Ok(Some(mean))
            })
            .collect::<Result<_>>()?;
        self.table.push(Wq {
            id,
            date,
            level: "hillslope",
            area,
            ofe: None,
            local: None,
            layer: None,
            bottom: None,
            values: summary,
        })?;
        for (i, (site, day)) in sites.iter().zip(days).enumerate() {
            let n = sim.config.sites[i].fractions.len();
            if n == 0
                || n != day.layers.len()
                || site.species.iter().any(|s| {
                    s.soil.len() != n || (selection.soil_layers && s.flux.layers.len() != n)
                })
            {
                return Err(format!("incomplete WQ layers for OFE {}", i + 1).into());
            }
            let mut detail = |layer: Option<usize>, bottom| -> Result<()> {
                let values = self
                    .columns
                    .iter()
                    .zip(&selected)
                    .map(|(m, &requested)| {
                        // No incoming link exists above the first OFE.
                        if requested && !(i == 0 && matches!(m.kind, Kind::Pending(_))) {
                            m.value(site, layer)
                        } else {
                            Ok(None)
                        }
                    })
                    .collect::<Result<_>>()?;
                self.table.push(Wq {
                    id,
                    date,
                    level: if layer.is_some() { "soil_layer" } else { "ofe" },
                    area,
                    ofe: Some((i + 1).try_into()?),
                    local: Some(site.area),
                    layer: layer.map(|j| i16::try_from(j + 1)).transpose()?,
                    bottom,
                    values,
                })
            };
            if selection.ofes {
                detail(None, None)?;
            }
            if selection.soil_layers {
                let mut depth = 0.;
                for (j, layer) in day.layers.iter().enumerate() {
                    depth += f64::from(layer.dz) * 1000.;
                    detail(Some(j), Some(depth))?;
                }
            }
        }
        self.days += 1;
        Ok(())
    }

    pub(in crate::continuous) fn complete(&mut self, id: i32, count: usize) -> Result<()> {
        if self.plans.remove(&id).is_none() || self.days != count || count == 0 {
            return Err(format!("incomplete WQ history for hillslope {id}").into());
        }
        self.days = 0;
        Ok(())
    }

    pub(in crate::continuous) fn finish(self) -> Result<()> {
        if !self.plans.is_empty() {
            return Err("missing WQ hillslopes".into());
        }
        self.table.finish()
    }
}

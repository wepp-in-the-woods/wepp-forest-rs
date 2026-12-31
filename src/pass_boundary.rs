use openwepp_input_contract::parsers::{hbp, watershed_structure as structure};
use std::{error::Error, fs, io::Write, path::Path};

pub fn routed(day: &hbp::HbpLatestEventState) -> bool {
    let (year, slot) = match day {
        hbp::HbpLatestEventState::EventPayload(e) => (e.calendar_year, e.julian_day),
        hbp::HbpLatestEventState::NoEvent(e) => (e.calendar_year, e.julian_day),
    };
    slot != 366 || year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
}

pub struct Network {
    expected: Option<wepp_forest_rs::runfile::PassLayout>,
    pub topology: structure::WatershedStructureFile,
    pub passes: Vec<std::path::PathBuf>,
}

impl Network {
    pub fn open(
        deck: &Path,
        inputs: &wepp_forest_rs::runfile::WatershedInputs,
    ) -> Result<Self, Box<dyn Error>> {
        let dir = deck.parent().unwrap_or(Path::new("."));
        let nhill = inputs.hillslopes_block.len();
        let passes = inputs
            .hillslopes_block
            .iter()
            .map(|h| dir.join(&h.pass_file))
            .collect();
        let source = fs::read_to_string(dir.join(&inputs.structure))?;
        let rows = source
            .lines()
            .map(str::trim)
            .filter(|line| !line.is_empty() && !line.starts_with('#'))
            .count()
            .checked_sub(1)
            .ok_or("missing watershed structure header")?;
        let topology = structure::parse_watershed_structure_from_str(
            &source,
            structure::WatershedStructureParseOptions::strict(nhill, rows),
        )?;
        Ok(Self {
            topology,
            passes,
            expected: inputs.pass_layout,
        })
    }

    pub fn index(
        &self,
        id: i32,
        stage: impl FnMut(hbp::HbpYear<'_>),
    ) -> Result<(hbp::HbpParseResult, hbp::HbpReplay), Box<dyn Error>> {
        let path = &self.passes[id as usize - 1];
        let (meta, index) = hbp::HbpReplay::index(
            &fs::read(path)?,
            path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(id as u32),
            },
            self.expected.unwrap_or_default().event_layout(),
            stage,
        )?;
        if meta.schema_minor == hbp::POLLUTANT_MINOR
            && path.file_name() != Some(format!("H{id}.hbp").as_ref())
        {
            return Err(format!("expected H{id}.hbp for configured hill {id}").into());
        }
        // Tagged files can override the parser fallback. Check an explicit
        // request against the decoded event family before accepting a shard.
        if let Some(expected) = self.expected {
            let forest = expected == wepp_forest_rs::runfile::PassLayout::ForestSources;
            let has_event = index.years().iter().any(|y| y.events > 0);
            if (forest && meta.schema_minor != 1)
                || (meta.schema_minor == 1
                    && (has_event || meta.hourly_surfaces)
                    && forest == meta.hourly_surfaces)
            {
                return Err(format!("{} disagrees with inputs.pass_layout", path.display()).into());
            }
        }
        Ok((meta, index))
    }

    pub fn shard(&self, id: i32) -> Result<Vec<hbp::HbpLatestEventState>, Box<dyn Error>> {
        let mut days = Vec::new();
        self.index(id, |year| days.extend(year.days.into_iter().filter(routed)))?;
        Ok(days)
    }
}

pub fn read(deck: &Path, out: &mut impl Write) -> Result<(), Box<dyn Error>> {
    let run = wepp_forest_rs::runfile::Watershed::read(deck)?;
    let network = Network::open(deck, &run.inputs)?;
    if run.recharge() {
        let dir = deck.parent().unwrap_or(Path::new("."));
        let cli = wepp_forest_rs::continuous::climate_input::read(&dir.join(&run.inputs.climate))?;
        let years = run.years as usize;
        let shards = recharge_shards(
            network.passes.len(),
            cli.climate.metadata.ibyear,
            years,
            network
                .passes
                .into_iter()
                .enumerate()
                .map(|(i, path)| ((i + 1) as u32, path)),
        )?;
        writeln!(
            out,
            "year,day,element,hill,surface_m3,lateral_m3,tile_m3,bottom_drainage_m3,sediment_kg"
        )?;
        for receiver in &network.topology.rows {
            let element = receiver.element_id;
            for id in [receiver.nhleft, receiver.nhrght, receiver.nhtop]
                .into_iter()
                .filter(|id| *id > 0)
            {
                for y in 0..years {
                    for day in shards[id as usize - 1].year(y)? {
                        let (surface, sediment) = day.event.map_or((0., 0.), |event| {
                            (event.surface_m3, event.sediment_kg.iter().sum::<f64>())
                        });
                        writeln!(
                            out,
                            "{},{},{element},{id},{surface},{},{},{},{sediment}",
                            day.year,
                            day.julian,
                            day.lateral_m3,
                            day.tile_m3,
                            day.bottom_drainage_m3
                        )?;
                    }
                }
            }
        }
        return Ok(());
    }
    writeln!(
        out,
        "year,day,element,hill,surface_m3,lateral_m3,baseflow_m3,sediment_kg"
    )?;
    for receiver in &network.topology.rows {
        let element = receiver.element_id;
        for id in [receiver.nhleft, receiver.nhrght, receiver.nhtop]
            .into_iter()
            .filter(|id| *id > 0)
        {
            let days = network.shard(id)?;
            for day in days {
                let (year, day, surface, lateral, base, sediment) = match day {
                    hbp::HbpLatestEventState::EventPayload(event) => (
                        event.calendar_year,
                        event.julian_day,
                        event.runoff_volume_m3,
                        event.subsurface_flow_volume_m3 + event.tile_drainage_volume_m3,
                        event.baseflow_volume_m3,
                        event.sediment_concentration_kg_m3.iter().sum::<f64>()
                            * event.runoff_volume_m3,
                    ),
                    hbp::HbpLatestEventState::NoEvent(event) => (
                        event.calendar_year,
                        event.julian_day,
                        0.,
                        event.subsurface_flow_volume_m3.unwrap_or(0.)
                            + event.tile_drainage_volume_m3.unwrap_or(0.),
                        event.baseflow_volume_m3,
                        0.,
                    ),
                };
                writeln!(
                    out,
                    "{year},{day},{},{id},{surface},{lateral},{base},{sediment}",
                    element
                )?;
            }
        }
    }
    Ok(())
}

// Recharge has its own schema. Never interpret bottom drainage as a withdrawal.
pub(crate) struct RechargeShard {
    pub path: std::path::PathBuf,
    pub index: hbp::recharge::Index,
}

pub(crate) fn recharge_shards(
    expected_hills: usize,
    first_year: i32,
    years: usize,
    passes: impl IntoIterator<Item = (u32, std::path::PathBuf)>,
) -> Result<Vec<RechargeShard>, Box<dyn Error>> {
    let mut shards = std::collections::BTreeMap::new();
    for (id, path) in passes {
        if id == 0
            || id as usize > expected_hills
            || shards.contains_key(&id)
            || path.file_name() != Some(format!("H{id}.hbp").as_ref())
        {
            return Err(format!(
                "{} invalid or duplicate hill {id}, expected one H{id}.hbp",
                path.display()
            )
            .into());
        }
        let index = hbp::recharge::Index::scan(
            &fs::read(&path).map_err(|e| format!("{}: {e}", path.display()))?,
            id,
            |_| {},
        )
        .map_err(|e| {
            format!(
                "{} hill {id}, expected interval recharge 3.0. {e}. Regenerate the pass set",
                path.display()
            )
        })?;
        if index.first_year != first_year || index.year_count() != years {
            return Err(format!(
                "{} hill {id} expected {years} years from {first_year}, got {} from {}",
                path.display(),
                index.year_count(),
                index.first_year
            )
            .into());
        }
        shards.insert(id, RechargeShard { path, index });
    }
    if expected_hills == 0 || shards.len() != expected_hills {
        return Err(format!(
            "expected {expected_hills} recharge passes, received {}",
            shards.len()
        )
        .into());
    }
    Ok(shards.into_values().collect())
}

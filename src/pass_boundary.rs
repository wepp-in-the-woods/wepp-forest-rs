use openwepp_input_contract::parsers::{hbp, watershed_structure as structure};
use std::{error::Error, fs, io::Write, path::Path};

pub type Shard = (i32, Vec<hbp::HbpLatestEventState>);
struct Network {
    topology: structure::WatershedStructureFile,
    passes: Vec<std::path::PathBuf>,
}

impl Network {
    fn open(deck: &Path) -> Result<Self, Box<dyn Error>> {
        let control = fs::read_to_string(deck)?;
        let lines: Vec<_> = control.lines().map(str::trim).collect();
        if lines.get(2..4) != Some(&["1", "2"]) {
            return Err("expected continuous watershed run".into());
        }
        let nhill: usize = lines
            .get(4)
            .ok_or("missing hillslope count")?
            .parse()
            .map_err(|_| "expected watershed control with binary hillslope passes")?;
        let tail = lines
            .len()
            .checked_sub(9)
            .ok_or("missing watershed inputs")?;
        if nhill == 0 || tail < 5 || nhill > (tail - 5) / 3 {
            return Err("incomplete hillslope pass list".into());
        }
        let dir = deck.parent().unwrap_or(Path::new("."));
        let passes = lines[5..5 + 3 * nhill]
            .chunks_exact(3)
            .map(|slot| dir.join(slot[2]))
            .collect();
        let source = fs::read_to_string(dir.join(lines[tail]))?;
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
        Ok(Self { topology, passes })
    }

    fn shard(&self, id: i32) -> Result<Shard, Box<dyn Error>> {
        let path = &self.passes[id as usize - 1];
        let mut days = Vec::new();
        hbp::visit_hbp_days(
            &fs::read(path)?,
            path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(id as u32),
            },
            |day| days.push(day),
        )?;
        days.retain(|r| {
            let (year, day) = match r {
                hbp::HbpLatestEventState::EventPayload(e) => (e.calendar_year, e.julian_day),
                hbp::HbpLatestEventState::NoEvent(e) => (e.calendar_year, e.julian_day),
            };
            day != 366 || year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
        });
        Ok((id, days))
    }
}

pub fn histories(deck: &Path) -> Result<(i32, Vec<Shard>), Box<dyn Error>> {
    let network = Network::open(deck)?;
    let topology = &network.topology;
    let [channel] = topology.rows.as_slice() else {
        return Err(format!("watershed routing supports one channel; deck has {} hillslopes, {} channels and {} impoundments",
            topology.nhill, topology.summary.channel_count, topology.summary.impoundment_count).into());
    };
    let slots = [channel.nhleft, channel.nhrght, channel.nhtop];
    let mut sorted = slots;
    sorted.sort();
    if topology.nhill != 3 || topology.summary.channel_count != 1 || sorted != [1, 2, 3] {
        return Err("expected three distinct hillslopes feeding one channel".into());
    }
    let shards = slots
        .into_iter()
        .map(|id| network.shard(id))
        .collect::<Result<_, _>>()?;
    Ok((channel.element_id, shards))
}

pub fn read(deck: &Path, out: &mut impl Write) -> Result<(), Box<dyn Error>> {
    let network = Network::open(deck)?;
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
            let (_, days) = network.shard(id)?;
            for day in days {
                let (year, day, surface, lateral, base, sediment) = match day {
                    hbp::HbpLatestEventState::EventPayload(event) => (
                        event.calendar_year,
                        event.julian_day,
                        event.runoff_volume_m3,
                        event.subsurface_flow_volume_m3,
                        event.baseflow_volume_m3,
                        event.sediment_concentration_kg_m3.iter().sum::<f64>()
                            * event.runoff_volume_m3,
                    ),
                    hbp::HbpLatestEventState::NoEvent(event) => (
                        event.calendar_year,
                        event.julian_day,
                        0.,
                        event.subsurface_flow_volume_m3.unwrap_or(0.),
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

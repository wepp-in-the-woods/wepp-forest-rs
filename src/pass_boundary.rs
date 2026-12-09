use openwepp_input_contract::parsers::{hbp, watershed_structure as structure};
use std::{error::Error, fs, io::Write, path::Path};

pub fn read(deck: &Path, out: &mut impl Write) -> Result<(), Box<dyn Error>> {
    let control = fs::read_to_string(deck)?;
    let lines: Vec<_> = control.lines().map(str::trim).collect();
    if lines.get(2..5) != Some(&["1", "2", "3"]) || lines.len() < 24 {
        return Err("expected three continuous hillslope passes".into());
    }
    let dir = deck.parent().unwrap_or(Path::new("."));
    let topology = structure::parse_watershed_structure_from_path(
        dir.join(lines[lines.len() - 9]),
        structure::WatershedStructureParseOptions::strict(3, 1),
    )?;
    let channel = &topology.rows[0];
    let mut slots = [channel.nhleft, channel.nhrght, channel.nhtop];
    slots.sort();
    if topology.summary.channel_count != 1 || slots != [1, 2, 3] {
        return Err("expected three distinct hillslopes feeding one channel".into());
    }
    writeln!(
        out,
        "year,day,element,hill,surface_m3,lateral_m3,baseflow_m3,sediment_kg"
    )?;
    for id in [channel.nhleft, channel.nhrght, channel.nhtop] {
        let path = dir.join(lines[4 + 3 * id as usize]);
        let mut days = Vec::new();
        hbp::visit_hbp_days(
            &fs::read(&path)?,
            &path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(id as u32),
            },
            |day| days.push(day),
        )?;
        for day in days {
            let (year, day, surface, lateral, base, sediment) = match day {
                hbp::HbpLatestEventState::EventPayload(event) => (
                    event.calendar_year,
                    event.julian_day,
                    event.runoff_volume_m3,
                    event.subsurface_flow_volume_m3,
                    event.baseflow_volume_m3,
                    event.sediment_concentration_kg_m3.iter().sum::<f64>() * event.runoff_volume_m3,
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
            if day == 366 && (year % 4 != 0 || (year % 100 == 0 && year % 400 != 0)) {
                continue;
            }
            writeln!(
                out,
                "{year},{day},{},{id},{surface},{lateral},{base},{sediment}",
                channel.element_id
            )?;
        }
    }
    Ok(())
}

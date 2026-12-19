// Manual measurement of the 1980–2025 extensional-deepness control.
// Use the production parser. This probe measures sizes, not throughput.
use std::{env, error::Error, fs, path::PathBuf};
use wepp_forest_input_contract::parsers::hbp::{self, HbpLatestEventState};

#[derive(Default)]
struct Year {
    stored: u64,
    raw: u64,
    events: Vec<u32>,
}

fn main() -> Result<(), Box<dyn Error>> {
    let root = PathBuf::from(env::args_os().nth(1).ok_or("expected HBP directory")?);
    let mut years: [Year; 46] = std::array::from_fn(|_| Year {
        events: vec![0; 366],
        ..Year::default()
    });
    let mut bytes = 0;
    for id in 1..=1740 {
        let path = root.join(format!("H{id}.hbp"));
        let data = fs::read(&path)?;
        bytes += data.len() as u64;
        let meta = hbp::visit_hbp_days(
            &data,
            &path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(id),
            },
            |day| {
                if let HbpLatestEventState::EventPayload(e) = day {
                    years[(e.calendar_year - 1980) as usize].events
                        [usize::from(e.julian_day - 1)] += 1;
                }
            },
        )?;
        assert_eq!(
            (meta.schema_major, meta.schema_minor, meta.begin_year),
            (2, 2, 1980)
        );
        assert_eq!(meta.payload_blocks.len(), years.len());
        for block in meta.payload_blocks {
            let year = &mut years[(block.sim_year_index - 1) as usize];
            year.stored += u64::from(block.stored_block_length_bytes);
            year.raw += u64::from(block.raw_block_length_bytes);
        }
    }
    eprintln!("file_bytes={bytes}");
    println!("year,compressed_bytes,raw_bytes,event_hill_days,peak_hills_in_one_day");
    for (i, year) in years.iter().enumerate() {
        println!(
            "{},{},{},{},{}",
            1980 + i,
            year.stored,
            year.raw,
            year.events.iter().sum::<u32>(),
            year.events.iter().max().unwrap()
        );
    }
    Ok(())
}

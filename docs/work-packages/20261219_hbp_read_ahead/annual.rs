// Manual inventory of complete HBP 2.2 generations. No routing or report files.
use rayon::prelude::*;
use std::{
    env, fs,
    path::{Path, PathBuf},
};
use wepp_forest_input_contract::parsers::hbp::{self, HbpLatestEventState};

#[derive(Default)]
struct Year {
    stored: u64,
    raw: u64,
    events: Vec<u32>,
}

fn scan(root: &Path, id: u32, first: i32, count: usize) -> Result<(u64, Vec<Year>), String> {
    let path = root.join(format!("H{id}.hbp"));
    let data = fs::read(&path).map_err(|e| format!("{}: {e}", path.display()))?;
    let mut years = Vec::new();
    let meta = hbp::scan_hbp_years(
        &data,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(id),
        },
        hbp::EventLayout::HourlySurfaces,
        |y| {
            let Some(block) = y.block else { return };
            let events = y
                .days
                .iter()
                .map(|d| u32::from(matches!(d, HbpLatestEventState::EventPayload(_))))
                .collect();
            years.push(Year {
                stored: u64::from(block.stored_block_length_bytes),
                raw: u64::from(block.raw_block_length_bytes),
                events,
            });
        },
    )
    .map_err(|e| format!("{}: {e}", path.display()))?;
    if (
        meta.schema_major,
        meta.schema_minor,
        meta.begin_year,
        years.len(),
    ) != (2, 2, first, count)
        || meta
            .year_entries
            .iter()
            .enumerate()
            .any(|(j, year)| year.calendar_year != first + j as i32)
    {
        return Err(format!(
            "{}: expected {count} HBP 2.2 years from {first}, found {}.{} ({} years from {})",
            path.display(),
            meta.schema_major,
            meta.schema_minor,
            meta.nyear,
            meta.begin_year
        ));
    }
    Ok((data.len() as u64, years))
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args_os().skip(1);
    let root = PathBuf::from(args.next().ok_or("expected HBP directory")?);
    let args: Vec<_> = args.collect();
    let (hills, first, count): (u32, i32, usize) = match args.as_slice() {
        [] => (1740, 1980, 46),
        [n, start, years] => (
            n.to_string_lossy().parse()?,
            start.to_string_lossy().parse()?,
            years.to_string_lossy().parse()?,
        ),
        _ => return Err("expected DIR [HILLS FIRST_YEAR YEAR_COUNT]".into()),
    };
    if hills == 0 || count == 0 || first.checked_add(i32::try_from(count)?).is_none() {
        return Err("invalid inventory dimensions".into());
    }
    let mut years: Vec<Year> = (0..count)
        .map(|_| Year {
            events: vec![0; 366],
            ..Year::default()
        })
        .collect();
    let pool = rayon::ThreadPoolBuilder::new().num_threads(8).build()?;
    let mut bytes = 0;
    for start in (1..=hills).step_by(32) {
        let batch = pool.install(|| {
            (start..=hills.min(start.saturating_add(31)))
                .into_par_iter()
                .map(|id| scan(&root, id, first, count))
                .collect::<Vec<_>>()
        });
        for result in batch {
            let (len, record) = result?;
            bytes += len;
            for (sum, year) in years.iter_mut().zip(record) {
                sum.stored += year.stored;
                sum.raw += year.raw;
                for (n, event) in sum.events.iter_mut().zip(year.events) {
                    *n += event;
                }
            }
        }
    }
    eprintln!("file_bytes={bytes}");
    println!("year,compressed_bytes,raw_bytes,event_hill_days,peak_hills_in_one_day");
    let mut peak = (0, 0);
    for (i, year) in years.iter().enumerate() {
        let calendar = first + i as i32;
        let leap = calendar % 4 == 0 && (calendar % 100 != 0 || calendar % 400 == 0);
        let events = year.events.iter().copied().map(u64::from).sum::<u64>();
        // Stage 01 probe sizes on x86-64. Excludes headers, index and workspace.
        let sparse = year.stored + u64::from(hills) * (365 + u64::from(leap)) * 64 + events * 7264;
        peak = peak.max((sparse, calendar));
        println!(
            "{calendar},{},{},{events},{}",
            year.stored,
            year.raw,
            year.events.iter().max().unwrap()
        );
    }
    eprintln!(
        "peak_year={} storage_lower_bound_bytes={} lower_bound_mib={}",
        peak.1,
        peak.0,
        peak.0.div_ceil(1 << 20)
    );
    Ok(())
}

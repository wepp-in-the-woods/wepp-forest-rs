// Manual storage experiment. Limited to the inventoried interval fixtures.
// The fixed lane reservation is an experimental estimate, not a CLI default.
use super::*;
use std::io::{Read, Seek, SeekFrom};
use std::time::{Duration, Instant};

const MIB: usize = 1 << 20;
const LANE: usize = 16 * MIB;
const WORKERS: usize = 8;

struct Hill {
    index: hbp::HbpReplay,
    area: f32,
    reference: Vec<[u8; 32]>,
}

fn reserve<T>(count: usize) -> Vec<T> {
    let mut result = Vec::new();
    result.try_reserve_exact(count).unwrap();
    assert_eq!(result.capacity(), count);
    result
}

fn packed(mut days: Vec<HbpLatestEventState>, area: f32, year: i32) -> Packed {
    let n = length(year);
    days.truncate(n as usize);
    let dates: Vec<_> = (1..=n).map(|day| (year, day)).collect();
    pack(
        Shard {
            days,
            area_m2: area,
            panel: vec![],
            minor: 2,
            hourly_surfaces: true,
        },
        &dates,
        SedimentMode::Hourly,
    )
    .unwrap()
}

fn hash_day(hash: &mut Sha256, day: &Day, weights: &[f64; 24], arrival: Option<&Arrivals>) {
    hash.update(day.as_bytes());
    hash.update(weights.as_bytes());
    hash.update([u8::from(arrival.is_some())]);
    if let Some(data) = arrival {
        hash.update(data.as_bytes());
    }
}

fn validate(root: &Path, id: usize, first: i32, years: usize) -> Hill {
    let path = root.join(format!("H{id}.hbp"));
    let mut file = File::open(&path).unwrap();
    let len = usize::try_from(file.metadata().unwrap().len()).unwrap();
    assert!(len <= 4 * MIB, "outside measured input range");
    let mut bytes = reserve(len);
    bytes.resize(len, 0);
    file.read_exact(&mut bytes).unwrap();
    let mut reference = reserve(years);
    let (meta, index) = hbp::HbpReplay::index(
        &bytes,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(id as u32),
        },
        hbp::EventLayout::HourlySurfaces,
        |record| {
            let block = record.block.unwrap();
            assert!(block.raw_block_length_bytes <= 2 * MIB as u32);
            let year = first + reference.len() as i32;
            let (_, rows, weights, arrivals) = packed(record.days, record.area_m2 as f32, year);
            let mut hash = Sha256::new();
            let mut wet = arrivals.iter().peekable();
            for (d, row) in rows.iter().enumerate() {
                let a = wet.next_if(|(i, _)| *i == d).map(|(_, a)| a.as_ref());
                hash_day(&mut hash, row, &weights[d], a);
            }
            assert!(wet.next().is_none());
            reference.push(hash.finalize().into());
        },
    )
    .unwrap();
    assert_eq!(
        (
            meta.schema_major,
            meta.schema_minor,
            meta.begin_year,
            meta.npart,
            index.years().len()
        ),
        (2, 2, first, 5, years)
    );
    assert!(meta.hourly_surfaces && meta.pollutants.is_empty());
    assert_eq!(
        index.heap_bytes(),
        years * size_of::<hbp::HbpYearRange>() + 5 * 8
    );
    Hill {
        index,
        reference,
        area: meta.area_m2 as f32,
    }
}

fn read_window(path: &Path, hill: &Hill, start: usize, end: usize) -> Year {
    let blocks = &hill.index.years()[start..end];
    // All inventoried writer outputs store years consecutively.
    assert!(
        blocks
            .windows(2)
            .all(|p| p[0].stored.end == p[1].stored.start)
    );
    let span = blocks[0].stored.start..blocks.last().unwrap().stored.end;
    let mut file = File::open(path).unwrap();
    file.seek(SeekFrom::Start(span.start as u64)).unwrap();
    let mut compressed = reserve(span.len());
    compressed.resize(span.len(), 0);
    file.read_exact(&mut compressed).unwrap();
    Year {
        daily: Vec::new(),
        wet: Vec::new(),
        compressed,
    }
}

fn unpack(y: &mut Year, hill: &Hill, start: usize, j: usize, year: i32) {
    let range = &hill.index.years()[j];
    let offset = range.stored.start - hill.index.years()[start].stored.start;
    let days = hill
        .index
        .decode(j, &y.compressed[offset..offset + range.stored.len()])
        .unwrap();
    let (_, rows, weights, arrivals) = packed(days, hill.area, year);
    assert_eq!(arrivals.len(), usize::from(range.events));
    y.daily = reserve(rows.len());
    y.wet = reserve(arrivals.len());
    let mut arrivals = arrivals.into_iter().peekable();
    for (i, (d, weights)) in rows.into_iter().zip(weights).enumerate() {
        let event = arrivals.next_if(|(k, _)| *k == i).map(|(_, a)| {
            y.wet.push(Event {
                classes: d.classes,
                duration: d.duration,
                peak: d.peak,
                hours: d.hours,
                timing: d.timing.values,
                weights,
                arrivals: *a,
            });
            std::num::NonZeroUsize::new(y.wet.len()).unwrap()
        });
        y.daily.push(Base {
            loss: d.loss,
            lateral: d.lateral,
            kind: d.timing.kind,
            event,
        });
    }
    assert!(arrivals.next().is_none());
}

pub fn run() {
    let mut args = env::args().skip(1);
    let root = PathBuf::from(args.next().unwrap());
    let (hills, first, years) = match args.next().as_deref() {
        Some("1000") => (1000, 1, 3),
        Some("50000") => (50000, 1, 3),
        Some("archive-1000") => (1000, 1980, 46),
        Some("1740") => (1740, 1980, 46),
        Some("24218") => (24218, 2001, 10),
        _ => panic!("expected an inventoried fixture"),
    };
    let mib: usize = args.next().unwrap().parse().unwrap();
    let depth = args.next().map_or(1, |s| s.parse::<usize>().unwrap());
    assert!(depth > 0);
    assert!(mib >= 512 && args.next().is_none());
    let limit = mib.checked_mul(MIB).unwrap();
    let per_hill = size_of::<Hill>() + years * (size_of::<hbp::HbpYearRange>() + 32) + 5 * 8;
    let index_bytes = per_hill.checked_mul(hills).unwrap();
    assert!(index_bytes + WORKERS * LANE <= limit);
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(WORKERS)
        .build()
        .unwrap();
    let timer = Instant::now();
    let mut index = reserve(hills);
    pool.install(|| {
        (1..hills + 1)
            .into_par_iter()
            .map(|i| validate(&root, i, first, years))
            .collect_into_vec(&mut index)
    });
    assert_eq!(index.capacity(), hills);
    eprintln!("validation opens={hills} elapsed={:?}", timer.elapsed());
    let required = |j: usize| {
        let days = usize::from(length(first + j as i32));
        let mut bytes = index_bytes;
        let mut stored = 0usize;
        for hill in &index {
            let range = &hill.index.years()[j];
            let rows = days * size_of::<Base>() + usize::from(range.events) * size_of::<Event>();
            bytes = bytes.checked_add(size_of::<Year>() + rows).unwrap();
            stored = stored.checked_add(range.stored.len()).unwrap();
        }
        (bytes, stored)
    };
    let (peak, j) = (0..years)
        .map(|j| {
            let (base, stored) = required(j);
            (base.checked_add(stored).unwrap(), j)
        })
        .max()
        .unwrap();
    let need = peak
        .checked_add(LANE)
        .unwrap()
        .max(index_bytes + LANE)
        .div_ceil(MIB)
        .max(512);
    eprintln!(
        "index={index_bytes} peak_buffers={} year={} serial_workspace={LANE} estimated_mib={need}",
        peak - index_bytes,
        first + j as i32
    );
    if mib < need {
        eprintln!("rejected before replay: configured={mib} MiB estimated={need} MiB");
        std::process::exit(2);
    }

    let mut start = 0;
    let mut opens = 0;
    let mut volume = 0;
    let mut io = Duration::ZERO;
    while start < years {
        let (mut peak, mut stored) = required(start);
        let mut end = start + 1;
        // Preserve decoder concurrency when buying extra compressed years.
        while end < years && end - start < depth {
            let (base, extra) = required(end);
            let demand = peak
                .max(base)
                .checked_add(stored)
                .unwrap()
                .checked_add(extra)
                .unwrap()
                .checked_add(WORKERS * LANE)
                .unwrap();
            if demand > limit {
                break;
            }
            peak = peak.max(base);
            stored += extra;
            end += 1;
        }
        let mut resident = reserve(hills);
        let io_start = Instant::now();
        pool.install(|| {
            (0..hills)
                .into_par_iter()
                .map(|i| read_window(&root.join(format!("H{}.hbp", i + 1)), &index[i], start, end))
                .collect_into_vec(&mut resident)
        });
        io += io_start.elapsed();
        volume += stored;
        opens += hills;
        eprintln!(
            "window={}..={} stored={stored}",
            first + start as i32,
            first + end as i32 - 1
        );
        for j in start..end {
            let year = first + j as i32;
            let base = required(j).0 + stored;
            let lanes = WORKERS.min((limit - base) / LANE);
            let fill = || {
                resident
                    .par_iter_mut()
                    .zip(&index)
                    .for_each(|(y, hill)| unpack(y, hill, start, j, year))
            };
            if lanes == WORKERS {
                pool.install(fill);
            } else {
                rayon::ThreadPoolBuilder::new()
                    .num_threads(lanes)
                    .build()
                    .unwrap()
                    .install(fill);
            }
            let actual = index_bytes
                + resident.capacity() * size_of::<Year>()
                + resident.iter().map(Year::bytes).sum::<usize>();
            assert_eq!(base, actual);
            assert!(actual + lanes * LANE <= limit);
            if j == 0 {
                eprintln!("first ready={:?}", timer.elapsed());
            }
            // Consume only after the whole watershed year is resident.
            pool.install(|| {
                resident
                    .par_iter()
                    .zip(&index)
                    .enumerate()
                    .for_each(|(i, (y, hill))| {
                        let mut hash = Sha256::new();
                        for day in 0..y.daily.len() {
                            let (d, w, a) = y.get(day);
                            hash_day(&mut hash, &d, w, a);
                        }
                        assert_eq!(
                            hash.finalize()[..],
                            hill.reference[j],
                            "hill={} year={year}",
                            i + 1
                        );
                    })
            });
            eprintln!(
                "verified year={year} resident={actual} lanes={lanes} charged={}",
                actual + lanes * LANE
            );
            for y in &mut resident {
                y.daily = Vec::new();
                y.wet = Vec::new();
            }
        }
        start = end;
    }
    eprintln!(
        "replay opens={opens} bytes={volume} blocks={} read_wait={io:?} total={:?}",
        hills * years,
        timer.elapsed()
    );
}

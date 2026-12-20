// Manual HBP 2.2 feasibility probe. Compile as a child of a scratch copy of
// pass_store.rs to exercise the original private packer without changing it.
use super::*;
use openwepp_input_contract::parsers::hbp;
use sha2::{Digest, Sha256};
use std::{env, fs, path::PathBuf};

struct Base {
    loss: HillTotals,
    lateral: f32,
    kind: u32,
    event: Option<std::num::NonZeroUsize>,
}

struct Event {
    classes: [f64; 5],
    duration: f32,
    peak: f32,
    hours: f32,
    timing: ForestSources,
    weights: [f64; 24],
    arrivals: Arrivals,
}

struct Year {
    daily: Vec<Base>,
    wet: Vec<Event>,
    compressed: Vec<u8>,
}

impl Year {
    fn bytes(&self) -> usize {
        self.daily.capacity() * size_of::<Base>()
            + self.wet.capacity() * size_of::<Event>()
            + self.compressed.capacity()
    }

    fn get(&self, i: usize) -> (Day, &[f64; 24], Option<&Arrivals>) {
        let base = &self.daily[i];
        let mut day = Day {
            loss: base.loss,
            lateral: base.lateral,
            ..Day::default()
        };
        day.timing.kind = base.kind;
        if let Some(index) = base.event {
            let e = &self.wet[index.get() - 1];
            day.classes = e.classes;
            day.duration = e.duration;
            day.peak = e.peak;
            day.hours = e.hours;
            day.timing.values = e.timing;
            (day, &e.weights, Some(&e.arrivals))
        } else {
            (day, &[0.; 24], None)
        }
    }
}

const YEARS: usize = 46;
const FIRST: i32 = 1980;
#[derive(Default, Clone, Copy)]
struct Count {
    compressed: usize,
    raw: usize,
    dense: usize,
    sparse: usize,
    days: usize,
    events: usize,
}

fn hill(
    root: &Path,
    id: u32,
    calendar: &[(i32, u16)],
    keep: std::ops::Range<i32>,
) -> ([Count; YEARS], Vec<Year>, [u8; 32], usize) {
    let path = root.join(format!("H{id}.hbp"));
    let bytes = fs::read(&path).unwrap();
    let mut counts = [Count::default(); YEARS];
    let mut retained = Vec::with_capacity(keep.len());
    let mut digest = Sha256::new();
    digest.update(id.to_le_bytes());
    let options = hbp::HbpParseOptions {
        expected_hillslope_id: Some(id),
    };
    let mut consumed = 0;
    let mut check = |shard: Shard, dates: &[(i32, u16)], blocks: &[hbp::HbpPayloadBlock]| {
        let (_, rows, weights, arrivals) = pack(shard, dates, SedimentMode::Hourly).unwrap();
        let mut start = 0;
        let mut wet = 0;
        for block in blocks {
            let j = consumed;
            consumed += 1;
            assert_eq!(block.sim_year_index as usize, j + 1);
            let year = FIRST + j as i32;
            let end = start + usize::from(length(year));
            let count = arrivals[wet..].partition_point(|(i, _)| *i < end);
            let offset = block.stored_block_offset_bytes as usize;
            let len = block.stored_block_length_bytes as usize;
            let mut y = Year {
                daily: Vec::with_capacity(end - start),
                wet: Vec::with_capacity(count),
                compressed: bytes[offset..offset + len].to_vec(),
            };
            for i in start..end {
                let d = rows[i];
                digest.update(d.as_bytes());
                digest.update(weights[i].as_bytes());
                let event = if let Some((_, a)) = arrivals.get(wet).filter(|(k, _)| *k == i) {
                    digest.update(((i - start) as u32).to_le_bytes());
                    digest.update(a.as_bytes());
                    wet += 1;
                    y.wet.push(Event {
                        classes: d.classes,
                        duration: d.duration,
                        peak: d.peak,
                        hours: d.hours,
                        timing: d.timing.values,
                        weights: weights[i],
                        arrivals: **a,
                    });
                    std::num::NonZeroUsize::new(y.wet.len())
                } else {
                    None
                };
                y.daily.push(Base {
                    loss: d.loss,
                    lateral: d.lateral,
                    kind: d.timing.kind,
                    event,
                });
            }
            let mut k = wet - count;
            for i in start..end {
                let (d, w, a) = y.get(i - start);
                assert_eq!(d.as_bytes(), rows[i].as_bytes(), "day hill={id} index={i}");
                assert_eq!(
                    w.as_bytes(),
                    weights[i].as_bytes(),
                    "weights hill={id} index={i}"
                );
                if let Some(a) = a {
                    assert_eq!(arrivals[k].0, i);
                    assert!(
                        a.as_bytes() == arrivals[k].1.as_bytes(),
                        "arrivals hill={id} index={i}"
                    );
                    k += 1;
                }
            }
            assert_eq!(k, wet);
            counts[j] = Count {
                compressed: len,
                raw: block.raw_block_length_bytes as usize,
                days: end - start,
                events: count,
                sparse: y.bytes(),
                dense: len
                    + (end - start) * (size_of::<Day>() + size_of::<[f64; 24]>())
                    + count * size_of::<Arrivals>(),
            };
            if keep.contains(&year) {
                retained.push(y);
            }
            start = end;
        }
        assert_eq!((start, wet), (dates.len(), arrivals.len()));
    };
    #[cfg(annual)]
    let meta = {
        let mut offset = 0;
        hbp::scan_hbp_years(
            &bytes,
            &path,
            options,
            hbp::EventLayout::HourlySurfaces,
            |year| {
                let mut days = year.days;
                let block = year.block.unwrap();
                let len = length(FIRST + block.sim_year_index as i32 - 1) as usize;
                assert_eq!(days.len(), 366);
                days.truncate(len);
                // This fixture has only 2.2 hourly surfaces. Verify after the scan.
                check(
                    Shard {
                        days,
                        minor: 2,
                        panel: vec![],
                        area_m2: year.area_m2 as f32,
                        hourly_surfaces: true,
                    },
                    &calendar[offset..offset + len],
                    std::slice::from_ref(block),
                );
                offset += len;
            },
        )
        .unwrap()
    };
    #[cfg(replay)]
    let meta = {
        use std::io::{Read, Seek, SeekFrom};
        let (meta, index) = hbp::HbpReplay::index(
            &bytes,
            &path,
            options,
            hbp::EventLayout::HourlySurfaces,
            |_| {},
        )
        .unwrap();
        let mut file = File::open(&path).unwrap();
        let mut offset = 0;
        for (j, block) in index.years().iter().enumerate() {
            file.seek(SeekFrom::Start(block.stored.start as u64))
                .unwrap();
            let mut stored = vec![0; block.stored.len()];
            file.read_exact(&mut stored).unwrap();
            let mut days = index.decode(j, &stored).unwrap();
            let len = length(FIRST + j as i32) as usize;
            days.truncate(len);
            check(
                Shard {
                    days,
                    minor: meta.schema_minor,
                    panel: meta.pollutants.clone(),
                    area_m2: meta.area_m2 as f32,
                    hourly_surfaces: meta.hourly_surfaces,
                },
                &calendar[offset..offset + len],
                &meta.payload_blocks[j..=j],
            );
            offset += len;
        }
        meta
    };
    #[cfg(not(any(annual, replay)))]
    let meta = {
        let mut days = Vec::new();
        let meta = hbp::visit_hbp_days(&bytes, &path, options, |day| days.push(day)).unwrap();
        days.retain(|r| {
            let (year, day) = match r {
                HbpLatestEventState::EventPayload(e) => (e.calendar_year, e.julian_day),
                HbpLatestEventState::NoEvent(e) => (e.calendar_year, e.julian_day),
            };
            day <= length(year)
        });
        check(
            Shard {
                days,
                minor: meta.schema_minor,
                panel: meta.pollutants.clone(),
                area_m2: meta.area_m2 as f32,
                hourly_surfaces: meta.hourly_surfaces,
            },
            calendar,
            &meta.payload_blocks,
        );
        meta
    };
    assert_eq!(
        (
            meta.schema_major,
            meta.schema_minor,
            meta.begin_year,
            consumed
        ),
        (2, 2, FIRST, YEARS)
    );
    assert!(meta.hourly_surfaces && meta.pollutants.is_empty());
    digest.update((meta.area_m2 as f32).to_le_bytes());
    (counts, retained, digest.finalize().into(), bytes.capacity())
}

fn length(year: i32) -> u16 {
    if year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) {
        366
    } else {
        365
    }
}

pub fn run() {
    let mut args = env::args_os().skip(1);
    let root = PathBuf::from(args.next().unwrap());
    let mut next = || {
        args.next()
            .unwrap()
            .into_string()
            .unwrap()
            .parse::<i32>()
            .unwrap()
    };
    let workers = next();
    let keep = next()..next();
    assert!(
        workers > 0
            && workers <= 16
            && keep.start >= FIRST
            && keep.end <= FIRST + YEARS as i32
            && keep.start <= keep.end
    );
    let calendar: Vec<_> = (FIRST..FIRST + YEARS as i32)
        .flat_map(|year| (1..=length(year)).map(move |day| (year, day)))
        .collect();
    if let Some(id) = args.next() {
        // Isolate the highest-demand hill for a serial heap measurement.
        let id = id.into_string().unwrap().parse().unwrap();
        let (_, _, hash, _) = hill(&root, id, &calendar, keep);
        eprintln!("hill={id} packed={hash:02x?}");
        return;
    }
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(workers as usize)
        .build()
        .unwrap();
    let mut digest = Sha256::new();
    let mut max_file = (0, 0);
    let mut max_raw = (0, 0, 0);
    let mut max_events = (0, 0, 0);
    let mut total = [Count::default(); YEARS];
    let mut resident = Vec::with_capacity(keep.len() * 1740);
    eprintln!(
        "base={} event={} year_header={}",
        size_of::<Base>(),
        size_of::<Event>(),
        size_of::<Year>()
    );
    println!("hills,year,hill_days,events,compressed_bytes,dense_bytes,sparse_bytes");
    for start in (1..=1740).step_by(workers as usize) {
        let batch = pool.install(|| {
            (start..(start + workers).min(1741))
                .into_par_iter()
                .map(|id| hill(&root, id as u32, &calendar, keep.clone()))
                .collect::<Vec<_>>()
        });
        for (id, (counts, held, hash, input)) in (start..).zip(batch) {
            max_file = max_file.max((input, id));
            for (j, c) in counts.iter().enumerate() {
                max_raw = max_raw.max((c.raw, id, FIRST + j as i32));
                max_events = max_events.max((c.events, id, FIRST + j as i32));
            }
            digest.update(hash);
            for (dest, c) in total.iter_mut().zip(counts) {
                dest.compressed += c.compressed;
                dest.dense += c.dense;
                dest.sparse += c.sparse;
                dest.days += c.days;
                dest.events += c.events;
            }
            resident.extend(held);
            if id == 1000 || id == 1740 {
                for (j, c) in total.iter().enumerate() {
                    println!(
                        "{id},{},{},{},{},{},{}",
                        FIRST + j as i32,
                        c.days,
                        c.events,
                        c.compressed,
                        c.dense,
                        c.sparse
                    );
                }
                let bytes = resident.iter().map(Year::bytes).sum::<usize>();
                assert_eq!(
                    bytes,
                    keep.clone()
                        .map(|y| total[(y - FIRST) as usize].sparse)
                        .sum::<usize>()
                );
                eprintln!(
                    "hills={id} retained={bytes} header_capacity={}",
                    resident.capacity() * size_of::<Year>()
                );
            }
        }
    }
    eprintln!("max_file={max_file:?} max_raw={max_raw:?} max_events={max_events:?}");
    eprintln!(
        "directory={} year={} block={} day={}",
        size_of::<hbp::HbpDirectoryEntry>(),
        size_of::<hbp::HbpYearEntry>(),
        size_of::<hbp::HbpPayloadBlock>(),
        size_of::<HbpLatestEventState>()
    );
    eprintln!("packed_sha256={:x}", digest.finalize());
}

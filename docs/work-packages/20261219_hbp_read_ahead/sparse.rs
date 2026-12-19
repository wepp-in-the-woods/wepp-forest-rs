// Manual HBP 2.2 feasibility probe. Compile as a child of a scratch copy of
// pass_store.rs to exercise the original private packer without changing it.
use super::*;
use openwepp_input_contract::parsers::hbp;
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
) -> ([Count; YEARS], Vec<Year>) {
    let path = root.join(format!("H{id}.hbp"));
    let bytes = fs::read(&path).unwrap();
    let mut days = Vec::new();
    let meta = hbp::visit_hbp_days(
        &bytes,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(id),
        },
        |r| days.push(r),
    )
    .unwrap();
    assert_eq!(
        (
            meta.schema_major,
            meta.schema_minor,
            meta.begin_year,
            meta.payload_blocks.len()
        ),
        (2, 2, FIRST, YEARS)
    );
    // The parser validated common-year padding. Drop it before pack().
    days.retain(|r| {
        let (year, day) = match r {
            HbpLatestEventState::EventPayload(e) => (e.calendar_year, e.julian_day),
            HbpLatestEventState::NoEvent(e) => (e.calendar_year, e.julian_day),
        };
        day <= length(year)
    });
    let shard = Shard {
        days,
        minor: meta.schema_minor,
        panel: meta.pollutants,
        area_m2: meta.area_m2 as f32,
        hourly_surfaces: meta.hourly_surfaces,
    };
    let (_, rows, weights, arrivals) = pack(shard, calendar, SedimentMode::Hourly).unwrap();
    let mut counts = [Count::default(); YEARS];
    let mut retained = Vec::with_capacity(keep.len());
    let mut start = 0;
    let mut wet = 0;
    for (j, block) in meta.payload_blocks.iter().enumerate() {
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
            let event = if let Some((_, a)) = arrivals.get(wet).filter(|(k, _)| *k == i) {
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
    assert_eq!((start, wet), (calendar.len(), arrivals.len()));
    (counts, retained)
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
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(workers as usize)
        .build()
        .unwrap();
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
        for (id, (counts, held)) in (start..).zip(batch) {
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
}

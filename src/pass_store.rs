//! Validate complete histories, then read adjacent annual payloads per hill.
//! The routing pool owns the parallel phases. Only one decoded year is live.
use crate::channel::SedimentMode;
use crate::pass_boundary::{Network, routed};
use openwepp_input_contract::parsers::hbp::{self, HbpLatestEventState, HbpReplay};
use rayon::prelude::*;
use std::{
    error::Error,
    fs::File,
    io::{Read, Seek, SeekFrom},
    path::Path,
};
use wepp_forest_rs::{
    interchange::HillTotals,
    pass_day::{Arrivals, ForestSources, HillDay, HillInflow, INTERVALS},
    runfile::Constituent,
};

pub const MIB: usize = 1 << 20;
pub const MIN_MIB: usize = 512;
pub const DEFAULT_MIB: usize = 1024;

type Water = [f64; INTERVALS];

#[derive(Clone, Copy)]
pub enum Intervals<'a> {
    Full(&'a Arrivals),
    Water(&'a Water),
}

impl Intervals<'_> {
    pub fn water(self) -> impl Iterator<Item = f64> + Clone {
        (0..INTERVALS).map(move |i| match self {
            Self::Full(r) => r[i][0],
            Self::Water(w) => w[i],
        })
    }

    pub fn classes(self, i: usize) -> [f64; 5] {
        match self {
            Self::Full(r) => std::array::from_fn(|k| r[i][1 + k]),
            Self::Water(_) => [0.; 5],
        }
    }
}

pub type HillView<'a> = HillInflow<Intervals<'a>, &'a [f32; 24], &'a ForestSources>;

// Day already carries the daily surface, lateral and base volumes. Keep
// only the fields needed to reconstruct the routing view.
struct Timing {
    duration: f32,
    peak: f32,
    classes: [f64; 5],
    hourly: Option<Box<[f32; 24]>>,
    intervals: Option<Box<Arrivals>>,
    sources: Option<Box<ForestSources>>,
}

impl From<HillDay> for Timing {
    fn from(f: HillDay) -> Self {
        Self {
            duration: f.duration,
            peak: f.peak,
            classes: f.classes,
            hourly: f.hourly,
            intervals: f.intervals,
            sources: f.sources,
        }
    }
}

enum Surface {
    Full {
        flow: Timing,
        weights: [f64; 24],
    },
    Water {
        duration: f32,
        peak: f32,
        hourly: [f32; 24],
        water: Box<Water>,
    },
}

#[derive(Default)]
pub struct Day {
    pub recharge: f64,
    pub loss: HillTotals,
    // Routing rounds lateral and tile separately, LOSS adds the doubles.
    lateral: f32,
    pub hours: f32,
    surface: Option<Box<Surface>>,
}

impl Day {
    fn decode(
        record: HbpLatestEventState,
        mode: SedimentMode,
    ) -> Result<((i32, u16), Self), Box<dyn Error>> {
        let loss = HillTotals::from(&record);
        let hours = match &record {
            HbpLatestEventState::EventPayload(e) => Some(e.time_of_concentration_hours as f32),
            HbpLatestEventState::NoEvent(_) => None,
        };
        let weights = if mode == SedimentMode::Daily {
            [0.; 24]
        } else {
            source_weights(&record, mode)?
        };
        let (date, mut flow) = HillDay::from_record(record)?;
        // Explicit runoff routing redistributes each class with water shares.
        if mode == SedimentMode::Runoff
            && let Some(rows) = &mut flow.intervals
        {
            let volume = rows.iter().map(|r| r[0]).sum::<f64>();
            for r in rows.iter_mut() {
                let share = r[0] / volume;
                r[1..].copy_from_slice(&flow.classes.map(|m| m * share));
            }
        }
        Ok((
            date,
            Self {
                loss,
                recharge: 0.,
                lateral: flow.lateral,
                hours: hours.unwrap_or_default(),
                surface: hours.map(|_| {
                    Box::new(Surface::Full {
                        flow: flow.into(),
                        weights,
                    })
                }),
            },
        ))
    }

    pub fn arrivals(&self) -> Option<&Arrivals> {
        // Only particulate attribution needs the dense rows.
        match self.surface.as_deref()? {
            Surface::Full { flow, .. } => flow.intervals.as_deref(),
            Surface::Water { .. } => None,
        }
    }

    fn weights(&self) -> &[f64; 24] {
        match self.surface.as_deref() {
            Some(Surface::Full { weights, .. }) => weights,
            _ => &[0.; 24],
        }
    }

    fn inflow(&self, hourly: bool) -> HillView<'_> {
        let mut view = HillView {
            surface: self.loss.runoff as f32,
            lateral: self.lateral,
            base: self.loss.base as f32,
            ..Default::default()
        };
        match self.surface.as_deref() {
            Some(Surface::Water {
                duration,
                peak,
                hourly,
                water,
            }) => {
                view.duration = *duration;
                view.peak = *peak;
                view.hourly = Some(hourly);
                view.intervals = Some(Intervals::Water(water));
            }
            Some(Surface::Full { flow: f, .. }) => {
                view.duration = f.duration;
                view.peak = f.peak;
                view.classes = f.classes;
                view.sources = f.sources.as_deref();
                view.hourly = f.hourly.as_deref();
                view.intervals = f.intervals.as_deref().map(Intervals::Full);
            }
            None if hourly => {
                // Preserve hourly timing for slow flow on dry dates.
                view.hourly = Some(&[0.; 24]);
            }
            None => {}
        }
        view
    }
}

struct Hill<'a> {
    path: &'a Path,
    index: HbpReplay,
    hourly: bool,
    stored: Vec<u8>,
    days: Vec<Day>,
}

#[derive(Default)]
struct Year {
    calendar: i32,
    days: usize,
    stored: usize,
    decoded: usize,
    separate: bool,
}

// Keep 2.x admission and batch boundaries stable. Its former allocation
// is a conservative reservation for the smaller common representation.
fn legacy_event_bytes(minor: u16) -> usize {
    const OLD: usize = size_of::<HillDay>() + size_of::<[f64; 24]>();
    const {
        assert!(size_of::<Surface>() <= OLD);
    }
    OLD + match minor {
        0 => 0,
        1 => size_of::<ForestSources>(),
        _ => size_of::<Arrivals>() + size_of::<[f32; 24]>(),
    }
}

impl Year {
    fn add(&mut self, range: &hbp::HbpYearRange, minor: u16) -> Result<(), Box<dyn Error>> {
        // Nominal payload sizes only. Parser workspace, indexes and allocator
        // overhead belong to the worker's headroom, not the batch planner.
        let event = legacy_event_bytes(minor);
        let rows = self.days * size_of::<Day>() + usize::from(range.events) * event;
        self.account(range.stored.len(), rows)
    }

    fn account(&mut self, stored: usize, rows: usize) -> Result<(), Box<dyn Error>> {
        self.stored = self
            .stored
            .checked_add(stored)
            .ok_or("HBP stored size overflow")?;
        self.decoded = self
            .decoded
            .checked_add(rows)
            .ok_or("HBP decoded size overflow")?;
        Ok(())
    }
}

fn admit(years: &[Year], mib: usize) -> Result<(), Box<dyn Error>> {
    let mut peak = (0, 0);
    for year in years {
        let bytes = year
            .stored
            .checked_add(year.decoded)
            .ok_or("HBP annual size overflow")?;
        peak = peak.max((bytes, year.calendar));
    }
    let required = peak.0.div_ceil(MIB);
    if required > mib {
        let year = peak.1;
        return Err(format!(
            "HBP year {year} exceeds configured {mib} MiB. Estimated minimum {required} MiB. \
             Retry with --pass-memory-mib {required} on a worker with sufficient memory"
        )
        .into());
    }
    Ok(())
}

// The compressed allocation lives until the last year in this batch.
fn batch_end(years: &[Year], start: usize, limit: usize) -> usize {
    let mut remaining = limit;
    let mut decoded = 0;
    for (j, y) in years.iter().enumerate().skip(start) {
        decoded = decoded.max(y.decoded);
        if (j > start && y.separate) || decoded > remaining || y.stored > remaining - decoded {
            return j;
        }
        remaining -= y.stored;
    }
    years.len()
}

fn read_blocks(path: &Path, span: std::ops::Range<usize>) -> Result<Vec<u8>, Box<dyn Error>> {
    let mut file = File::open(path)?;
    file.seek(SeekFrom::Start(span.start as u64))?;
    let mut bytes = Vec::new();
    bytes.try_reserve_exact(span.len())?;
    bytes.resize(span.len(), 0);
    file.read_exact(&mut bytes)?;
    Ok(bytes)
}

impl Hill<'_> {
    fn load(
        &mut self,
        start: usize,
        end: usize,
        j: usize,
        mode: SedimentMode,
    ) -> Result<(), Box<dyn Error>> {
        let ranges = self.index.years();
        let first = ranges[start].stored.start;
        if j == start {
            self.stored = read_blocks(self.path, first..ranges[end - 1].stored.end)?;
        }
        let range = &ranges[j].stored;
        let records = self
            .index
            .decode(j, &self.stored[range.start - first..range.end - first])?;
        self.days.try_reserve_exact(records.len())?;
        for record in records.into_iter().filter(routed) {
            self.days.push(Day::decode(record, mode)?.1);
        }
        Ok(())
    }
}

struct Recharge {
    shard: crate::pass_boundary::RechargeShard,
    stored: Vec<u8>,
    days: Vec<Day>,
    digest: [u8; 32],
}

pub struct PassStore<'a> {
    recharge: Vec<Recharge>,
    pub panels: Vec<Vec<Constituent>>,
    pub areas: Vec<f32>,
    hills: Vec<Hill<'a>>,
    pool: &'a rayon::ThreadPool,
    mode: SedimentMode,
    years: Vec<Year>,
    limit: usize,
    batch: std::ops::Range<usize>,
    next_year: usize,
    dates: std::ops::Range<usize>,
}

fn inspect(
    network: &Network,
    id: i32,
    calendar: &[(i32, u16)],
    years: &[Year],
    mode: SedimentMode,
) -> Result<(hbp::HbpParseResult, HbpReplay, Option<SedimentMode>), Box<dyn Error>> {
    let mut detected = (mode != SedimentMode::Auto).then_some(mode);
    let mut dates = calendar.iter();
    let mut error = None;
    let mut blocks = years.iter();
    // Stage science checks privately. The parser owns format error priority
    // and can resolve the timing family after several dry years.
    let (meta, index) = network.index(id, |mut year| {
        if error.is_some() {
            return;
        }
        year.days.retain(routed);
        let Some(expected) = blocks.next() else {
            error = Some("incomplete pass history".into());
            return;
        };
        if year.days.len() != expected.days {
            error = Some("HBP year length differs from climate".into());
            return;
        }
        if detected.is_none() {
            detected = event_profile(&year.days);
        }
        let timing = detected.unwrap_or(SedimentMode::Hourly);
        for (record, &date) in year.days.into_iter().zip(dates.by_ref()) {
            match Day::decode(record, timing) {
                Ok((key, _)) => {
                    if key != date {
                        error = Some(
                            format!("HBP calendar differs from climate: {key:?} vs {date:?}")
                                .into(),
                        );
                        break;
                    }
                }
                Err(e) => {
                    error = Some(e);
                    break;
                }
            }
        }
    })?;
    if !meta.pollutants.is_empty() && !matches!(mode, SedimentMode::Auto | SedimentMode::Hourly) {
        return Err("pollutants require auto or hourly sediment routing".into());
    }
    if let Some(e) = error {
        return Err(e);
    }
    if dates.next().is_some() {
        return Err("HBP ended before climate".into());
    }
    Ok((meta, index, detected))
}

impl<'a> PassStore<'a> {
    pub fn open(
        network: &'a Network,
        calendar: &[(i32, u16)],
        pool: &'a rayon::ThreadPool,
        mib: usize,
        mode: SedimentMode,
    ) -> Result<(Self, SedimentMode), Box<dyn Error>> {
        if calendar.is_empty() {
            return Err("empty watershed climate".into());
        }
        let mut years: Vec<_> = calendar
            .chunk_by(|a, b| a.0 == b.0)
            .map(|dates| Year {
                calendar: dates[0].0,
                days: dates.len(),
                ..Default::default()
            })
            .collect();
        let mut hills = Vec::with_capacity(network.passes.len());
        let mut panels: Vec<Vec<Constituent>> = Vec::with_capacity(network.passes.len());
        let mut areas = Vec::with_capacity(network.passes.len());
        let mut profile = None;
        let mut all_paired = true;
        // Keep at most one full directory per worker. Consume in hill order.
        for paths in network.passes.chunks(pool.current_num_threads()) {
            let first = hills.len() + 1;
            let indexed = pool.install(|| {
                (first..first + paths.len())
                    .into_par_iter()
                    .map(|id| {
                        inspect(network, id as i32, calendar, &years, mode)
                            .map_err(|e| format!("HBP hill {id}: {e}"))
                    })
                    .collect::<Vec<_>>()
            });
            for (path, result) in paths.iter().zip(indexed) {
                let (meta, index, detected) = result?;
                if let Some(first) = panels.first()
                    && !wepp_forest_rs::runfile::same_panel(first, &meta.pollutants)
                {
                    return Err(format!(
                        "pollutant IDs or names differ between hills 1 and {}",
                        panels.len() + 1
                    )
                    .into());
                }
                if let Some(next) = detected
                    && profile.replace(next).is_some_and(|p| p != next)
                {
                    return Err("mixed daily and hourly HBP events in watershed".into());
                }
                let mut previous = None;
                for (y, r) in years.iter_mut().zip(index.years()) {
                    y.add(r, meta.schema_minor)?;
                    y.separate |= previous.is_some_and(|end| end != r.stored.start);
                    previous = Some(r.stored.end);
                }
                all_paired &= meta.schema_minor >= 1;
                panels.push(meta.pollutants);
                areas.push(meta.area_m2 as f32);
                hills.push(Hill {
                    path,
                    index,
                    hourly: meta.hourly_surfaces,
                    stored: Vec::new(),
                    days: Vec::new(),
                });
            }
        }
        admit(&years, mib)?;
        let mode = profile.unwrap_or(if all_paired {
            SedimentMode::Hourly
        } else {
            SedimentMode::Daily
        });
        Ok((
            Self {
                recharge: Vec::new(),
                panels,
                areas,
                hills,
                pool,
                mode,
                years,
                limit: mib * MIB,
                batch: 0..0,
                next_year: 0,
                dates: 0..0,
            },
            mode,
        ))
    }

    pub fn start_day(&mut self, day: usize) -> Result<(), Box<dyn Error>> {
        if day != self.dates.end {
            return Ok(());
        }
        let j = self.next_year;
        // The complete recharge scan already decoded the first year.
        if j == 0 && !self.recharge.is_empty() {
            self.dates = day..day + self.years[0].days;
            self.next_year = 1;
            return Ok(());
        }
        let refill = j == self.batch.end;
        let batch = if refill {
            j..batch_end(&self.years, j, self.limit)
        } else {
            self.batch.clone()
        };
        let year = &self.years[j];
        // Release the entire previous allocation before any worker refills.
        for (days, stored) in self
            .hills
            .iter_mut()
            .map(|h| (&mut h.days, &mut h.stored))
            .chain(
                self.recharge
                    .iter_mut()
                    .map(|h| (&mut h.days, &mut h.stored)),
            )
        {
            *days = Vec::new();
            if refill {
                *stored = Vec::new();
            }
        }
        let error = self.pool.install(|| {
            let failure = |i: usize, e: Box<dyn Error>| {
                format!("HBP hill {} year {}: {e}", i + 1, year.calendar)
            };
            if self.recharge.is_empty() {
                self.hills
                    .par_iter_mut()
                    .enumerate()
                    .find_map_first(|(i, h)| {
                        h.load(batch.start, batch.end, j, self.mode)
                            .err()
                            .map(|e| failure(i, e))
                    })
            } else {
                self.recharge
                    .par_iter_mut()
                    .enumerate()
                    .find_map_first(|(i, h)| h.load(&batch, j, refill).err().map(|e| failure(i, e)))
            }
        });
        if let Some(error) = error {
            // A later cached block may fail its own digest. Retry from disk.
            if !refill {
                self.batch.end = j;
            }
            return Err(error.into());
        }
        self.batch = batch;
        self.next_year += 1;
        self.dates = day..day + year.days;
        Ok(())
    }

    pub fn get(&self, hill: usize, day: usize) -> &Day {
        let rows = if self.recharge.is_empty() {
            &self.hills[hill].days
        } else {
            &self.recharge[hill].days
        };
        &rows[day - self.dates.start]
    }
    pub fn weights(&self, hill: usize, day: usize) -> Option<&[f64; 24]> {
        (self.mode != SedimentMode::Daily).then(|| self.get(hill, day).weights())
    }
    pub fn inflow(&self, hill: usize, day: usize) -> HillView<'_> {
        self.get(hill, day)
            .inflow(!self.recharge.is_empty() || self.hills[hill].hourly)
    }
}
// Inspect the validated payload rather than assuming minor 1 implies
// hourly sediment. Forest SRC3 also uses HBP 2.1 and has no mass bins.
fn event_profile(days: &[HbpLatestEventState]) -> Option<SedimentMode> {
    days.iter().find_map(|record| match record {
        HbpLatestEventState::NoEvent(_) => None,
        HbpLatestEventState::EventPayload(e) => Some(
            if e.hourly_runoff_volume_m3.is_empty() && e.hourly_sediment_mass_kg.is_empty() {
                SedimentMode::Daily
            } else {
                SedimentMode::Hourly
            },
        ),
    })
}
// Both trials keep Forest's five ordinal classes and daily concentration-derived
// masses. The hourly profile changes only their time of arrival. Diameters vary
// by soil, so transport uses the receiving channel's properties for each class.
fn source_weights(
    record: &HbpLatestEventState,
    mode: SedimentMode,
) -> Result<[f64; 24], Box<dyn Error>> {
    let HbpLatestEventState::EventPayload(e) = record else {
        return Ok([0.; 24]);
    };
    let q = &e.hourly_runoff_volume_m3;
    let m = &e.hourly_sediment_mass_kg;
    if (q.len(), m.len()) != (24, 24) {
        return Err("interval sediment requires paired hourly HBP events".into());
    }
    let v = q.iter().sum::<f64>();
    let kg = m.iter().sum::<f64>();
    let peak = q.iter().copied().fold(0., f64::max) / 3600.;
    let gross = e.total_detachment_kg + e.total_deposition_kg;
    let concentration = e.sediment_concentration_kg_m3.iter().sum::<f64>();
    // PS02 stores volume, detachment and deposition at 1e-9 resolution.
    // Forest hourly_route.for rounds each gross mass to REAL. sloss.for
    // converts the sum of hourly exports to REAL, then uses width, runoff
    // and length to form five concentrations. Bound those conversions,
    // products and divisions separately from summing the f64 hour bins.
    let real_eps = f64::from(f32::EPSILON);
    let gross_error = 1e-9 + (real_eps + 256. * f64::EPSILON) * gross;
    let class_error = (8. * real_eps + 32. * f64::EPSILON) * kg;
    if ![v, kg, peak, gross, concentration]
        .iter()
        .all(|x| x.is_finite())
        || v <= 0.
        || (v - e.runoff_volume_m3).abs() > 0.5e-9 + 24. * f64::EPSILON * v
        || (peak - e.peak_runoff_m3_s).abs() > 32. * real_eps * peak
        || (kg - e.total_detachment_kg + e.total_deposition_kg).abs() > gross_error
        || (v * concentration - kg).abs() > class_error
        || q.iter().zip(m).any(|(v, m)| *v == 0. && *m > 0.)
    {
        return Err(format!(
            "inconsistent hourly HBP on {}/{}: {v} m3, {peak} m3/s, {kg} kg",
            e.calendar_year, e.julian_day
        )
        .into());
    }
    if kg == 0. {
        return Ok([0.; 24]);
    }
    Ok(std::array::from_fn(|i| {
        if mode == SedimentMode::Runoff {
            q[i] / v
        } else {
            m[i] / kg
        }
    }))
}

#[cfg(test)]
mod tests {
    use super::*;
    use wepp_forest_rs::pass_day::INTERVALS;

    #[test]
    fn small_grand_lake_event_reaches_the_inlet() {
        use wepp_forest_rs::runfile::PassLayout;
        use wepp_forest_rs::{
            continuous::{Output, run_output},
            runfile::Watershed,
        };
        let tmp = tempfile::tempdir().unwrap();
        let dir = tmp.path();
        let cases = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/run-files");
        let read = |name: &str| std::fs::read_to_string(cases.join(name)).unwrap();
        let hill = dir.join("p1.run.toml");
        // Keep the TOML paths relative. Windows separators are escapes in quoted strings.
        for name in ["p1.man", "p1.slp", "p1.sol", "pmetpara.txt"] {
            std::fs::copy(cases.join("../delicate-game").join(name), dir.join(name)).unwrap();
        }
        let text = format!(
            "distributed_hydrology = false\n{}",
            read("p1.run.toml").replace("../delicate-game/", "")
        );
        let mut rows = read("p1.cli")
            .lines()
            .map(str::to_owned)
            .collect::<Vec<_>>();
        rows[15] = rows[15].replacen("80.0", "30.0", 1);
        std::fs::write(dir.join("p1.cli"), rows.join("\n") + "\n").unwrap();
        std::fs::write(dir.join("pw0.str"), read("pw0.str")).unwrap();
        let deck = cases.join("pw0.run.toml");
        let mut inputs = Watershed::read(&deck).unwrap().inputs;
        std::fs::create_dir(dir.join("output")).unwrap();
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(1)
            .build()
            .unwrap();
        let calendar = (1..=365).map(|j| (1, j)).collect::<Vec<_>>();
        for (mode, layout, hourly) in [
            (Output::Pass(1), PassLayout::Standard, true),
            (Output::ForestPass(1), PassLayout::ForestSources, true),
            (Output::Pass(1), PassLayout::Standard, false),
        ] {
            std::fs::write(
                &hill,
                if hourly {
                    text.clone()
                } else {
                    text.replace("\"hourly\"", "\"daily\"")
                },
            )
            .unwrap();
            let mut pass = Vec::new();
            run_output(&hill, None, mode, &mut pass).unwrap();
            std::fs::write(dir.join("output/H1.hbp"), pass).unwrap();
            inputs.pass_layout = Some(layout);
            let network = Network::open(&dir.join("pw0.run.toml"), &inputs).unwrap();
            let (mut store, profile) =
                PassStore::open(&network, &calendar, &pool, DEFAULT_MIB, SedimentMode::Auto)
                    .unwrap();
            if hourly && layout == PassLayout::Standard {
                let path = dir.join("output/H1.hbp");
                let mut bytes = std::fs::read(&path).unwrap();
                let offset = store.hills[0].index.years()[0].stored.start;
                bytes[offset] ^= 1;
                std::fs::write(&path, &bytes).unwrap();
                let err = store.start_day(0).unwrap_err().to_string();
                assert!(
                    err.contains("HBP hill 1 year 1") && err.contains("changed"),
                    "{err}"
                );
                bytes[offset] ^= 1;
                std::fs::write(path, bytes).unwrap();
                let mut wrong = calendar.clone();
                wrong[4].1 += 1;
                let err = PassStore::open(&network, &wrong, &pool, DEFAULT_MIB, SedimentMode::Auto)
                    .err()
                    .unwrap();
                assert!(err.to_string().contains("calendar differs"));
            }
            let mut daily = Vec::new();
            run_output(&hill, None, Output::Daily, &mut daily).unwrap();
            let daily = String::from_utf8(daily).unwrap();
            for (i, line) in daily.lines().skip(1).enumerate() {
                store.start_day(i).unwrap();
                let flow = store.inflow(0, i);
                let r = line
                    .split(',')
                    .map(|v| v.parse::<f64>().unwrap())
                    .collect::<Vec<_>>();
                let vol = r[15] * 372.4 * 248.9 / 1000.;
                let kg = r[17] * 372.4;
                if i == 0 && hourly {
                    assert!(vol > 0. && r[15] < 1. && kg > 0.);
                }
                let close = |a: f64, b: f64| {
                    assert!(
                        (a - b).abs() <= 0.5e-9 + 8. * f64::from(f32::EPSILON) * b,
                        "day {}: {a} vs {b}",
                        i + 1
                    )
                };
                close(flow.surface.into(), vol);
                close(flow.lateral.into(), r[6] * 372.4 * 248.9 / 1000.);
                close(flow.classes.iter().sum(), kg);
                if vol > 0. {
                    assert!(flow.peak.is_finite() && flow.peak > 0.);
                    assert!(store.get(0, i).hours.is_finite());
                    if profile == SedimentMode::Hourly {
                        let water = flow.hourly.unwrap();
                        let weights = store.weights(0, i).unwrap();
                        close(water[0].into(), vol);
                        assert_eq!(&water[1..], &[0.; 23]);
                        assert_eq!(weights[0], 1.);
                        assert_eq!(&weights[1..], &[0.; 23]);
                        // First-hour SLOSS mixture. Both coarsest classes
                        // have zero export for this storm.
                        for (mass, fraction) in flow.classes.into_iter().zip([
                            0.14896052010685482,
                            0.5212096226035714,
                            0.32982985728957387,
                            0.,
                            0.,
                        ]) {
                            close(mass, fraction * kg);
                        }
                    }
                } else {
                    assert_eq!(flow.classes, [0.; 5]);
                }
            }
        }
    }
    #[test]
    fn decoded_event_preserves_source_weights_timing_and_routing_precision() {
        use openwepp_input_contract::parsers::hbp::HbpLatestEventPayload;
        let sources = std::array::from_fn(|i| (i + 1) as f64);
        let event = HbpLatestEventState::EventPayload(HbpLatestEventPayload {
            calendar_year: 2000,
            julian_day: 1,
            sim_year_index: 1,
            forest_source_components: Some(Box::new(sources)),
            runoff_volume_m3: 4.,
            subsurface_flow_volume_m3: 1.00000005,
            tile_drainage_volume_m3: 0.00000005,
            baseflow_volume_m3: 0.2,
            duration_seconds: 7200.,
            time_of_concentration_hours: 1.25,
            peak_runoff_m3_s: 0.25,
            total_detachment_kg: 0.5,
            total_deposition_kg: -0.25,
            deep_seepage_volume_m3: 0.,
            particle_diameter_m: vec![],
            sediment_concentration_kg_m3: vec![0.125; 5],
            particle_flow_fraction: vec![],
            hourly_runoff_volume_m3: vec![],
            intervals: None,
            hourly_sediment_mass_kg: vec![],
        });
        assert!(source_weights(&event, SedimentMode::Hourly).is_err());
        assert_eq!(event_profile(&[]), None);
        assert_eq!(
            event_profile(std::slice::from_ref(&event)),
            Some(SedimentMode::Daily)
        );
        let (date, day) = Day::decode(event, SedimentMode::Daily).unwrap();
        assert_eq!(date, (2000, 1));
        let hill = day.inflow(false);
        assert_eq!(day.hours, 1.25);
        assert_eq!(hill.classes, [0.5; 5]);
        assert_eq!(hill.lateral, 1.);
        assert_ne!(hill.lateral, 1.0000001_f32);
        let source = hill.sources.unwrap();
        assert_eq!(
            (source.storm_volume, source.storm_peak, source.return_volume),
            (1., 2., 3.)
        );
        assert_eq!(source.weights, std::array::from_fn(|i| (i + 4) as f32));
    }

    fn paired_event() -> openwepp_input_contract::parsers::hbp::HbpLatestEventPayload {
        openwepp_input_contract::parsers::hbp::HbpLatestEventPayload {
            calendar_year: 2000,
            julian_day: 1,
            sim_year_index: 1,
            forest_source_components: None,
            runoff_volume_m3: 4.,
            subsurface_flow_volume_m3: 0.,
            tile_drainage_volume_m3: 0.,
            baseflow_volume_m3: 0.,
            duration_seconds: 4800.,
            time_of_concentration_hours: 1.,
            peak_runoff_m3_s: 3. / 3600.,
            total_detachment_kg: 3.,
            total_deposition_kg: 1.,
            deep_seepage_volume_m3: 0.,
            particle_diameter_m: vec![0.001; 5],
            sediment_concentration_kg_m3: vec![0.1; 5],
            particle_flow_fraction: vec![0.2; 5],
            hourly_runoff_volume_m3: vec![0.; 24],
            intervals: None,
            hourly_sediment_mass_kg: vec![0.; 24],
        }
    }

    #[test]
    fn moving_the_date_cut_preserves_both_inlet_hours() {
        let pulses = [(22, 2), (23, 1), (0, 1)];
        let mut days = Vec::new();
        let calendar = [(2000, 1), (2000, 2), (2000, 3)];
        for ((start, count), (_, date)) in pulses.into_iter().zip(calendar) {
            let mut e = paired_event();
            e.julian_day = date;
            e.duration_seconds = 3600. * count as f64;
            e.peak_runoff_m3_s = 0.75 / 3600.;
            e.runoff_volume_m3 = 0.75 * count as f64;
            e.subsurface_flow_volume_m3 = 0.006 * count as f64;
            e.total_detachment_kg = 1.5 * count as f64;
            e.total_deposition_kg = 0.;
            e.sediment_concentration_kg_m3.fill(0.4);
            e.hourly_runoff_volume_m3[start..start + count].fill(0.75);
            e.hourly_sediment_mass_kg[start..start + count].fill(1.5);
            days.push(
                Day::decode(HbpLatestEventState::EventPayload(e), SedimentMode::Hourly)
                    .unwrap()
                    .1,
            );
        }
        for (i, (start, count)) in pulses.into_iter().enumerate() {
            let hill = days[i].inflow(true);
            assert_eq!(hill.surface, 0.75 * count as f32);
            assert_eq!(hill.slow(), 0.006 * count as f32);
            let water = hill.hourly.unwrap();
            for (h, &volume) in water.iter().enumerate() {
                let wet = (start..start + count).contains(&h);
                assert_eq!(volume, if wet { 0.75 } else { 0. });
                for mass in hill.classes {
                    let arrival = mass * days[i].weights()[h];
                    assert!((arrival - if wet { 0.3 } else { 0. }).abs() <= f64::EPSILON * mass);
                }
            }
        }
    }

    #[test]
    fn paired_timing_checks_the_hbp_ledger_before_selecting_weights() {
        let mut e = paired_event();
        e.hourly_runoff_volume_m3[..2].copy_from_slice(&[3., 1.]);
        e.hourly_sediment_mass_kg[1] = 2.;
        let event = HbpLatestEventState::EventPayload(e.clone());
        assert_eq!(
            source_weights(&event, SedimentMode::Runoff).unwrap()[..2],
            [0.75, 0.25]
        );
        assert_eq!(
            source_weights(&event, SedimentMode::Hourly).unwrap()[..2],
            [0., 1.]
        );
        // Forest a5f02931c, M4 H3 year 1 day 138. Gross mass and the
        // concentration sum round independently of the HBP hourly doubles.
        let mut native = e.clone();
        native.hourly_runoff_volume_m3[..2]
            .copy_from_slice(&[79.32253201607287, 9.767861050333382]);
        native.runoff_volume_m3 = 89.090393066;
        native.peak_runoff_m3_s = 0.022034036671131352;
        native.hourly_sediment_mass_kg[0] = 362.66335712545083;
        native.hourly_sediment_mass_kg[1] = 0.;
        native.total_detachment_kg = 362.663360596;
        native.total_deposition_kg = 0.;
        native.sediment_concentration_kg_m3 = vec![
            0.08043771982192993,
            0.3549680709838867,
            0.556876540184021,
            1.1592060327529907,
            1.9192466735839844,
        ];
        native.particle_flow_fraction = vec![
            0.019759999588131905,
            0.08719999343156815,
            0.13680000603199005,
            0.2847657799720764,
            0.47147423028945923,
        ];
        assert!(
            source_weights(
                &HbpLatestEventState::EventPayload(native),
                SedimentMode::Hourly
            )
            .is_ok()
        );
        for i in 0..6 {
            let mut bad = e.clone();
            match i {
                0 => bad.runoff_volume_m3 += 0.1,
                1 => bad.peak_runoff_m3_s *= 2.,
                2 => bad.total_detachment_kg += 1.,
                3 => bad.sediment_concentration_kg_m3[0] += 1.,
                4 => bad.hourly_sediment_mass_kg.swap(1, 2),
                _ => bad.hourly_sediment_mass_kg.clear(),
            }
            let event = HbpLatestEventState::EventPayload(bad);
            assert!(source_weights(&event, SedimentMode::Runoff).is_err());
        }
    }

    #[test]
    fn rollover_uses_buffered_bytes_then_reports_the_first_failed_hill() {
        use std::fs;
        use wepp_forest_rs::{
            continuous::{Output, run_output},
            runfile::{Pass, Watershed},
        };

        let tmp = tempfile::tempdir().unwrap();
        let dir = tmp.path();
        let examples = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples");
        let mut inputs = Watershed::read(&examples.join("run-files/pw0.run.toml"))
            .unwrap()
            .inputs;
        inputs.hillslopes_block.push(Pass {
            hillslope_id: 2,
            pass_file: "output/H2.hbp".into(),
        });
        fs::create_dir(dir.join("output")).unwrap();
        fs::write(dir.join("pw0.str"), "99.1\n2 1 2 0 0 0 0 0 0 0\n").unwrap();
        let network = Network::open(&dir.join("pw0.run.toml"), &inputs).unwrap();
        let original = [1, 2].map(|id| {
            let mut bytes = Vec::new();
            run_output(
                &examples.join("delicate-game/p1.run.toml"),
                None,
                Output::Pass(id),
                &mut bytes,
            )
            .unwrap();
            bytes
        });
        let calendar: Vec<_> = (1..=3)
            .flat_map(|year| (1..=365).map(move |day| (year, day)))
            .collect();
        for workers in [1, 16] {
            for (path, bytes) in network.passes.iter().zip(&original) {
                fs::write(path, bytes).unwrap();
            }
            let pool = rayon::ThreadPoolBuilder::new()
                .num_threads(workers)
                .build()
                .unwrap();
            let (mut store, _) =
                PassStore::open(&network, &calendar, &pool, DEFAULT_MIB, SedimentMode::Auto)
                    .unwrap();
            // Force a real refill using the tiny fixture, without changing the CLI floor.
            let [a, b, _] = store.years.as_slice() else {
                panic!("expected three years")
            };
            store.limit = a.stored + b.stored + a.decoded.max(b.decoded);
            store.start_day(0).unwrap();
            assert_eq!(store.batch, 0..2);
            let mut changed = original[0].clone();
            changed[store.hills[0].index.years()[2].stored.start] ^= 1;
            fs::write(&network.passes[0], changed).unwrap();
            fs::write(&network.passes[1], []).unwrap();

            // The second year is already buffered, even though H2 is now empty.
            store.start_day(365).unwrap();
            assert_eq!(store.dates, 365..730);
            let error = store.start_day(730).unwrap_err().to_string();
            assert!(
                error.contains("HBP hill 1 year 3") && error.contains("changed"),
                "{error}"
            );
            assert_eq!(store.batch, 0..2, "failed refill advanced the batch");
            fs::write(&network.passes[0], &original[0]).unwrap();
            let error = store.start_day(730).unwrap_err().to_string();
            assert!(error.contains("HBP hill 2 year 3"), "{error}");
            fs::write(&network.passes[1], &original[1]).unwrap();
            store.start_day(730).unwrap();
            assert_eq!(store.batch, 2..3);
            assert_eq!(store.dates, 730..1095);
        }
    }

    #[test]
    fn batch_uses_largest_decoded_year_and_stops_at_a_gap() {
        let mut years = [100, 180, 100, 100].map(|decoded| Year {
            calendar: 2001,
            days: 365,
            stored: 10,
            decoded,
            separate: false,
        });
        assert_eq!(batch_end(&years, 0, 200), 2);
        assert_eq!(batch_end(&years, 2, 200), 4);
        assert_eq!(batch_end(&years, 0, 199), 1);
        years[2].separate = true;
        assert_eq!(batch_end(&years, 0, 1000), 2);
        assert_eq!(batch_end(&years, 2, 1000), 4);
    }

    #[test]
    fn nominal_target_rounds_up_for_late_peak_and_retries_at_exact_fit() {
        let mut years = [
            Year::default(),
            Year {
                calendar: 2002,
                stored: 512 * MIB,
                decoded: 1,
                ..Default::default()
            },
        ];
        let err = admit(&years, 512).unwrap_err().to_string();
        for key in ["2002", "512 MiB", "--pass-memory-mib 513"] {
            assert!(err.contains(key), "{err}");
        }
        admit(&years, 513).unwrap();
        years[1].decoded = usize::MAX;
        assert!(admit(&years, 513).is_err());
    }

    #[test]
    fn interval_events_move_into_immutable_views() {
        for (date, k, i, kg) in [(1, 0, 143, 1.), (2, 4, 1, 3.)] {
            let mut e = paired_event();
            e.julian_day = date;
            e.total_detachment_kg = kg;
            e.total_deposition_kg = 0.;
            e.sediment_concentration_kg_m3.fill(0.);
            e.sediment_concentration_kg_m3[k] = kg / 4.;
            e.hourly_runoff_volume_m3[i / 6] = 4.;
            e.hourly_sediment_mass_kg[i / 6] = kg;
            e.peak_runoff_m3_s = 4. / 3600.;
            let mut rows = Box::new([[0.; 6]; INTERVALS]);
            rows[i][0] = 4.;
            rows[i][k + 1] = kg;
            let original = rows.as_ptr();
            e.intervals = Some(rows);
            let (_, day) =
                Day::decode(HbpLatestEventState::EventPayload(e), SedimentMode::Hourly).unwrap();
            let h = day.inflow(true);
            assert_eq!(h.classes[k], kg);
            let super::Intervals::Full(r) = h.intervals.unwrap() else {
                panic!()
            };
            assert_eq!(original, r.as_ptr());
            assert!(std::ptr::eq(r, day.arrivals().unwrap()));
            assert_eq!((r[i][0], r[i][k + 1]), (4., kg));
            assert_eq!(r.iter().flatten().sum::<f64>(), 4. + kg);
        }
        let dry = Day::default();
        assert!(dry.inflow(true).intervals.is_none());
        assert_eq!(dry.inflow(true).hourly, Some(&[0.; 24]));
        assert!(dry.inflow(false).hourly.is_none());
    }
}

/// Validated annual recharge inputs, independent of the legacy routing mode.
/// A dry year has the same interval contract and one row per physical date.
#[allow(dead_code)]
impl crate::pass_boundary::RechargeShard {
    pub fn year(&self, offset: usize) -> Result<Vec<hbp::recharge::Day>, Box<dyn Error>> {
        let range = self.index.range(offset)?;
        let bytes = read_blocks(&self.path, range)?;
        self.index.decode(offset, &bytes).map_err(|e| {
            format!(
                "{} hill {} year index {offset}: {e}",
                self.path.display(),
                self.index.hill
            )
            .into()
        })
    }
}

#[cfg(test)]
mod recharge_tests;

// Use only fully validated events. No tolerance or inference from the daily sum.
fn zero_export(e: &hbp::recharge::Event) -> bool {
    e.concentrations == [0.; 5]
        && e.sediment_kg == [0.; 24]
        && e.intervals.iter().all(|r| r[1..] == [0.; 5])
}

fn retained(rows: &[hbp::recharge::Day]) -> usize {
    // One bounded calendar year per hill. Cross-hill sums use Year::account.
    let payload = rows
        .iter()
        .filter_map(|r| r.event.as_deref())
        .map(|e| {
            size_of::<Surface>()
                + if zero_export(e) {
                    size_of::<Water>()
                } else {
                    size_of::<Arrivals>() + size_of::<[f32; 24]>()
                }
        })
        .sum::<usize>();
    rows.len() * size_of::<Day>() + payload
}

// GW3 has already checked the class, hourly and 600 s payloads.
fn convert(row: hbp::recharge::Day) -> Day {
    let mut d = Day {
        recharge: row.bottom_drainage_m3,
        lateral: row.lateral_m3 as f32 + row.tile_m3 as f32,
        ..Day::default()
    };
    d.loss.lateral = row.lateral_m3 + row.tile_m3;
    if let Some(event) = row.event {
        d.hours = event.concentration_time_h as f32;
        d.loss.runoff = event.surface_m3;
        d.loss.detached = event.detachment_kg;
        d.loss.deposited = event.deposition_kg.abs();
        if zero_export(&event) {
            d.surface = Some(Box::new(Surface::Water {
                duration: event.duration_s as f32,
                peak: event.peak_m3_s as f32,
                hourly: event.water_m3.map(|x| x as f32),
                water: Box::new(std::array::from_fn(|i| event.intervals[i][0])),
            }));
            return d;
        }
        let mass = event.sediment_kg.iter().sum::<f64>();
        d.loss.sediment = mass;
        let flow = HillDay {
            surface: event.surface_m3 as f32,
            lateral: d.lateral,
            duration: event.duration_s as f32,
            peak: event.peak_m3_s as f32,
            hourly: Some(Box::new(event.water_m3.map(|x| x as f32))),
            classes: std::array::from_fn(|i| event.intervals.iter().map(|r| r[i + 1]).sum()),
            intervals: Some(Box::new(event.intervals)),
            ..Default::default()
        };
        let weights = if mass > 0. {
            event.sediment_kg.map(|v| v / mass)
        } else {
            [0.; 24]
        };
        d.surface = Some(Box::new(Surface::Full {
            flow: flow.into(),
            weights,
        }));
    }
    d
}
impl Recharge {
    // The 3.0 layout parser guarantees contiguous annual blocks. The first
    // year is already decoded, so its bytes never occupy the read-ahead buffer.
    fn span(&self, start: usize, end: usize) -> Result<std::ops::Range<usize>, Box<dyn Error>> {
        let index = &self.shard.index;
        Ok(index.range(start)?.start..index.range(end - 1)?.end)
    }

    fn load(
        &mut self,
        batch: &std::ops::Range<usize>,
        j: usize,
        refill: bool,
    ) -> Result<(), Box<dyn Error>> {
        let span = self.span(batch.start, batch.end)?;
        if refill {
            self.stored = read_blocks(&self.shard.path, span.clone())?;
        }
        let range = self.shard.index.range(j)?;
        let bytes = &self.stored[range.start - span.start..range.end - span.start];
        let rows = self.shard.index.decode(j, bytes)?;
        // Annual mode only needs a temporary buffer per active decoder.
        if j + 1 == batch.end {
            self.stored = Vec::new();
        }
        self.days = rows.into_iter().map(convert).collect();
        Ok(())
    }
}

impl<'a> PassStore<'a> {
    /// Full precision HBP area for a zero-based recharge hill.
    pub fn recharge_area(&self, i: usize) -> f64 {
        self.recharge[i].shard.index.area_m2
    }
    pub fn catchment(&self) -> f64 {
        self.recharge.iter().map(|r| r.shard.index.area_m2).sum()
    }
    pub fn identities(&self) -> impl Iterator<Item = (u32, [u8; 32])> + '_ {
        self.recharge.iter().map(|r| (r.shard.index.hill, r.digest))
    }
    pub fn groundwater(
        network: &Network,
        calendar: &[(i32, u16)],
        pool: &'a rayon::ThreadPool,
        mib: usize,
        read_ahead: bool,
    ) -> Result<(Self, SedimentMode), Box<dyn Error>> {
        use crate::pass_boundary::RechargeShard;
        use sha2::{Digest, Sha256};
        let mut years: Vec<_> = calendar
            .chunk_by(|a, b| a.0 == b.0)
            .map(|c| Year {
                calendar: c[0].0,
                days: c.len(),
                separate: !read_ahead,
                ..Default::default()
            })
            .collect();
        let limit = mib * MIB;
        let mut cached_end = 1;
        let mut recharge: Vec<Recharge> = Vec::new();
        let mut areas = Vec::new();
        // Keep the validated first year. Later reads recheck each block digest.
        for chunk in network.passes.chunks(pool.current_num_threads()) {
            let first = recharge.len() + 1;
            let scanned = pool.install(|| {
                chunk
                    .par_iter()
                    .enumerate()
                    .map(|(i, path)| -> Result<_, String> {
                        let id = (first + i) as u32;
                        if path.file_name() != Some(format!("H{id}.hbp").as_ref()) {
                            return Err(format!("expected H{id}.hbp"));
                        }
                        let bytes = std::fs::read(path).map_err(|e| format!("H{id}: {e}"))?;
                        let mut counts = Vec::new();
                        let mut days = Vec::new();
                        let index = hbp::recharge::Index::scan(&bytes, id, |rows| {
                            counts.push((rows.len(), retained(&rows)));
                            if counts.len() == 1 {
                                days = rows.into_iter().map(convert).collect()
                            }
                        })
                        .map_err(|e| format!("H{id}: {e}"))?;
                        if index.year_count() != years.len()
                            || index.first_year != years[0].calendar
                        {
                            return Err(format!("H{id} calendar mismatch"));
                        }
                        Ok((
                            Recharge {
                                shard: RechargeShard {
                                    index,
                                    path: path.clone(),
                                },
                                stored: Vec::new(),
                                days,
                                digest: Sha256::digest(&bytes).into(),
                            },
                            counts,
                            read_ahead.then_some(bytes),
                        ))
                    })
                    .collect::<Vec<_>>()
            });
            for result in scanned {
                let (mut r, counts, bytes) = result?;
                for (j, (year, (n, rows))) in years.iter_mut().zip(counts).enumerate() {
                    if n != year.days {
                        return Err("incomplete pass calendar".into());
                    }
                    let stored = if read_ahead && j > 0 {
                        r.shard.index.range(j)?.len()
                    } else {
                        0
                    };
                    year.account(stored, rows)?;
                }
                admit(&years, mib)?;
                if let Some(bytes) = bytes {
                    // As more hills are admitted the common prefix can only
                    // shrink. Keep it from the scan instead of reopening files.
                    let end = batch_end(&years, 0, limit);
                    if end < cached_end {
                        for h in &mut recharge {
                            let len = if end == 1 { 0 } else { h.span(1, end)?.len() };
                            h.stored.truncate(len);
                            h.stored.shrink_to_fit();
                        }
                    }
                    cached_end = end;
                    if end > 1 {
                        let span = r.span(1, end)?;
                        r.stored.try_reserve_exact(span.len())?;
                        r.stored.extend_from_slice(&bytes[span]);
                    }
                }
                areas.push(r.shard.index.area_m2 as f32);
                recharge.push(r);
            }
        }
        let mode = SedimentMode::Hourly;
        Ok((
            Self {
                panels: vec![vec![]; areas.len()],
                areas,
                recharge,
                hills: vec![],
                pool,
                mode,
                years,
                limit,
                batch: 1..cached_end,
                next_year: 0,
                dates: 0..0,
            },
            mode,
        ))
    }
}

#[cfg(all(test, target_pointer_width = "64"))]
#[test]
fn historical_batch_still_fits_at_its_original_budget() {
    let mut y = Year {
        calendar: 1995,
        days: 365,
        ..Default::default()
    };
    let (n, events) = (864, 68000);
    let budget = 512 * MIB;
    let original = n * 365 * 72 + events * 7288;
    let compressed = budget - original;
    let actual = n * y.days * size_of::<Day>() + events * legacy_event_bytes(2);
    println!(
        "Day {}, Surface {}, legacy {:?}, decoded {}, compressed {}",
        size_of::<Day>(),
        size_of::<Surface>(),
        [0, 1, 2, 3].map(legacy_event_bytes),
        actual,
        compressed
    );
    assert_eq!(original, actual);
    assert_eq!(legacy_event_bytes(3), legacy_event_bytes(2));
    y.account(compressed, actual).unwrap();
    let years = std::slice::from_ref(&y);
    admit(years, 512).unwrap();
    assert_eq!(batch_end(years, 0, budget), 1);
    assert_eq!(batch_end(years, 0, budget - 1), 0);
    y.stored += 1;
    assert!(admit(&[y], 512).is_err());
}

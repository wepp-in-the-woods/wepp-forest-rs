//! Transpose validated hill histories into bounded time windows. The scratch
//! format is native to this process and disappears when the file is dropped.
use crate::channel::SedimentMode;
use crate::pass_boundary::{Network, Shard};
use openwepp_input_contract::parsers::hbp::HbpLatestEventState;
use rayon::prelude::*;
use std::{
    error::Error,
    fs::File,
    io::{self, Read, Seek, SeekFrom, Write},
    path::Path,
};
use wepp_forest_rs::{
    interchange::HillTotals,
    pass_day::{Arrivals, ForestSources, HillDay, HillView, INTERVALS},
};
use zerocopy::{FromBytes, Immutable, IntoBytes};

// Reserve most of the 12 GB budget for channel state, concurrent HBP parsers,
// and Parquet. This controls I/O granularity only, never model arithmetic.
const WINDOW_BYTES: usize = 512 * 1024 * 1024;

#[repr(C)]
#[derive(Clone, Copy, Default, FromBytes, IntoBytes, Immutable)]
pub struct Day {
    pub loss: HillTotals,
    event_index: u64,
    classes: [f64; 5],
    // Routing adds tile and lateral after separate REAL conversions. LOSS
    // needs the double precision sum, so it cannot supply this field.
    lateral: f32,
    duration: f32,
    peak: f32,
    pub hours: f32,
    timing: Components,
}

#[repr(C)]
#[derive(Clone, Copy, Default, FromBytes, IntoBytes, Immutable)]
struct Components {
    kind: u32,
    values: ForestSources,
}

const FOREST_SOURCES: u32 = 1;
const HOURLY_VOLUMES: u32 = 2;

struct Window<T> {
    data: Vec<T>,
    scratch: Option<File>,
    span: usize,
    hills: usize,
}

impl<T: Default + Copy + FromBytes + IntoBytes + Immutable> Window<T> {
    fn new(hills: usize, days: usize, span: usize, scratch: &Path) -> io::Result<Self> {
        Ok(Self {
            data: vec![T::default(); hills * span],
            scratch: (days > span)
                .then(|| tempfile::tempfile_in(scratch))
                .transpose()?,
            span,
            hills,
        })
    }

    // Hill-major inside each window. The final window can be shorter.
    fn put(&mut self, hill: usize, records: &[T]) -> io::Result<()> {
        if let Some(file) = &mut self.scratch {
            for (i, block) in records.chunks(self.span).enumerate() {
                let offset = i * self.span * self.hills + hill * block.len();
                file.seek(SeekFrom::Start((offset * size_of::<T>()) as u64))?;
                file.write_all(block.as_bytes())?;
            }
        } else {
            let start = hill * self.span;
            self.data[start..start + self.span].copy_from_slice(records);
        }
        Ok(())
    }

    fn load(&mut self, day: usize, remaining: usize) -> io::Result<()> {
        if let Some(file) = &mut self.scratch {
            if day == 0 {
                file.rewind()?;
            }
            self.data.truncate(self.hills * self.span.min(remaining));
            file.read_exact(self.data.as_mut_bytes())?;
        }
        Ok(())
    }

    fn get(&self, hill: usize, day: usize) -> &T {
        &self.data[hill * (self.data.len() / self.hills) + day % self.span]
    }
}

pub struct PassStore {
    pub panels: Vec<Vec<wepp_forest_rs::runfile::Constituent>>,
    pub areas: Vec<f32>,
    days: usize,
    records: Window<Day>,
    // Only wet dates occupy scratch space. Keep one reporting day of
    // interval arrays in memory, including when the Day window spills.
    events: Option<File>,
    arrivals: Vec<Option<Box<Arrivals>>>,
    weights: Option<Window<[f64; 24]>>,
}

fn persist(
    events: &mut Option<File>,
    count: &mut u64,
    scratch: &Path,
    data: &mut [Day],
    arrivals: Vec<(usize, Box<Arrivals>)>,
) -> io::Result<()> {
    for (i, rows) in arrivals {
        if events.is_none() {
            *events = Some(tempfile::tempfile_in(scratch)?);
        }
        events.as_mut().unwrap().write_all(rows.as_bytes())?;
        *count += 1;
        data[i].event_index = *count;
    }
    Ok(())
}

impl PassStore {
    pub fn open(
        network: &Network,
        calendar: &[(i32, u16)],
        pool: &rayon::ThreadPool,
        output: &Path,
        mode: SedimentMode,
    ) -> Result<(Self, SedimentMode), Box<dyn Error>> {
        let hills = network.topology.nhill;
        let days = calendar.len();
        if days == 0 {
            return Err("empty watershed climate".into());
        }
        // Paired hourly and SRC3 layouts carry a timing vector. Reuse the same
        // bounded window and distinguish them by the per-day tag.
        let interval = mode != SedimentMode::Daily;
        let bytes = size_of::<Day>() + if interval { size_of::<[f64; 24]>() } else { 0 };
        let span = (WINDOW_BYTES / hills / bytes).clamp(1, days);
        // Keep the scratch windows on the output volume, including for a
        // relative destination whose nearest existing ancestor is the cwd.
        let scratch = output
            .ancestors()
            .find(|p| p.is_dir())
            .unwrap_or(Path::new("."));
        let mut records = Window::new(hills, days, span, scratch)?;
        let mut weights = interval
            .then(|| Window::new(hills, days, span, scratch))
            .transpose()?;
        let mut areas = Vec::with_capacity(hills);
        let mut panels: Vec<Vec<_>> = Vec::with_capacity(hills);
        let mut profile = None;
        let mut all_paired = true;
        let mut events = None;
        let mut event_index = 0;
        // Backpressure: at most one full shard per worker, even if an early
        // hill is slow. Consume results in ID order for deterministic errors.
        let batch = pool.current_num_threads();
        for start in (0..hills).step_by(batch) {
            let shards = pool.install(|| {
                (start..hills.min(start + batch))
                    .into_par_iter()
                    .map(|i| {
                        let id = (i + 1) as i32;
                        network
                            .shard(id)
                            .and_then(|mut shard| {
                                let panel = std::mem::take(&mut shard.panel);
                                if !panel.is_empty()
                                    && !matches!(mode, SedimentMode::Auto | SedimentMode::Hourly)
                                {
                                    return Err(
                                        "pollutants require auto or hourly sediment routing".into(),
                                    );
                                }
                                let minor = shard.minor;
                                let timing = if mode == SedimentMode::Auto {
                                    event_profile(&shard.days)
                                } else {
                                    Some(mode)
                                };
                                // A dry shard has no event profile and contributes zero weights.
                                let packed =
                                    pack(shard, calendar, timing.unwrap_or(SedimentMode::Hourly))?;
                                Ok((packed, timing, minor, panel))
                            })
                            .map_err(|e| format!("HBP hill {id}: {e}"))
                    })
                    .collect::<Vec<_>>()
            });
            for shard in shards {
                let ((area, mut data, timing, arrivals), detected, minor, panel) = shard?;
                if let Some(first) = panels.first()
                    && !wepp_forest_rs::runfile::same_panel(first, &panel)
                {
                    return Err(format!(
                        "pollutant IDs or names differ between hills 1 and {}",
                        panels.len() + 1
                    )
                    .into());
                }
                panels.push(panel);
                all_paired &= minor >= 1;
                persist(&mut events, &mut event_index, scratch, &mut data, arrivals)?;
                if let Some(next) = detected
                    && profile
                        .replace(next)
                        .is_some_and(|previous| previous != next)
                {
                    return Err("mixed daily and hourly HBP events in watershed".into());
                }
                if detected == Some(SedimentMode::Daily) {
                    weights = None;
                }
                if let Some(w) = &mut weights {
                    w.put(areas.len(), &timing)?;
                }
                records.put(areas.len(), &data)?;
                areas.push(area);
            }
        }
        // A whole network without surface events can still erode under baseflow.
        let resolved = profile.unwrap_or(if all_paired {
            SedimentMode::Hourly
        } else {
            SedimentMode::Daily
        });
        if resolved == SedimentMode::Daily {
            weights = None;
        }
        Ok((
            Self {
                panels,
                areas,
                events,
                arrivals: vec![None; hills],
                days,
                records,
                weights,
            },
            resolved,
        ))
    }

    pub fn start_day(&mut self, day: usize) -> io::Result<()> {
        if day % self.records.span == 0 {
            self.records.load(day, self.days - day)?;
            if let Some(w) = &mut self.weights {
                w.load(day, self.days - day)?;
            }
        }
        if let Some(file) = &mut self.events {
            for (hill, slot) in self.arrivals.iter_mut().enumerate() {
                let id = self.records.get(hill, day).event_index;
                if id == 0 {
                    *slot = None;
                    continue;
                }
                let rows = slot.get_or_insert_with(|| Box::new([[0.; 6]; INTERVALS]));
                file.seek(SeekFrom::Start((id - 1) * size_of::<Arrivals>() as u64))?;
                file.read_exact(rows.as_mut_bytes())?;
            }
        }
        Ok(())
    }

    pub fn get(&self, hill: usize, day: usize) -> &Day {
        self.records.get(hill, day)
    }

    pub fn arrivals(&self, hill: usize) -> Option<&Arrivals> {
        self.arrivals[hill].as_deref()
    }

    pub fn weights(&self, hill: usize, day: usize) -> Option<&[f64; 24]> {
        self.weights.as_ref().map(|w| w.get(hill, day))
    }

    pub fn inflow(&self, hill: usize, day: usize) -> HillView<'_> {
        let r = self.get(hill, day);
        let sources = (r.timing.kind == FOREST_SOURCES).then_some(&r.timing.values);
        let hourly = (r.timing.kind == HOURLY_VOLUMES).then_some(&r.timing.values.weights);
        HillView {
            intervals: self.arrivals(hill),
            surface: r.loss.runoff as f32,
            base: r.loss.base as f32,
            lateral: r.lateral,
            duration: r.duration,
            peak: r.peak,
            classes: r.classes,
            sources,
            hourly,
        }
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

type Packed = (f32, Vec<Day>, Vec<[f64; 24]>, Vec<(usize, Box<Arrivals>)>);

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

fn pack(
    shard: Shard,
    calendar: &[(i32, u16)],
    mode: SedimentMode,
) -> Result<Packed, Box<dyn Error>> {
    if shard.days.len() < calendar.len() {
        return Err("HBP ended before climate".into());
    }
    if shard.days.len() != calendar.len() {
        return Err("incomplete pass history".into());
    }
    let mut arrivals = Vec::new();
    let mut data = Vec::with_capacity(calendar.len());
    let mut weights = Vec::new();
    for (record, &date) in shard.days.iter().zip(calendar) {
        let (key, hill) = HillDay::decode(record)?;
        if key != date {
            return Err(format!("HBP calendar differs from climate: {key:?} vs {date:?}").into());
        }
        if let Some(mut rows) = hill.intervals {
            // The explicit runoff trial deliberately uses common water
            // shares. Auto/hourly transport preserves the measured classes.
            if mode == SedimentMode::Runoff {
                let volume = rows.iter().map(|r| r[0]).sum::<f64>();
                for r in rows.iter_mut() {
                    let share = r[0] / volume;
                    r[1..].copy_from_slice(&hill.classes.map(|m| m * share));
                }
            }
            arrivals.push((data.len(), rows));
        }
        if mode != SedimentMode::Daily {
            weights.push(source_weights(record, mode)?);
        }
        data.push(Day {
            loss: HillTotals::from(record),
            event_index: 0,
            classes: hill.classes,
            lateral: hill.lateral,
            duration: hill.duration,
            peak: hill.peak,
            hours: match record {
                HbpLatestEventState::EventPayload(e) => e.time_of_concentration_hours as f32,
                HbpLatestEventState::NoEvent(_) => 0.,
            },
            timing: if let Some(hourly) = hill.hourly {
                Components {
                    kind: HOURLY_VOLUMES,
                    values: ForestSources {
                        weights: *hourly,
                        ..Default::default()
                    },
                }
            } else if let Some(values) = hill.sources {
                Components {
                    kind: FOREST_SOURCES,
                    values: *values,
                }
            } else {
                // Keep interval semantics for slow flow and the transition
                // from the last wet hour, even on a NO_EVENT date.
                Components {
                    kind: if shard.hourly_surfaces {
                        HOURLY_VOLUMES
                    } else {
                        0
                    },
                    ..Components::default()
                }
            },
        });
    }
    Ok((shard.area_m2, data, weights, arrivals))
}

#[cfg(test)]
mod tests {
    use super::*;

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
        let text = read("p1.run.toml").replace("../delicate-game/", "");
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
                PassStore::open(&network, &calendar, &pool, dir, SedimentMode::Auto).unwrap();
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
    fn spilled_event_preserves_source_weights_timing_and_routing_precision() {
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
        let shard = || Shard {
            panel: vec![],
            hourly_surfaces: false,
            minor: 0,
            area_m2: 500.,
            days: vec![event.clone()],
        };
        assert!(pack(shard(), &[(2000, 2)], SedimentMode::Daily).is_err());
        let (area, data, _, _) = pack(shard(), &[(2000, 1)], SedimentMode::Daily).unwrap();
        let dir = std::env::temp_dir();
        let mut records = Window::new(1, 2, 1, &dir).unwrap();
        records.put(0, &[Day::default(), data[0]]).unwrap();
        let mut store = PassStore {
            panels: vec![vec![]],
            events: None,
            arrivals: vec![None],
            areas: vec![area],
            days: 2,
            weights: None,
            records,
        };
        store.start_day(0).unwrap();
        assert!(store.inflow(0, 0).sources.is_none());
        store.start_day(1).unwrap();
        let hill = store.inflow(0, 1);
        assert_eq!(store.get(0, 1).hours, 1.25);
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
        let mut shard = Shard {
            panel: vec![],
            hourly_surfaces: true,
            minor: 1,
            area_m2: 1000.,
            days: Vec::new(),
        };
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
            shard.days.push(HbpLatestEventState::EventPayload(e));
        }
        let (area, data, timing, _) = pack(shard, &calendar, SedimentMode::Hourly).unwrap();
        let dir = tempfile::tempdir().unwrap();
        let mut records = Window::new(1, 3, 1, dir.path()).unwrap();
        records.put(0, &data).unwrap();
        let mut weights = Window::new(1, 3, 1, dir.path()).unwrap();
        weights.put(0, &timing).unwrap();
        let mut store = PassStore {
            panels: vec![vec![]],
            events: None,
            arrivals: vec![None],
            areas: vec![area],
            days: 3,
            records,
            weights: Some(weights),
        };
        for (i, (start, count)) in pulses.into_iter().enumerate() {
            store.start_day(i).unwrap();
            let hill = store.inflow(0, i);
            assert_eq!(hill.surface, 0.75 * count as f32);
            assert_eq!(hill.slow(), 0.006 * count as f32);
            let water = hill.hourly.unwrap();
            for h in 0..24 {
                let wet = (start..start + count).contains(&h);
                assert_eq!(water[h], if wet { 0.75 } else { 0. });
                for mass in hill.classes {
                    let arrival = mass * store.weights(0, i).unwrap()[h];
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
    fn windows_preserve_hill_and_day_order_through_short_tail() {
        for span in [1, 3, 7] {
            let mut window = Window::new(4, 7, span, &std::env::temp_dir()).unwrap();
            for hill in 0..4 {
                window
                    .put(hill, &std::array::from_fn::<_, 7, _>(|day| hill * 7 + day))
                    .unwrap();
            }
            for day in 0..7 {
                if day % span == 0 {
                    window.load(day, 7 - day).unwrap();
                }
                for hill in 0..4 {
                    assert_eq!(*window.get(hill, day), hill * 7 + day);
                }
            }
        }
    }
    #[test]
    fn interval_events_survive_single_day_spill_windows() {
        let mut shard = Shard {
            panel: vec![],
            hourly_surfaces: true,
            minor: 2,
            area_m2: 1000.,
            days: Vec::new(),
        };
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
            e.intervals = Some(rows);
            shard.days.push(HbpLatestEventState::EventPayload(e));
        }
        let (area, mut data, _, arrivals) =
            pack(shard, &[(2000, 1), (2000, 2)], SedimentMode::Hourly).unwrap();
        let dir = tempfile::tempdir().unwrap();
        let mut events = None;
        persist(&mut events, &mut 0, dir.path(), &mut data, arrivals).unwrap();
        data.push(Day::default());
        let mut records = Window::new(1, 3, 1, dir.path()).unwrap();
        records.put(0, &data).unwrap();
        let mut store = PassStore {
            panels: vec![vec![]],
            events,
            arrivals: vec![None],
            areas: vec![area],
            days: 3,
            weights: None,
            records,
        };
        for (d, k, i, kg) in [(0, 0, 143, 1.), (1, 4, 1, 3.)] {
            store.start_day(d).unwrap();
            let h = store.inflow(0, d);
            assert_eq!(h.classes[k], kg);
            let r = h.intervals.unwrap();
            assert!(std::ptr::eq(r, store.arrivals(0).unwrap()));
            assert_eq!((r[i][0], r[i][k + 1]), (4., kg));
            assert_eq!(r.iter().flatten().sum::<f64>(), 4. + kg);
        }
        store.start_day(2).unwrap();
        assert!(store.inflow(0, 2).intervals.is_none());
    }
}

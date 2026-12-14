//! Transpose validated hill histories into bounded time windows. The scratch
//! format is native to this process and disappears when the file is dropped.
use crate::pass_boundary::{Network, Shard};
use openwepp_input_contract::parsers::hbp::{EventLayout, HbpLatestEventState};
use rayon::prelude::*;
use std::{
    error::Error,
    fs::File,
    io::{self, Read, Seek, SeekFrom, Write},
    path::Path,
};
use wepp_forest_rs::{
    interchange::HillTotals,
    pass_day::{ForestSources, HillDay},
};
use zerocopy::{FromBytes, Immutable, IntoBytes};

// Reserve most of the 12 GB budget for channel state, concurrent HBP parsers,
// and Parquet. This controls I/O granularity only, never model arithmetic.
const WINDOW_BYTES: usize = 512 * 1024 * 1024;

#[repr(C)]
#[derive(Clone, Copy, Default, FromBytes, IntoBytes, Immutable)]
pub struct Day {
    pub loss: HillTotals,
    classes: [f64; 5],
    // Routing adds tile and lateral after separate REAL conversions. LOSS
    // needs the double precision sum, so it cannot supply this field.
    lateral: f32,
    duration: f32,
    peak: f32,
    pub hours: f32,
}

#[repr(C)]
#[derive(Clone, Copy, Default, FromBytes, IntoBytes, Immutable)]
struct Components {
    present: u32,
    values: ForestSources,
}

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
    pub areas: Vec<f32>,
    days: usize,
    records: Window<Day>,
    sources: Option<Window<Components>>,
}

impl PassStore {
    pub fn open(
        network: &Network,
        calendar: &[(i32, u16)],
        layout: EventLayout,
        pool: &rayon::ThreadPool,
        output: &Path,
    ) -> Result<Self, Box<dyn Error>> {
        let hills = network.topology.nhill;
        let days = calendar.len();
        if days == 0 {
            return Err("empty watershed climate".into());
        }
        let components = layout == EventLayout::ForestSources;
        let bytes = size_of::<Day>() + usize::from(components) * size_of::<Components>();
        let span = (WINDOW_BYTES / hills / bytes).clamp(1, days);
        // Prefer an explicitly selected scratch volume. Otherwise use the
        // output filesystem, since a system temp directory may be RAM-backed.
        let scratch = std::env::var_os("TMPDIR")
            .map(std::path::PathBuf::from)
            .unwrap_or_else(|| {
                output
                    .ancestors()
                    .find(|p| p.is_dir())
                    .unwrap_or(Path::new("."))
                    .to_owned()
            });
        let mut records = Window::new(hills, days, span, &scratch)?;
        let mut sources = components
            .then(|| Window::new(hills, days, span, &scratch))
            .transpose()?;
        let mut areas = Vec::with_capacity(hills);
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
                            .and_then(|shard| pack(shard, calendar, components))
                            .map_err(|e| format!("HBP hill {id}: {e}"))
                    })
                    .collect::<Vec<_>>()
            });
            for shard in shards {
                let (area, data, extra) = shard?;
                records.put(areas.len(), &data)?;
                if let Some(window) = &mut sources {
                    window.put(areas.len(), &extra)?;
                }
                areas.push(area);
            }
        }
        Ok(Self {
            areas,
            days,
            records,
            sources,
        })
    }

    pub fn start_day(&mut self, day: usize) -> io::Result<()> {
        if day % self.records.span == 0 {
            self.records.load(day, self.days - day)?;
            if let Some(window) = &mut self.sources {
                window.load(day, self.days - day)?;
            }
        }
        Ok(())
    }

    pub fn get(&self, hill: usize, day: usize) -> &Day {
        self.records.get(hill, day)
    }

    pub fn inflow(&self, hill: usize, day: usize) -> HillDay {
        let r = self.get(hill, day);
        let sources = self.sources.as_ref().and_then(|window| {
            let c = window.get(hill, day);
            (c.present != 0).then(|| Box::new(c.values))
        });
        HillDay {
            surface: r.loss.runoff as f32,
            base: r.loss.base as f32,
            lateral: r.lateral,
            duration: r.duration,
            peak: r.peak,
            classes: r.classes,
            sources,
        }
    }
}

type Packed = (f32, Vec<Day>, Vec<Components>);

fn pack(shard: Shard, calendar: &[(i32, u16)], components: bool) -> Result<Packed, Box<dyn Error>> {
    if shard.days.len() < calendar.len() {
        return Err("HBP ended before climate".into());
    }
    if shard.days.len() != calendar.len() {
        return Err("incomplete pass history".into());
    }
    let mut data = Vec::with_capacity(calendar.len());
    let mut extra = Vec::new();
    for (record, &date) in shard.days.iter().zip(calendar) {
        let (key, hill) = HillDay::decode(record)?;
        if key != date {
            return Err(format!("HBP calendar differs from climate: {key:?} vs {date:?}").into());
        }
        data.push(Day {
            loss: HillTotals::from(record),
            classes: hill.classes,
            lateral: hill.lateral,
            duration: hill.duration,
            peak: hill.peak,
            hours: match record {
                HbpLatestEventState::EventPayload(e) => e.time_of_concentration_hours as f32,
                HbpLatestEventState::NoEvent(_) => 0.,
            },
        });
        if components {
            extra.push(Components {
                present: u32::from(hill.sources.is_some()),
                values: *hill.sources.unwrap_or_default(),
            });
        }
    }
    Ok((shard.area_m2, data, extra))
}

#[cfg(test)]
mod tests {
    use super::*;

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
            hourly_sediment_mass_kg: vec![],
        });
        let shard = || Shard {
            area_m2: 500.,
            days: vec![event.clone()],
        };
        assert!(pack(shard(), &[(2000, 2)], true).is_err());
        let (area, data, extra) = pack(shard(), &[(2000, 1)], true).unwrap();
        let dir = std::env::temp_dir();
        let mut records = Window::new(1, 2, 1, &dir).unwrap();
        let mut components = Window::new(1, 2, 1, &dir).unwrap();
        records.put(0, &[Day::default(), data[0]]).unwrap();
        components
            .put(0, &[Components::default(), extra[0]])
            .unwrap();
        let mut store = PassStore {
            areas: vec![area],
            days: 2,
            records,
            sources: Some(components),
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
}

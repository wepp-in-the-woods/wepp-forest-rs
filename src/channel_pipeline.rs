//! Route a completed water day through the sediment network a block at a time.
//! Blocks from the same reach advance in clock order. A downstream reach
//! needs only its tributaries' exports through the end of its current block.
use super::*;

const BLOCKS: usize = 4;
const WIDTH: usize = N / BLOCKS;
const _: () = assert!(N.is_multiple_of(BLOCKS));

pub(in crate::channel) struct Plan {
    waves: Vec<Vec<(usize, usize)>>,
}

struct Block {
    start: usize,
    rows: Vec<(Mass, [storage::Load; 5])>,
}

impl Tributary for Block {
    fn mass(&self, interval: usize) -> &Mass {
        &self.rows[interval - self.start].0
    }
    fn origins(&self, interval: usize) -> &[storage::Load; 5] {
        &self.rows[interval - self.start].1
    }
}

struct ReachDay<'a> {
    inputs: IntervalInputs<'a>,
    parents: &'a [usize],
    bed: &'a mut Bed,
    stock: &'a mut Inventory,
    state: SedimentDay,
}

impl Plan {
    pub(in crate::channel) fn new(channels: &[ChannelState]) -> Self {
        let mut levels = Vec::with_capacity(channels.len());
        let mut waves: Vec<Vec<_>> = vec![Vec::new(); BLOCKS];
        for (index, channel) in channels.iter().enumerate() {
            let level = channel
                .parents
                .iter()
                .map(|&p| levels[p] + 1)
                .max()
                .unwrap_or(0);
            levels.push(level);
            while waves.len() < level + BLOCKS {
                waves.push(Vec::new());
            }
            for b in 0..BLOCKS {
                waves[level + b].push((index, b));
            }
        }
        Self { waves }
    }

    pub(in crate::channel) fn route(
        &self,
        channels: &mut [ChannelState],
        sections: &[channel::ChannelDefinition],
        passes: &crate::pass_store::PassStore,
        day_index: usize,
        results: &mut [OnceLock<RoutedDay>],
        year: i32,
        julian: u16,
    ) -> Result<(), String> {
        // Each reach has its own mutable stocks. Compute hydraulic coefficients
        // across reaches before launching dependent sediment exchanges.
        let reaches: Vec<_> = channels
            .par_iter_mut()
            .enumerate()
            .map(|(i, ch)| {
                let stock = ch.loose.as_mut().expect("R3 inventory");
                let inputs = IntervalInputs {
                    grid: ch.reach.interval.as_ref().expect("interval water grid"),
                    out: &results[i].get().expect("water day").out,
                    hills: ch.hills.map(|id| {
                        if id > 0 {
                            passes.inflow(id as usize - 1, day_index)
                        } else {
                            Hill::default()
                        }
                    }),
                    weights: ch.hills.map(|id| {
                        if id > 0 {
                            passes.weights(id as usize - 1, day_index)
                        } else {
                            None
                        }
                    }),
                    geometry: &ch.geometry,
                    critical: sections[i].chntcr * CHANNEL_PSF_PER_PA,
                    bare: sections[i].chnnbr,
                    particles: &ch.particles,
                };
                let state = SedimentDay::new(&inputs, &ch.bed, Some(stock), false);
                Mutex::new(ReachDay {
                    inputs,
                    parents: &ch.parents,
                    bed: &mut ch.bed,
                    stock,
                    state,
                })
            })
            .collect();

        let published: Vec<OnceLock<Block>> = (0..reaches.len() * BLOCKS)
            .map(|_| OnceLock::new())
            .collect();
        let failure = |index: usize, err: Box<dyn Error>| {
            let element = passes.areas.len() + index + 1;
            format!("sediment {year}/{julian} element {element}: {err}")
        };
        for wave in &self.waves {
            wave.par_iter().try_for_each(|&(i, block)| {
                let mut reach = reaches[i].lock().unwrap();
                let ReachDay {
                    inputs,
                    parents,
                    bed,
                    stock,
                    state,
                } = &mut *reach;
                let upstream: Vec<_> = parents
                    .iter()
                    .map(|&p| published[p * BLOCKS + block].get().expect("earlier wave"))
                    .collect();
                let start = block * WIDTH;
                let mut rows = Vec::with_capacity(WIDTH);
                state
                    .advance(
                        start..start + WIDTH,
                        inputs,
                        &upstream,
                        bed,
                        Some(stock),
                        |mass, origins| rows.push((mass, origins)),
                    )
                    .map_err(|e| failure(i, e))?;
                assert!(
                    published[i * BLOCKS + block]
                        .set(Block { start, rows })
                        .is_ok()
                );
                Ok::<(), String>(())
            })?;
        }
        drop(published);
        // Day totals use the original parent and interval order. Reports and
        // pollutant routing consume only complete days in deck order.
        let mut finished: Vec<(ReachSediment, Box<Transport>, f64)> =
            Vec::with_capacity(reaches.len());
        for (i, reach) in reaches.into_iter().enumerate() {
            let ReachDay {
                inputs,
                parents,
                state,
                ..
            } = reach.into_inner().unwrap();
            let upstream: Vec<_> = parents.iter().map(|&p| finished[p].1.as_ref()).collect();
            let incoming: Mass = std::array::from_fn(|k| {
                parents
                    .iter()
                    .map(|&p| finished[p].0.downstream_mass_kg[k])
                    .sum()
            });
            let inlet = incoming.iter().sum::<f64>()
                + inputs.hills.iter().flat_map(|h| h.classes).sum::<f64>();
            let (day, steps) = state
                .finish(&inputs.hills, &upstream)
                .map_err(|e| failure(i, e))?;
            finished.push((day, steps, inlet));
        }
        for (slot, (day, steps, inlet)) in results.iter_mut().zip(finished) {
            let result = slot.get_mut().expect("water day");
            result.sediment = day;
            result.intervals = Some(steps);
            result.inlet_sediment = inlet;
        }
        Ok(())
    }
}

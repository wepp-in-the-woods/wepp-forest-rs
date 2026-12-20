//! Route water, prepare hydraulic coefficients and exchange sediment as soon
//! as each reach has the required upstream results. All tasks join daily.
use super::*;

const BLOCKS: usize = 8;
const WIDTH: usize = N / BLOCKS;
const _: () = assert!(N.is_multiple_of(BLOCKS));

#[derive(Clone, Copy)]
enum Stage {
    Water,
    Hydraulics,
    Sediment(usize),
}

struct Task {
    reach: usize,
    stage: Stage,
    prerequisites: usize,
    successors: Vec<usize>,
}

pub(in crate::channel) struct Plan {
    children: Vec<usize>,
    starts: Vec<usize>,
    tasks: Vec<Task>,
}

impl Plan {
    pub(in crate::channel) fn new(
        channels: &[ChannelState],
        downstream: &[Vec<usize>],
        headwaters: &[usize],
    ) -> Self {
        // Channel deck order is topological. Give the longest chains an
        // early start so their downstream work overlaps shorter branches.
        let mut distance = vec![0; channels.len()];
        for (i, children) in downstream.iter().enumerate().rev() {
            distance[i] = children
                .iter()
                .map(|&child| distance[child] + 1)
                .max()
                .unwrap_or(0);
        }
        const STAGES: usize = 2 + BLOCKS;
        let mut starts = headwaters.to_vec();
        starts.sort_by_key(|&i| std::cmp::Reverse(distance[i]));
        let starts = starts.into_iter().map(|i| i * STAGES).collect();
        let mut tasks = Vec::with_capacity(channels.len() * STAGES);
        for (reach, channel) in channels.iter().enumerate() {
            let stages = [Stage::Water, Stage::Hydraulics]
                .into_iter()
                .chain((0..BLOCKS).map(Stage::Sediment));
            for (offset, stage) in stages.enumerate() {
                // Water and each sediment block consume matching upstream
                // exports. Hydraulic preparation needs only local water.
                let mut successors = Vec::new();
                let mut prerequisites = usize::from(offset > 0);
                if !matches!(stage, Stage::Hydraulics) {
                    prerequisites += channel.parents.len();
                    successors.extend(downstream[reach].iter().map(|&i| i * STAGES + offset));
                }
                if offset + 1 < STAGES {
                    successors.push(tasks.len() + 1);
                }
                tasks.push(Task {
                    reach,
                    stage,
                    prerequisites,
                    successors,
                });
            }
        }
        Self {
            children: downstream.iter().map(Vec::len).collect(),
            starts,
            tasks,
        }
    }

    fn execute(&self, run: impl Fn(&Task) -> Result<(), String> + Sync) -> Result<(), String> {
        let pending: Vec<_> = self
            .tasks
            .iter()
            .map(|t| AtomicUsize::new(t.prerequisites))
            .collect();
        let cursor = AtomicUsize::new(0);
        let failure = OnceLock::new();
        let dispatch = Dispatch {
            plan: self,
            pending: &pending,
            run,
            failure: &failure,
        };
        rayon::scope(|scope| {
            for _ in 0..rayon::current_num_threads().min(self.starts.len()) {
                scope.spawn(|scope| {
                    while let Some(&first) = self.starts.get(cursor.fetch_add(1, Ordering::Relaxed))
                    {
                        dispatch.drive(first, scope);
                    }
                });
            }
        });
        failure.into_inner().map_or(Ok(()), Err)
    }
}

struct Dispatch<'a, F> {
    plan: &'a Plan,
    pending: &'a [AtomicUsize],
    run: F,
    failure: &'a OnceLock<String>,
}

impl<F: Fn(&Task) -> Result<(), String> + Sync> Dispatch<'_, F> {
    fn drive<'s>(&'s self, mut index: usize, scope: &rayon::Scope<'s>) {
        loop {
            let task = &self.plan.tasks[index];
            if let Err(error) = (self.run)(task) {
                let _ = self.failure.set(error);
                return;
            }
            // Only the last prerequisite claims a task. Results themselves
            // are published by OnceLock or mutex, independently of the count.
            let mut ready = task
                .successors
                .iter()
                .copied()
                .filter(|&i| self.pending[i].fetch_sub(1, Ordering::Relaxed) == 1);
            let Some(first) = ready.next() else { return };
            // Continue the downstream path inline. Other ready work can be
            // stolen by idle workers without a recursive call on this stack.
            for other in ready {
                scope.spawn(move |scope| self.drive(other, scope));
            }
            index = first;
        }
    }
}

struct Block {
    sources: Option<Mutex<(usize, Option<std::sync::Arc<attribution::Series>>)>>,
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

impl<'a> ReachDay<'a> {
    fn prepare(
        ch: &'a mut ChannelState,
        section: &channel::ChannelDefinition,
        out: &'a Rates,
        passes: &'a crate::pass_store::PassStore,
        day_index: usize,
    ) -> Self {
        let stock = ch.loose.as_mut().expect("R3 inventory");
        let inputs = IntervalInputs {
            grid: ch.reach.interval.as_ref().expect("interval water grid"),
            out,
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
            critical: section.chntcr * CHANNEL_PSF_PER_PA,
            bare: section.chnnbr,
            particles: &ch.particles,
        };
        let state = SedimentDay::new(&inputs, &ch.bed, Some(stock), false);
        Self {
            inputs,
            parents: &ch.parents,
            bed: &mut ch.bed,
            stock,
            state,
        }
    }

    fn advance(
        &mut self,
        block: usize,
        published: &[OnceLock<Block>],
        children: usize,
    ) -> Result<Block, Box<dyn Error>> {
        let upstream: Vec<_> = self
            .parents
            .iter()
            .map(|&p| {
                published[p * BLOCKS + block]
                    .get()
                    .expect("upstream sediment")
            })
            .collect();
        let start = block * WIDTH;
        let mut rows = Vec::with_capacity(WIDTH);
        let sources = upstream
            .iter()
            .filter_map(|p| {
                let mut held = p.sources.as_ref()?.lock().unwrap();
                held.0 -= 1;
                if held.0 == 0 {
                    held.1.take()
                } else {
                    held.1.clone()
                }
            })
            .collect::<Vec<_>>();
        let mut source_out = attribution::Series::default();
        self.state.advance(
            start..start + WIDTH,
            &self.inputs,
            &upstream,
            self.bed,
            Some(self.stock),
            &sources,
            &mut source_out,
            |mass, origins| rows.push((mass, origins)),
        )?;
        Ok(Block {
            start,
            rows,
            sources: source_out.share().map(|s| Mutex::new((children, Some(s)))),
        })
    }
}

struct Finished {
    day: ReachSediment,
    steps: Box<Transport>,
    inlet: f64,
}

impl ReachDay<'_> {
    fn finish(self, finished: &[OnceLock<Finished>]) -> Result<Finished, Box<dyn Error>> {
        // The last block of every parent has completed. Keep parent and
        // interval summations in their original order for bitwise parity.
        let parents = self
            .parents
            .iter()
            .map(|&p| finished[p].get().expect("upstream day"));
        let upstream: Vec<_> = parents.clone().map(|p| p.steps.as_ref()).collect();
        let incoming: Mass =
            std::array::from_fn(|k| parents.clone().map(|p| p.day.downstream_mass_kg[k]).sum());
        let inlet = incoming.iter().sum::<f64>()
            + self
                .inputs
                .hills
                .iter()
                .flat_map(|h| h.classes)
                .sum::<f64>();
        let (day, steps) = self.state.finish(&self.inputs.hills, &upstream)?;
        Ok(Finished { day, steps, inlet })
    }
}

impl Plan {
    pub(in crate::channel) fn route(
        &self,
        jobs: Vec<Job>,
        sections: &[channel::ChannelDefinition],
        passes: &crate::pass_store::PassStore,
        day_index: usize,
        results: &mut [OnceLock<RoutedDay>],
        d: &Day,
        julian: u16,
    ) -> Result<(), String> {
        let count = jobs.len();
        let jobs: Vec<_> = jobs.into_iter().map(|job| Mutex::new(Some(job))).collect();
        let routed: Vec<_> = (0..count).map(|_| Mutex::new(None)).collect();
        let reaches: Vec<Mutex<Option<ReachDay>>> = (0..count).map(|_| Mutex::new(None)).collect();
        let published: Vec<_> = (0..count * BLOCKS).map(|_| OnceLock::new()).collect();
        let finished: Vec<_> = (0..count).map(|_| OnceLock::new()).collect();
        self.execute(|task| {
            let i = task.reach;
            let element = passes.areas.len() + i + 1;
            let failure = |err: Box<dyn Error>| {
                format!("sediment {}/{julian} element {element}: {err}", d.year)
            };
            match task.stage {
                Stage::Water => {
                    let job = jobs[i].lock().unwrap().take().expect("water job");
                    let (water, state) = job
                        .route(d, julian, element as i32, &sections[i], results, None)
                        .map_err(|e| e.to_string())?;
                    assert!(results[i].set(water).is_ok());
                    *routed[i].lock().unwrap() = Some(state);
                }
                Stage::Hydraulics => {
                    let ch = routed[i].lock().unwrap().take().expect("routed channel");
                    let out = &results[i].get().expect("water day").out;
                    *reaches[i].lock().unwrap() =
                        Some(ReachDay::prepare(ch, &sections[i], out, passes, day_index));
                }
                Stage::Sediment(block) => {
                    let mut reach = reaches[i].lock().unwrap();
                    let exports = reach
                        .as_mut()
                        .expect("prepared reach")
                        .advance(block, &published, self.children[i])
                        .map_err(failure)?;
                    assert!(published[i * BLOCKS + block].set(exports).is_ok());
                    if block + 1 == BLOCKS {
                        let totals = reach.take().unwrap().finish(&finished).map_err(failure)?;
                        assert!(finished[i].set(totals).is_ok());
                    }
                }
            }
            Ok(())
        })?;
        drop(reaches);
        for (slot, totals) in results.iter_mut().zip(finished) {
            let Finished { day, steps, inlet } =
                totals.into_inner().expect("completed sediment day");
            let result = slot.get_mut().expect("water day");
            result.sediment = day;
            result.intervals = Some(steps);
            result.inlet_sediment = inlet;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn failed_parent_blocks_confluence_and_next_day_uses_fresh_counters() {
        // Both parent blocks are ready. The confluence requires both, even
        // if the successful parent finishes after its sibling fails.
        let plan = Plan {
            children: vec![1, 1, 0],
            starts: vec![0, 1],
            tasks: (0..3)
                .map(|reach| Task {
                    reach,
                    stage: Stage::Sediment(0),
                    prerequisites: if reach == 2 { 2 } else { 0 },
                    successors: if reach == 2 { vec![] } else { vec![2] },
                })
                .collect(),
        };
        let error = plan.execute(|task| match task.reach {
            0 => Err("upstream exchange failed".to_owned()),
            1 => Ok(()),
            _ => panic!("downstream read after failed exchange"),
        });
        assert_eq!(error.unwrap_err(), "upstream exchange failed");

        let calls = [const { AtomicUsize::new(0) }; 3];
        plan.execute(|task| {
            calls[task.reach].fetch_add(1, Ordering::Relaxed);
            Ok(())
        })
        .unwrap();
        assert_eq!(calls.map(AtomicUsize::into_inner), [1, 1, 1]);
    }
}

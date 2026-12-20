//! Dry sediment from individual hills. A source follows the carrier's accepted
//! transfers. Fresh channel erosion can affect those transfers but has no hill ID.
use super::interval::storage::{Split, Transfer};
use std::collections::BTreeMap;
use std::sync::{Arc, Mutex};

type Mass = [f64; 5];

/// Compare the whole five-class hillslope-day before interval routing.
pub(super) fn track_event(classes: &Mass, threshold_kg: f64) -> bool {
    classes.iter().sum::<f64>() >= threshold_kg
}
pub(super) const BLOCKS: usize = 8;
pub(super) const WIDTH: usize = super::N / BLOCKS;
const _: () = assert!(super::N.is_multiple_of(BLOCKS));
type Pulse = [Mass; WIDTH];

/// One hydrograph per contributing source, sorted by hill ID. A downstream
/// reach looks up each source just once per scheduler block.
#[derive(Default)]
pub(super) struct Series {
    ids: Vec<i32>,
    loads: Vec<Pulse>,
}

impl Series {
    pub(super) fn publish(self, consumers: usize) -> Option<Published> {
        (!self.loads.is_empty() && consumers > 0).then(|| Published {
            waiting: Mutex::new((consumers, Some(Arc::new(self)))),
        })
    }
}

/// Only active downstream readers retain a published source block after the
/// last consumer starts. The same lifetime applies to full-day serial blocks.
pub(super) struct Published {
    waiting: Mutex<(usize, Option<Arc<Series>>)>,
}

impl Published {
    pub(super) fn consume(&self) -> Arc<Series> {
        let mut waiting = self.waiting.lock().unwrap();
        waiting.0 -= 1;
        if waiting.0 == 0 {
            waiting.1.take().expect("last source reader")
        } else {
            waiting.1.as_ref().expect("source block").clone()
        }
    }
}

#[derive(Default, Clone)]
struct Stock {
    head: Mass,
    side: Mass,
    bed: Mass,
}

// For each class the accepted splits are linear in the entering tracer.
// Calculate the response to a unit mass once for every origin in the reach.
// Track retained and exported terms separately even near complete passage.
fn response(pass: Transfer, direct: f64, opening: f64) -> (f64, f64) {
    let mut bed = opening;
    let mut sent = 0.;
    for (pickup, capacity) in pass.updates {
        let entering = (1. - opening) * 0.5;
        let bypass = entering * direct;
        bed += entering - bypass;
        let carried = bed * pickup;
        let mobile = bypass + carried;
        let accepted = mobile * capacity;
        bed = (bed - carried) + (mobile - accepted);
        sent += accepted;
    }
    (sent, bed)
}

#[derive(Clone, Default)]
pub(super) struct Sources {
    pub(super) hills: [i32; 3],
    pub(super) threshold_kg: f64,
    stocks: BTreeMap<i32, Stock>,
    // Only the terminal reach owns annual totals. The sparse map also
    // preserves a year's total when a source's physical stocks drain.
    pub(super) outlet: bool,
    pub(super) consumers: usize,
    annual: BTreeMap<i32, f64>,
}

pub(super) struct Step {
    offset: usize,
    through: f64,
    head: [(f64, f64); 5],
    side: [(f64, f64); 5],
    bed: [(f64, f64); 5],
    local: [Mass; 3],
}

impl Step {
    pub(super) fn new(split: &Split, local: [Mass; 3]) -> Self {
        Self {
            offset: split.step % WIDTH,
            through: split.through,
            head: split.classes.map(|p| response(p, p.head, 0.)),
            side: split.classes.map(|p| response(p, p.side, 0.)),
            bed: split.classes.map(|p| response(p, 0., 1.)),
            local,
        }
    }
}

impl Stock {
    // Only the two local side sources need the separate lateral suspension.
    // Specialize once per source to keep that path out of the upstream loop.
    fn route<const SIDE: bool>(
        &mut self,
        steps: &[Step],
        local: [bool; 3],
        parents: &[&Pulse],
        pulse: &mut Pulse,
    ) -> bool {
        let mut exported = false;
        for step in steps {
            let t = step.offset;
            if local[2] {
                for (h, kg) in self.head.iter_mut().zip(step.local[2]) {
                    *h += kg;
                }
            }
            for parent in parents {
                for (h, kg) in self.head.iter_mut().zip(parent[t]) {
                    *h += kg;
                }
            }
            let mut moving_side = [0.; 5];
            if SIDE {
                for (slot, present) in local[..2].iter().enumerate() {
                    if *present {
                        for (s, kg) in self.side.iter_mut().zip(step.local[slot]) {
                            *s += kg;
                        }
                    }
                }
                for k in 0..5 {
                    moving_side[k] = self.side[k] * step.through;
                    self.side[k] -= moving_side[k];
                }
            }
            let row: Mass = std::array::from_fn(|k| {
                let h = self.head[k] * step.through;
                self.head[k] -= h;
                let opening = self.bed[k];
                let retained = h * step.head[k].1;
                let sent = h * step.head[k].0;
                let (retained, sent) = if SIDE {
                    (
                        retained + moving_side[k] * step.side[k].1,
                        sent + moving_side[k] * step.side[k].0,
                    )
                } else {
                    (retained, sent)
                };
                self.bed[k] = retained + opening * step.bed[k].1;
                sent + opening * step.bed[k].0
            });
            exported |= row != [0.; 5];
            pulse[t] = row;
        }
        exported
    }
}

impl Sources {
    pub(super) fn block(&mut self, steps: &[Step], parents: &[Arc<Series>]) -> Series {
        let mut out = Series::default();
        if steps.is_empty() {
            return out;
        }
        let active = self.hills.map(|id| id > 0);
        for (slot, &id) in self.hills.iter().enumerate() {
            if active[slot] && steps.iter().any(|s| s.local[slot] != [0.; 5]) {
                self.stocks.entry(id).or_default();
            }
        }
        for p in parents {
            for &id in &p.ids {
                self.stocks.entry(id).or_default();
            }
        }
        let mobile: [bool; 5] = std::array::from_fn(|k| steps.iter().any(|s| s.bed[k].0 > 0.));
        let mut cursors = [0usize; 3]; // top, left and right parents
        let mut inputs = Vec::with_capacity(parents.len());
        self.stocks.retain(|&id, stock| {
            inputs.clear();
            for (cursor, p) in cursors.iter_mut().zip(parents) {
                if p.ids.get(*cursor) == Some(&id) {
                    inputs.push(&p.loads[*cursor]);
                    *cursor += 1;
                }
            }
            let local = self.hills.map(|hill| hill == id);
            if !local.contains(&true)
                && inputs.is_empty()
                && stock.head == [0.; 5]
                && stock.side == [0.; 5]
                && !(0..5).any(|k| mobile[k] && stock.bed[k] != 0.)
            {
                // Immobile opening bed survives the entire block unchanged.
                return true;
            }
            let mut pulse = [[0.; 5]; WIDTH];
            let sent = if local[0] || local[1] {
                stock.route::<true>(steps, local, &inputs, &mut pulse)
            } else {
                stock.route::<false>(steps, local, &inputs, &mut pulse)
            };
            if sent {
                if self.outlet {
                    let total = self.annual.entry(id).or_default();
                    for row in &pulse {
                        *total += row.iter().sum::<f64>();
                    }
                } else {
                    out.ids.push(id);
                    out.loads.push(pulse);
                }
            }
            stock.bed != [0.; 5] || stock.head != [0.; 5] || stock.side != [0.; 5]
        });
        out
    }

    pub(super) fn finish_year(&mut self, delivery: &mut [f64]) {
        for (id, kg) in std::mem::take(&mut self.annual) {
            delivery[id as usize - 1] += kg;
        }
    }
}

/// Daily routing has no carryover, so the same accepted linear transfers
/// can be applied backwards from the outlet once per reach, independent of
/// the number of contributing hills. Weights multiply reported class kg.
pub(super) fn daily(
    channels: &[super::ChannelState],
    results: &[std::sync::OnceLock<super::RoutedDay>],
    passes: &crate::pass_store::PassStore,
    day: usize,
    threshold_kg: f64,
    weights: &mut [Mass],
    delivery: &mut [f64],
) {
    if results.last().unwrap().get().unwrap().sediment.export_kg == 0. {
        return;
    }
    weights.fill([0.; 5]);
    weights.last_mut().expect("watershed outlet").fill(1.);
    for (i, state) in channels.iter().enumerate().rev() {
        let w = weights[i];
        if w == [0.; 5] {
            continue;
        }
        let sediment = &results[i].get().unwrap().sediment;
        let [head, side] = sediment.delivery_factors;
        for (slot, &id) in state.hills.iter().enumerate() {
            if id > 0 {
                let factor = if slot == 2 { head } else { side };
                let classes = passes.inflow(id as usize - 1, day).classes;
                if !track_event(&classes, threshold_kg) {
                    continue;
                }
                delivery[id as usize - 1] +=
                    (0..5).map(|k| classes[k] * factor[k] * w[k]).sum::<f64>();
            }
        }
        for &parent in &state.parents {
            let p = &results[parent].get().unwrap().sediment;
            for k in 0..5 {
                if p.export_by_class_kg[k] > 0. {
                    weights[parent][k] +=
                        w[k] * head[k] * (p.downstream_mass_kg[k] / p.export_by_class_kg[k]);
                }
            }
        }
    }
}

/// Track the fraction of each entering head and side load still moving
/// after an accepted segment phase. New substrate contributes no hill mass.
pub(super) fn segment(factors: &mut [f64; 2], side_share: f64, supply: f64, accepted: f64) {
    factors[1] += side_share;
    if supply > 0. && accepted < supply {
        let retained = accepted.max(0.) / supply;
        factors[0] *= retained;
        factors[1] *= retained;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn event_cutoff_includes_equality_and_combines_classes() {
        let mass = [4., 0., 3., 0., 3.];
        assert!(track_event(&mass, 0.));
        assert!(track_event(&mass, 10.));
        assert!(!track_event(&mass, 10.0001));
    }
    #[test]
    fn fresh_detachment_and_two_deposition_phases_preserve_inlet_positions() {
        // 8 kg enter at the head, 4 kg along each half. First phase
        // deposits 6 of 12 kg. Next phase adds 4 kg fresh channel mass.
        let mut f = [1., 0.];
        segment(&mut f, 0.5, 12., 6.);
        segment(&mut f, 0.5, 10., 14.);
        assert_eq!([8. * f[0], 8. * f[1]], [4., 6.]);
        segment(&mut f, 0., 14., 7.);
        assert_eq!([8. * f[0], 8. * f[1]], [2., 3.]);
    }

    #[test]
    fn annual_reset_keeps_bed_and_suspension_for_a_later_release() {
        let mut src = Sources {
            hills: [1, 0, 2],
            outlet: true,
            ..Default::default()
        };
        let a = [2., 0., 0., 0., 0.];
        let empty = [[0.; 5]; 3];
        let mut step = Split {
            step: 0,
            through: 0.5,
            classes: [Transfer::default(); 5],
        };
        src.block(&[Step::new(&step, [a, [0.; 5], a])], &[]);
        let mut delivered = [0.; 2];
        src.finish_year(&mut delivered);
        assert_eq!(delivered, [0.; 2]);
        step.through = 1.;
        step.classes.fill(Transfer {
            head: 0.,
            side: 1.,
            updates: [(0., 1.); 2],
        });
        src.block(&[Step::new(&step, empty)], &[]);
        src.finish_year(&mut delivered);
        assert_eq!(delivered, [1., 0.]);
        step.classes.fill(Transfer {
            head: 1.,
            side: 1.,
            updates: [(1., 1.); 2],
        });
        src.block(&[Step::new(&step, empty)], &[]);
        let mut next = [0.; 2];
        src.finish_year(&mut next);
        assert_eq!(next, [1., 2.]);
        assert!(src.stocks.is_empty());
    }
}

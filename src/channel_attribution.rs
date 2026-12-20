//! Dry sediment from individual hills. A source follows the carrier's accepted
//! transfers. Fresh channel erosion can affect those transfers but has no hill ID.
use super::interval::storage::{Split, Transfer};
use std::collections::BTreeMap;
use std::sync::{Arc, Mutex};

type Mass = [f64; 5];

/// Class masses crossing a block boundary, indexed by time within the day.
/// Dry blocks allocate nothing. Offsets for trailing empty intervals are implicit.
#[derive(Default)]
pub(super) struct Series {
    start: usize,
    ends: Vec<usize>,
    loads: Vec<(i32, Mass)>,
}

impl Series {
    pub(super) fn get(&self, step: usize) -> &[(i32, Mass)] {
        let Some(i) = step.checked_sub(self.start) else {
            return &[];
        };
        let Some(&end) = self.ends.get(i) else {
            return &[];
        };
        let start = if i == 0 { 0 } else { self.ends[i - 1] };
        &self.loads[start..end]
    }

    fn push(&mut self, step: usize, id: i32, mass: Mass) {
        if self.ends.is_empty() {
            self.start = step;
        }
        let i = step - self.start;
        self.ends.resize(i + 1, self.loads.len());
        self.loads.push((id, mass));
        self.ends[i] = self.loads.len();
    }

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
    stocks: BTreeMap<i32, Stock>,
    // Only the terminal reach owns annual totals. The sparse map also
    // preserves a year's total when a source's physical stocks drain.
    pub(super) outlet: bool,
    pub(super) consumers: usize,
    annual: BTreeMap<i32, f64>,
}

impl Sources {
    pub(super) fn advance(
        &mut self,
        split: &Split,
        local: &[Mass; 3],
        parents: &[Arc<Series>],
        out: &mut Series,
    ) {
        for (slot, (&id, mass)) in self.hills.iter().zip(local).enumerate() {
            if id > 0 && *mass != [0.; 5] {
                let stock = self.stocks.entry(id).or_default();
                let into = if slot == 2 {
                    &mut stock.head
                } else {
                    &mut stock.side
                };
                for (v, m) in into.iter_mut().zip(mass) {
                    *v += m;
                }
            }
        }
        for parent in parents {
            for &(id, mass) in parent.get(split.step) {
                let head = &mut self.stocks.entry(id).or_default().head;
                for (v, m) in head.iter_mut().zip(mass) {
                    *v += m;
                }
            }
        }
        let factors = split.classes.map(|p| {
            [
                response(p, p.head, 0.),
                response(p, p.side, 0.),
                response(p, 0., 1.),
            ]
        });
        self.stocks.retain(|&id, stock| {
            let export: Mass = std::array::from_fn(|k| {
                let h = stock.head[k] * split.through;
                let s = stock.side[k] * split.through;
                stock.head[k] -= h;
                stock.side[k] -= s;
                let [head, side, bed] = factors[k];
                let opening = stock.bed[k];
                stock.bed[k] = h * head.1 + s * side.1 + opening * bed.1;
                h * head.0 + s * side.0 + opening * bed.0
            });
            if export != [0.; 5] {
                if self.outlet {
                    *self.annual.entry(id).or_default() += export.iter().sum::<f64>();
                } else {
                    out.push(split.step, id, export);
                }
            }
            stock.bed != [0.; 5] || stock.head != [0.; 5] || stock.side != [0.; 5]
        });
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
        let mut out = Series::default();
        let mut step = Split {
            step: 0,
            through: 0.5,
            classes: [Transfer::default(); 5],
        };
        src.advance(&step, &[a, [0.; 5], a], &[], &mut out);
        let mut delivered = [0.; 2];
        src.finish_year(&mut delivered);
        assert_eq!(delivered, [0.; 2]);
        step.through = 1.;
        step.classes.fill(Transfer {
            head: 0.,
            side: 1.,
            updates: [(0., 1.); 2],
        });
        src.advance(&step, &empty, &[], &mut out);
        src.finish_year(&mut delivered);
        assert_eq!(delivered, [1., 0.]);
        step.classes.fill(Transfer {
            head: 1.,
            side: 1.,
            updates: [(1., 1.); 2],
        });
        src.advance(&step, &empty, &[], &mut out);
        let mut next = [0.; 2];
        src.finish_year(&mut next);
        assert_eq!(next, [1., 2.]);
        assert!(src.stocks.is_empty());
    }
}

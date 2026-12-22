// Scalar consumers need only the accepted clock, direct outlet depth
// and mean spill. Keep the full strip rows for dissolved runon only.
struct Interval {
    start: f64,
    end: f64,
    dt: f64,
    outlet: f64,
    spill: f64,
}

pub(super) struct Replay<'a> {
    pub start: f64,
    pub end: f64,
    pub dt: f64,
    pub spill: f64,
    pub outlet: f64,
    pub mixing: Option<(&'a [Mixing], &'a [Strip])>,
}

#[derive(Default)]
pub(super) struct Steps {
    cells: usize,
    intervals: Vec<Interval>,
    strips: Vec<Strip>,
    mixing: Vec<Mixing>,
}

impl Steps {
    pub fn push(&mut self, step: Step<'_>) {
        debug_assert!(self.intervals.is_empty() || self.cells == step.strips.len());
        debug_assert!(self.intervals.is_empty() || self.mixing.is_empty() == step.mixing.is_none());
        self.cells = step.strips.len();
        self.intervals.push(Interval {
            start: step.start,
            end: step.end,
            dt: step.dt,
            outlet: step.outlet_depth(),
            spill: step.strips.iter().map(|s| s.spill).sum::<f64>() / self.cells as f64,
        });
        if let Some(rows) = step.mixing {
            debug_assert_eq!(rows.len(), self.cells);
            self.strips.extend_from_slice(step.strips);
            self.mixing.extend_from_slice(rows);
        }
    }

    pub fn len(&self) -> usize {
        self.intervals.len()
    }

    pub fn iter(&self) -> impl ExactSizeIterator<Item = Replay<'_>> + DoubleEndedIterator {
        self.intervals.iter().enumerate().map(|(i, t)| Replay {
            start: t.start,
            end: t.end,
            dt: t.dt,
            spill: t.spill,
            outlet: t.outlet,
            mixing: (!self.mixing.is_empty()).then(|| {
                let range = i * self.cells..(i + 1) * self.cells;
                (&self.mixing[range.clone()], &self.strips[range])
            }),
        })
    }
}

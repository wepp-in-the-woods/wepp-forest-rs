// A single homogeneous plane. All water stocks and transfers here are
// depths over a whole strip. Origins are first pulse, second pulse, patch.
use crate::event::ponding::Ponding;
#[derive(Clone, Copy, Default)]
struct Water([f64; 3]);
impl Water {
    fn sum(self) -> f64 {
        self.0.into_iter().sum()
    }
    fn add(&mut self, b: Water) {
        for (x, y) in self.0.iter_mut().zip(b.0) {
            *x += y;
        }
    }
    fn take(&mut self, amount: f64) -> Water {
        let supply = self.sum();
        if amount == 0. {
            return Self::default();
        }
        assert!(amount > 0. && amount <= supply);
        if amount == supply {
            return std::mem::take(self);
        }
        let w = Water(self.0.map(|v| v * (amount / supply)));
        for (x, y) in self.0.iter_mut().zip(w.0) {
            *x -= y;
        }
        w
    }
}
#[derive(Default)]
struct Parcel {
    water: Water,
    load: Load,
    // Discharge per unit width during the wet portion of the step.
    q: f64,
}
#[derive(Default)]
struct StripState {
    mobile: Water,
    held: Water,
    soil: Water,
    f: f64,     // advancing mobile length / dx
    w: f64,     // area contacted in the current wetting episode / strip area
    front: f64, // mean cumulative intake during this episode
    load: Load,
}
struct Bench {
    site: Site,
    plane: Plane,
    grade: f64,
    dx: f64,
    area: f64,
    room: f64,
}
#[derive(Default)]
struct Account {
    accepted: Water,
    cut: Water,
    capture: f64,
    reinf: f64,
    det: Classes,
    exchange: Exchange,
    splits: usize,
    emptied: usize,
    exiting_dry: f64,
    limited: usize,
}
impl StripState {
    fn depth(&self) -> f64 {
        if self.f > 0. {
            self.mobile.sum() / self.f
        } else {
            0.
        }
    }
    fn space(&self, b: &Bench) -> f64 {
        (b.room * self.w - self.soil.sum()).max(0.)
    }
    fn soak(&mut self, b: &Bench, dt: f64, a: &mut Account) {
        let w = self.w;
        let m = self.mobile.sum();
        let r = self.held.sum();
        if w == 0. || (m == 0. && r == 0.) {
            return;
        }
        let mut column = Ponding {
            front_m: self.front / w,
            retained_m: r / w,
            mobile_m: m / w,
            ponded: true,
        };
        // Preserve the episode until the incoming transfer is known.
        let flux = column.step(b.plane, dt, 0., false, self.space(b) / w);
        let entry = if flux.entry == m / w + r / w {
            m + r
        } else {
            (flux.entry * w).min(m + r)
        };
        let held = entry.min(r);
        let take = if entry == m + r {
            m
        } else {
            (entry - held).min(m)
        };
        self.soil.add(self.held.take(held));
        self.soil.add(self.mobile.take(take));
        self.front += held + take;
        a.reinf += take;
        // With no rain or change in capacity, all other mobile loss
        // replenishes storage. Retained water alone can also drain.
        let cap = if column.mobile_m == 0. {
            self.mobile.sum()
        } else {
            (b.plane.depression * w - self.held.sum())
                .max(0.)
                .min(self.mobile.sum())
        };
        self.held.add(self.mobile.take(cap));
        a.capture += cap;
    }
    fn react(&mut self, b: &Bench, q: f64, time: f64, a: &mut Account) {
        let m = self.mobile.sum();
        if time == 0. || (m == 0. && self.load.0.is_empty()) {
            return;
        }
        let mut budget = Budget::default();
        let output = b
            .site
            .p
            .cell(
                Contact {
                    area: b.area,
                    slope: b.grade,
                    q: q * (b.site.p.area / b.site.length),
                    dt: time,
                    rain_rate: 0.,
                    water: Strip {
                        spill: 0.,
                        mobile: m,
                        out: 0.,
                    },
                    volume: b.area * m,
                },
                b.site.width,
                &mut self.load,
                (3, 1),
                &mut budget,
                &mut a.exchange,
                &mut [0.; 2],
            )
            .unwrap();
        assert!(output.0.is_empty());
        add(&mut a.det, budget.rill);
    }
    fn reset(&mut self, arriving: bool) {
        if self.mobile.sum() == 0. {
            self.f = 0.;
            if self.held.sum() == 0. && !arriving {
                self.front = 0.;
                self.w = 0.;
            }
        }
    }
    // Allocate a volume per unit area to cover the missing distance.
    // A covered but immobile film needs no second storage charge.
    fn cover(&mut self, b: &Bench, depth: f64, amount: f64) -> (f64, f64) {
        let old = self.f;
        let inside = depth * (self.w - old);
        let cost = depth + b.plane.depression;
        let need = inside + cost * (1. - self.w);
        let end = if amount >= need {
            1.
        } else if amount <= inside {
            old + amount / depth
        } else {
            self.w + (amount - inside) / cost
        };
        self.f = end.min(1.);
        let capture = b.plane.depression * (self.f - self.w).max(0.);
        self.w = self.w.max(self.f);
        (capture, (amount - need).max(0.))
    }
    fn store(&mut self, d: f64, a: &mut Account) {
        let c = d.min(self.mobile.sum());
        self.held.add(self.mobile.take(c));
        a.capture += c;
    }
    fn drain_time(&self, b: &Bench) -> Option<f64> {
        if self.f != 1. || b.plane.ks == 0. || self.space(b) < self.mobile.sum() {
            return None;
        }
        let s = b.plane.suction;
        let h = self.mobile.sum();
        let f = self.front;
        // The initial mobile depth also replaces infiltrating retained
        // water when depression storage is full.
        let t = (crate::infiltration::integral(f + h, s) - crate::infiltration::integral(f, s))
            / b.plane.ks;
        (t > 0.).then_some(t)
    }
    fn advance(
        &mut self,
        b: &Bench,
        dt: f64,
        slope: f64,
        inlet: Parcel,
        panels: usize,
        a: &mut Account,
    ) -> Parcel {
        let mut pass = Parcel::default();
        let supply = inlet.water.sum();
        let alpha = f64::from(b.plane.alpha);
        let mut end = dt;
        let mut count = 1;
        if panels > 1
            && let Some(t) = self.drain_time(b)
            && t <= dt
        {
            end = t;
            count = panels;
            a.splits += 1;
        }
        let mut pending = 0.;
        let mut wet_time = 0.;
        let was = self.mobile.sum();
        let mut elapsed = 0.;
        for j in 0..count {
            let step = if j + 1 == count {
                end - elapsed
            } else {
                end / count as f64
            };
            let start = self.depth();
            self.soak(b, step, a);
            elapsed += step;
            let m = self.mobile.sum();
            if m == 0. {
                self.react(b, 0., step, a);
                self.reset(supply > 0.);
                break;
            }
            let h = self.depth();
            let mut q = alpha * mean_power(start, h);
            if count == 1 && slope != 0. {
                let right = start + slope;
                let future =
                    right - 0.5 * alpha * step / b.dx * (pow15(right) - pow15(start - slope));
                q *= pow15(future / start);
            }
            let budget = q * step / b.dx;
            let old = self.f;
            let (capture, through) = if old == 1. {
                (0., budget)
            } else {
                self.cover(b, (q / alpha).cbrt().powi(2), budget)
            };
            let outgoing = through.min((m - capture).max(0.));
            if outgoing < through {
                a.limited += 1;
            }
            let face = if budget > 0. { outgoing / budget } else { 0. };
            if old < 1. {
                let area_time = 0.5 * (old + self.f) * step * (1. - face);
                self.react(b, q, area_time, a);
            }
            if outgoing > 0. {
                let time = step * face;
                self.react(b, q, time, a);
                pass.load.mix(&self.load.withdraw([outgoing / m; 5]));
                pass.water.add(self.mobile.take(outgoing));
                wet_time += time;
            }
            pending = capture;
            if self.mobile.sum() == 0. {
                self.reset(supply > 0.);
                break;
            }
        }
        if elapsed < dt && count > 1 {
            self.soak(b, dt - elapsed, a);
            if self.mobile.sum() == 0. {
                self.react(b, 0., dt - elapsed, a);
            }
        }
        self.reset(supply > 0.);
        if was > 0. && self.f == 0. {
            a.emptied += 1;
            a.exiting_dry += pass.water.sum();
        }
        if self.f == 0. && supply > 0. {
            let depth = (inlet.q / alpha).cbrt().powi(2);
            pending = self.cover(b, depth, supply).0;
        }
        self.mobile.add(inlet.water);
        self.load.mix(&inlet.load);
        if pending > 0. {
            self.store(pending, a);
        }
        if self.mobile.sum() == 0. {
            self.react(b, 0., dt, a);
            self.reset(false);
        }
        if wet_time > 0. {
            pass.q = pass.water.sum() * b.dx / wet_time;
        }
        assert!(
            self.f >= 0.
                && self.f <= self.w
                && self.w <= 1.
                && (self.f > 0.) == (self.mobile.sum() > 0.)
        );
        pass
    }
}

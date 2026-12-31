// A stencil holds one common depth interval at three synchronized openings.
// W is signed mobile depth. Q uses a signed continuation below activation
// only for reconstruction. All physical withdrawals still go through D4.
#[derive(Clone, Copy)]
struct Point {
    w: f64,
    area: f64,
    k: f64,
    cap: f64,
}
impl Point {
    fn q(self) -> f64 {
        self.area * (self.k * self.w).min(self.cap)
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum Scheme {
    Cascade,
    Exact,
    Raw,
    Flux,
    Balanced,
}

impl BinLaw {
    fn face(self, [l, c, r]: [Point; 3], input: f64, room: f64, scheme: Scheme) -> (f64, f64) {
        let base = self.solve(c.w, input, c.k);
        if scheme == Scheme::Cascade
            || base.1 == 0.
            || c.k * self.dt >= 1.
            || l.k == 0.
            || r.k == 0.
        {
            return base;
        }
        if scheme == Scheme::Exact || scheme == Scheme::Raw {
            return self.integrated([l.w, c.w, r.w], input, room);
        }
        // Express a discharge difference as an equivalent central storage
        // difference. Only this prediction sees the neighbors' coefficients.
        let project = |p: Point| c.w + (p.q() - c.q()) / (c.k * c.area);
        let left = project(l);
        let a = base.1 - self.solve(left, input, c.k).1;
        let b = self.solve(project(r), input, c.k).1 - base.1;
        if !((a > 0. && b > 0.) || (a < 0. && b < 0.)) {
            return base;
        }
        // Cell widths in travel time are 1/k. The center-to-face distance
        // divided by the outer center-to-center distance is 1/4 on a plane.
        let weight = 1. / (2. + c.k / l.k + c.k / r.k);
        let decay = c.k + if self.vertical > 0. { self.kv } else { 0. };
        let mut size = ((a + b).abs() * weight)
            .min(a.abs())
            .min(b.abs())
            .min((c.w - left).abs() * (-decay * self.dt).exp())
            .min(base.1 * (1. / (c.k * self.dt) - 1.));
        if scheme == Scheme::Balanced {
            size = size.min((input * self.dt - base.0 - base.1).abs());
        }
        let mut rate = c.k * ((base.1 + size.copysign(a)) / base.1);
        if rate < c.k && c.w > 0. {
            let required = (input - room / self.dt - (self.kv * c.w).min(self.vertical)).max(0.);
            rate = rate.max((required / c.w).min(c.k));
        }
        self.solve(c.w, input, rate)
    }
}

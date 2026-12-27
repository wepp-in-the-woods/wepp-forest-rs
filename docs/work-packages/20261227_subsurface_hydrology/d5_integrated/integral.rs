// The D4 base and hypothetical solutions only predict a shape.
// Only the last returned pair participates in the volume ledger.
#[derive(Clone, Copy)]
struct BinLaw {
    dt: f64,
    kv: f64,
    kh: f64,
    vertical: f64,
    horizontal: f64,
}
impl BinLaw {
    fn solve(self, w: f64, input: f64, kh: f64) -> (f64, f64) {
        losses(
            w,
            input,
            self.dt,
            self.kv,
            kh,
            self.vertical,
            self.horizontal,
        )
    }
    fn integrated(self, xs: [f64; 3], input: f64, room: f64) -> (f64, f64) {
        self.test_flux(xs, input, room, true)
    }
    fn test_flux(self, [l, w, r]: [f64; 3], input: f64, room: f64, protect: bool) -> (f64, f64) {
        let k = self.kh;
        let base = self.solve(w, input, k);
        if base.1 == 0. || !((l < w && w < r) || (r < w && w < l)) {
            return base;
        }
        let a = base.1 - self.solve(l, input, k).1;
        let b = self.solve(r, input, k).1 - base.1;
        if !(a > 0. && b > 0. || a < 0. && b < 0.) {
            return base;
        }
        let mut size = ((a + b).abs() / 4.).min(a.abs()).min(b.abs());
        if protect {
            // With the same input, the two D4 solutions retain at least
            // this much of their opening difference, even across caps.
            let decay = k + if self.vertical > 0. { self.kv } else { 0. };
            size = size.min((w - l).abs() * (-decay * self.dt).exp());
        }
        let g = size.copysign(a);
        let mut rate = k * ((base.1 + g) / base.1);
        if rate < k && w > 0. {
            // Honour the opening discharge used to credit throughflow.
            let required = (input - room / self.dt - (self.kv * w).min(self.vertical)).max(0.);
            rate = rate.max((required / w).min(k));
        }
        self.solve(w, input, rate)
    }
}

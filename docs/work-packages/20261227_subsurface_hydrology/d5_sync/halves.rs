// Estimate k* from the bin mean, then integrate two chronological deliveries.
// Both losses are recomputed on the accepted trajectory in each half.
impl BinLaw {
    fn halves(self, xs: [f64; 3], local: f64, incoming: [f64; 2]) -> (f64, [f64; 2]) {
        let mean = local + (incoming[0] + incoming[1]) / self.dt;
        let k = self.face_rate(xs, mean, f64::INFINITY, true);
        let half = Self {
            dt: self.dt / 2.,
            ..self
        };
        let mut w = xs[1];
        let mut down = 0.;
        let mut side = [0.; 2];
        for (j, inflow) in incoming.into_iter().enumerate() {
            let (v, h) = half.solve(w, local + inflow / half.dt, k);
            assert!(v >= 0. && h >= 0.);
            down += v;
            side[j] = h;
            w += local * half.dt + inflow - v - h;
        }
        (down, side)
    }
}

// Match a uniform plateau by solving for both incoming half volumes.
fn plateau(law: BinLaw, w: f64, local: f64) -> (f64, [f64; 2]) {
    let mut q = [0.; 2];
    for _ in 0..f64::MANTISSA_DIGITS {
        q = law.halves([w; 3], local, q).1;
    }
    let (v, f) = law.halves([w; 3], local, q);
    for i in 0..2 {
        assert!((q[i] - f[i]).abs() <= 128. * f64::EPSILON * (w.abs() + local * law.dt + q[i]));
    }
    (w + local * law.dt - v, q)
}

//! Uniform saturation return on the Forest equivalent plane. Forest
//! hdrive.for and Rust event.rs use q = alpha h^(3/2). The pinned
//! openWEPP ce22bcd ofe_routing/kinematic_wave.rs uses the same exponent.
//! First-order conservative upwind flux, fixed Forest friction each day.
pub(super) struct Plane {
    depths: Vec<f64>,
    forecast: Vec<f64>,
}
pub(super) const HOUR: f64 = 3600.;
impl Plane {
    pub fn new(n: usize) -> Self {
        assert!(n > 0);
        Self {
            depths: vec![0.; n],
            forecast: vec![0.; n],
        }
    }
    pub fn stored(&self) -> f64 {
        self.depths.iter().sum::<f64>() / self.depths.len() as f64
    }
    // Metres over the whole plane. No upslope inflow or second infiltration.
    pub fn step(&mut self, supply: f64, length: f64, alpha: f64, seconds: f64) -> f64 {
        assert!(supply >= 0. && length > 0. && alpha > 0. && seconds > 0.);
        let dx = length / self.depths.len() as f64;
        let rate = supply / seconds;
        let mut remaining = seconds;
        let mut outlet = 0.;
        while remaining > 0. {
            // Bound wave speed during this step by adding at most the
            // remaining depth. Target Courant 0.9 follows openWEPP.
            let bound = self.depths.iter().copied().fold(0., f64::max) + remaining * rate;
            if bound == 0. {
                break;
            }
            let dt = remaining.min(0.9 * dx / (1.5 * alpha * bound.sqrt()));
            // Heun predictor/corrector. Use the identical face flux in
            // both adjacent cells and integrate the outlet at both stages.
            let mut incoming = 0.;
            for (&h, predict) in self.depths.iter().zip(&mut self.forecast) {
                let outgoing = alpha * h * h.sqrt();
                *predict = h + dt * ((incoming - outgoing) / dx + rate);
                incoming = outgoing;
            }
            let first = incoming;
            incoming = 0.;
            for (h, &predict) in self.depths.iter_mut().zip(&self.forecast) {
                let outgoing = alpha * predict * predict.sqrt();
                *h = 0.5 * (*h + predict + dt * ((incoming - outgoing) / dx + rate));
                assert!(*h >= 0.);
                incoming = outgoing;
            }
            outlet += 0.5 * dt * (first + incoming) / length;
            remaining -= dt;
        }
        outlet
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn constant_rain_and_dry_recession_close() {
        let mut p = Plane::new(16);
        let mut supply = 0.;
        let mut total = 0.;
        for i in 0..48 {
            let r = if i == 23 { 0.012 } else { 0. };
            let out = p.step(r, 87.9, 1.5, HOUR);
            if i < 23 {
                assert_eq!(out, 0.);
            }
            if i == 23 {
                assert!(out > 0. && out < r);
            }
            if i == 24 {
                assert!(out > 0.);
            }
            supply += r;
            total += out;
            assert!((supply - total - p.stored()).abs() < 1e-12);
        }
    }
    #[test]
    fn rising_limb_converges_to_characteristics() {
        // Before concentration the toe depth is i*t. Integrated
        // discharge over the plane is alpha*i^(3/2)*t^(5/2)/(2.5*L).
        let (l, alpha, i, t) = (90., 2., 5e-6_f64, 200_f64);
        let exact = alpha * i.powf(1.5) * t.powf(2.5) / (2.5 * l);
        let mut previous = exact;
        for n in [8, 16, 32, 64] {
            let out = Plane::new(n).step(i * t, l, alpha, t);
            let error = (out - exact).abs();
            eprintln!(
                "n={n} exact={exact} out={out} relative_error={}",
                error / exact
            );
            assert!(error < previous);
            previous = error;
        }
        assert!(previous < exact / 64.);
    }
    #[test]
    fn long_uniform_supply_matches_steady_storage() {
        let (l, alpha, rate) = (87.9, 1.7, 1e-5_f64);
        let mut p = Plane::new(32);
        p.step(rate * HOUR, l, alpha, HOUR);
        let out = p.step(rate * HOUR, l, alpha, HOUR);
        let expected = (1..=32)
            .map(|j| (rate * l * (j as f64 / 32.) / alpha).powf(2. / 3.))
            .sum::<f64>()
            / 32.;
        assert!((out - rate * HOUR).abs() < 1e-12);
        assert!((p.stored() - expected).abs() < 1e-12);
    }
}

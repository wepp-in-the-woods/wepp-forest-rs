// Scratch water-only screening on constant-material, source-free reaches.
// Stage volumes are depths over one strip. No backward or same-step
// throughflow is admissible to timed.rs, even with positive final stock.
struct Trial {
    h: Vec<f64>,
    pred: Vec<f64>,
    out: Vec<f64>,
    g: Vec<f64>,
}
fn pow15(x: f64) -> f64 {
    x * x.sqrt()
}
impl Trial {
    fn new(n: usize, opening: f64) -> Self {
        Self {
            h: vec![opening; n],
            pred: vec![0.; n],
            out: vec![0.; n],
            g: vec![0.; n + 1],
        }
    }
    fn advance(
        &mut self,
        mode: &str,
        lambda: f64,
        inlet: f64,
        strips: &mut [Strip],
    ) -> Result<(), (usize, f64, f64)> {
        let n = self.h.len();
        let h = &self.h;
        if mode == "muscl" {
            // Minmod slope, Hancock half-step prediction on a linear cell.
            for i in 0..n {
                let l = if i == 0 { 0. } else { h[i] - h[i - 1] };
                let r = if i + 1 == n { 0. } else { h[i + 1] - h[i] };
                let half = if l * r > 0. {
                    0.5 * l.signum() * l.abs().min(r.abs())
                } else {
                    0.
                };
                let right = h[i] + half;
                let forecast = right - 0.5 * lambda * (pow15(right) - pow15(h[i] - half));
                self.out[i] = lambda * pow15(forecast);
            }
        } else {
            // Constant-alpha specialization of openWEPP ce22bcd
            // ofe_routing/kinematic_wave.rs, predictor_corrector_stages
            // and apply_tvd_stage. Check net transfers before commitment.
            let mut left = inlet;
            let mut incoming = inlet;
            for i in 0..n {
                let f = if i + 1 < n {
                    pow15(h[i + 1])
                } else {
                    (2. * pow15(h[i]) - pow15(h[i - 1])).max(0.)
                };
                let forward = (lambda * f).min(h[i] + left);
                let predictor = (h[i] + left) - forward;
                let back = (lambda * pow15(predictor)).min(h[i] + incoming);
                let corrector = (h[i] + incoming) - back;
                self.pred[i] = 0.5 * (predictor + corrector);
                self.out[i] = 0.5 * (forward + back);
                left = forward;
                incoming = back;
            }
            let g = |i: usize, r: f64| {
                let c = 1.5 * lambda * h[i].sqrt();
                0.5 * if c > 0.5 { 0.25 } else { c * (1. - c) } * (1. - (2. * r).clamp(0., 1.))
            };
            for i in 0..n - 1 {
                let dh = h[i + 1] - h[i];
                self.g[i + 1] = if dh == 0. {
                    0.
                } else {
                    let a = if i > 0 {
                        h[i] - h[i - 1]
                    } else {
                        h[i + 2] - h[i + 1]
                    };
                    let b = if i + 2 < n { h[i + 2] - h[i + 1] } else { a };
                    dh * (g(i, a / dh) + g(i + 1, b / dh))
                };
            }
            let mut scale = 1_f64;
            for i in 0..n {
                let loss = self.g[i] - self.g[i + 1];
                if loss > 0. {
                    scale = scale.min(self.pred[i] / loss);
                }
            }
            for i in 0..n {
                self.out[i] -= scale * self.g[i + 1];
            }
        }
        let mut left = inlet;
        for i in 0..n {
            let f = self.out[i];
            if !(0. <= f && f <= self.h[i]) {
                return Err((i + 1, self.h[i], f));
            }
            strips[i] = Strip {
                spill: 0.,
                mobile: self.h[i],
                out: f,
            };
            self.h[i] = (self.h[i] - f) + left;
            left = f;
        }
        Ok(())
    }
}

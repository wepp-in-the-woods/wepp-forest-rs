// Source-free, constant material. One moving wet edge. Depth and time
// normalized by plateau depth and the time for plateau water to cross dx.
// No pulse duration, analytical face or arrival time is available here.
struct Tracker {
    h: Vec<f64>,
    full: usize,
    fraction: f64,
}
#[derive(Default, Clone, Copy)]
struct Pass {
    opening: f64, // strip-average depth
    out: f64,     // transferred depth
    rate: f64,    // discharge / plateau discharge on the wet face
    face: f64,    // fraction of step with outgoing contact
    inside: f64,  // additional area-time in the advancing strip
}
impl Tracker {
    fn new(n: usize, wet: bool) -> Self {
        Self {
            h: vec![if wet { 1. } else { 0. }; n],
            full: if wet { n } else { 0 },
            fraction: 0.,
        }
    }
    fn advance(&mut self, dt: f64, supply: f64, rows: &mut [Pass]) {
        let n = self.h.len();
        let k = self.full;
        let f = self.fraction;
        let tip = if f > 0. { self.h[k] / f } else { 0. };
        // Hancock prediction with minmod reconstruction on full cells.
        // A partly filled neighbor contributes its wet depth, not its
        // depth averaged over dry ground.
        for i in 0..k {
            let h = self.h[i];
            let a = if i == 0 { 0. } else { h - self.h[i - 1] };
            let b = if i + 1 < k {
                self.h[i + 1] - h
            } else if f > 0. {
                tip - h
            } else {
                0.
            };
            let half = if a * b > 0. {
                0.5 * a.signum() * a.abs().min(b.abs())
            } else {
                0.
            };
            let r = h + half;
            let rate = pow15(r - 0.5 * dt * (pow15(r) - pow15(h - half)));
            rows[i] = Pass {
                opening: h,
                out: dt * rate,
                rate,
                face: 1.,
                inside: 0.,
            };
        }
        if k < n {
            let incoming = if k == 0 { supply } else { rows[k - 1].out };
            // On first entry the incoming discharge initializes depth.
            // Subsequent motion follows q/h at the reconstructed wet depth.
            let speed = if f > 0. {
                tip.sqrt()
            } else {
                (incoming / dt).cbrt()
            };
            let distance = speed * dt;
            assert!(distance <= 1.);
            let gap = 1. - f;
            let covered = distance.min(gap);
            let beyond = (distance - gap).max(0.);
            let after = if distance > 0. { beyond / distance } else { 0. };
            let rate = pow15(tip);
            rows[k] = Pass {
                opening: self.h[k],
                out: tip * beyond,
                rate,
                face: after,
                inside: (f + 0.5 * covered) * (1. - after),
            };
            if distance >= gap || f + distance == 1. {
                self.full += 1;
                if self.full < n {
                    // New water waits until close. Count the swept triangle
                    // excluded from erosion for lack of opening stock.
                    rows[self.full].inside = 0.5 * beyond * after;
                }
                self.fraction = if self.full < n { beyond } else { 0. };
            } else {
                self.fraction = f + distance;
            }
        }
        let mut incoming = supply;
        for (depth, r) in self.h.iter_mut().zip(rows.iter()).take((k + 2).min(n)) {
            assert!(
                r.out >= 0. && r.out <= *depth && depth.is_finite(),
                "unfunded {} {} f={f} k={k}",
                r.out,
                *depth
            );
            *depth = (*depth - r.out) + incoming;
            incoming = r.out;
        }
        if self.full < n {
            assert_eq!(self.h[self.full] > 0., self.fraction > 0.);
        }
    }
}

// Independent check for a sustained plateau. The moving edge sweeps
// a triangle until it exits, then a full rectangle. Include the area
// omitted by opening-volume chemistry at a strip's first entry.
fn geometry() {
    let mut file = output(
        "geometry.csv",
        "n,c,phase,area_time,expected,excluded,peak_stock_error,peak_area_error",
    );
    for n in [40, 80, 160] {
        for c in [0.1875, 0.375, 0.75] {
            let dt = c / 1.5;
            for phase in [
                0.,
                0.125,
                0.5,
                0.875,
                1_f64.next_down(),
                1.,
                1_f64.next_up(),
            ] {
                let mut clock = 0.;
                let mut steps = if phase == 0. { 1 } else { 0 };
                let length = n as f64;
                let mut state = Tracker::new(n, false);
                let mut rows = vec![Pass::default(); n];
                let (mut total, mut excluded, mut peak, mut area) = (0., 0., 0_f64, 0_f64);
                while clock < 2. * length {
                    let end = ((steps as f64 + phase) * dt).min(2. * length);
                    steps += 1;
                    let time = end - clock;
                    state.advance(time, time, &mut rows);
                    for (i, r) in rows.iter().enumerate() {
                        total += (r.face + r.inside) * time;
                        if r.opening == 0. {
                            excluded += r.inside * time;
                        }
                        peak = peak.max((state.h[i] - (end - i as f64).clamp(0., 1.)).abs());
                    }
                    let wetted = length.min(end);
                    let expected = wetted * (end - wetted / 2.);
                    area = area.max((total - expected).abs());
                    clock = end;
                }
                let expected = 1.5 * length * length;
                assert!(peak <= 1e-7 && area / expected <= 1e-7);
                writeln!(
                    file,
                    "{n},{c},{phase},{total},{expected},{excluded},{peak},{area}"
                )
                .unwrap();
            }
        }
    }
}

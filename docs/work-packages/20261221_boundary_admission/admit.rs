// Inserted by study.py into continuous::erosion::timed::boundary.
// At distance x the plateau lasts until T+b. The tail discharges
// q0 (b/(t-T))^3. Integrate on only the wet portion of each interval.
struct Face {
    front: f64,
    b: f64,
}
impl Face {
    fn new(x: f64, velocity: f64, duration: f64) -> Self {
        let b = 2. * x / (3. * velocity);
        let front = if b <= 2. * duration {
            x / velocity
        } else {
            duration + (b.powi(3) / (2. * duration)).sqrt()
        };
        Self { front, b }
    }
    fn seconds(&self, now: f64, end: f64, duration: f64) -> f64 {
        let wet = now.max(self.front);
        if end <= wet {
            return 0.;
        }
        let b = self.b;
        let plateau = (end.min(duration + b) - wet).max(0.);
        let start = wet.max(duration + b);
        if end <= start {
            return plateau;
        }
        let (u, v) = (start - duration, end - duration);
        plateau + b.powi(3) * (end - start) * (v + u) / (2. * (u * v).powi(2))
    }
}

fn suite(
    p: &Physics,
    plane: Plane,
    widths: (f64, f64),
    a: &Crossing,
    label: &str,
    duration: f64,
    clock: usize,
) {
    let n = p.slopes.len();
    for (mode, imposed) in [
        ("point", 0),
        ("flux", 0),
        ("first", 1),
        ("section", n / 20),
        ("all", n),
    ] {
        simulate(p, plane, widths, a, label, duration, clock, mode, imposed);
    }
    if clock == 750 && n <= 160 {
        simulate(p, plane, widths, a, label, duration, 64, "point", 0);
        if label == "loaded" {
            simulate(p, plane, widths, a, label, duration, 64, "pulse", 0);
        }
    }
}

fn simulate(
    p: &Physics,
    plane: Plane,
    widths: (f64, f64),
    a: &Crossing,
    label: &str,
    duration: f64,
    clock: usize,
    mode: &str,
    imposed: usize,
) {
    use std::io::{BufWriter, Write};
    let n = p.slopes.len();
    let factor = n / 20;
    let key = format!("{label}-{mode} {n} {clock}");
    let file = std::fs::File::create_new(format!("{label}-{mode}-{n}-{clock}.bin")).unwrap();
    let mut history = BufWriter::new(file);
    let mut state = State::new(n);
    let mut exchange = Exchange::default();
    exchange.sections.resize_with(20, Section::default);
    let mut gross = vec![[0.; 2]; n];
    let mut wave = Wave::new(n);
    let mut work = Workspace::new(vec![0.; n]);
    let area = p.area / n as f64;
    let dx = f64::from(plane.length) / n as f64;
    let width = p.area / f64::from(plane.length);
    let rate = a.volume / duration;
    let velocity = (f64::from(plane.alpha).powi(2) * rate / width).cbrt();
    let legacy = clock == 64;
    let nominal = if legacy {
        1. / 64.
    } else {
        clock as f64 / 1000. * dx / (1.5 * velocity)
    };
    let faces: Vec<_> = (1..=imposed)
        .map(|j| Face::new(j as f64 * dx, velocity, duration))
        .collect();
    work.imposed.resize(imposed, 0.);
    let mut now = 0.;
    let mut tick = 1;
    let mut sent = 0.;
    let mut incoming = Vec::new();
    if mode == "pulse" {
        incoming.push(scaled(a, 1., 0.));
        sent = a.volume;
    }
    let mut accepted = 0.;
    let mut water = 0.;
    let mut above = 0.;
    let mut row = [0_f64; 21];
    while now < 10. * WINDOW {
        let edge = tick as f64 * nominal;
        let mut end = edge.min(10. * WINDOW);
        if legacy {
            for cut in [
                DURATION / 16.,
                DURATION / 8.,
                DURATION / 4.,
                DURATION / 2.,
                DURATION,
                2. * DURATION,
            ] {
                if now < cut {
                    end = end.min(cut);
                }
            }
        } else if now < duration {
            end = end.min(duration);
        }
        if end == edge {
            tick += 1;
        }
        let dt = end - now;
        assert!(dt > 0.);
        for b in &incoming {
            assert_eq!(b.at_s, now);
            wave.accept(b.volume, p.area);
            accepted += b.volume;
        }
        let amount = if mode == "pulse" {
            0.
        } else {
            a.volume * (end.min(duration) / duration) - sent
        };
        assert!(amount >= 0.);
        sent += amount;
        // The inlet is a left face, just like an interior neighbor.
        // Its integral joins the stock only after the outgoing flux.
        if mode != "point" {
            work.inlet = amount / area;
        }
        for (depth, face) in work.imposed.iter_mut().zip(&faces) {
            *depth = rate * face.seconds(now, end, duration) / area;
        }
        let flux = wave.advance_observed(
            plane,
            dt,
            0.,
            true,
            &mut work,
            |_, _, s, strips, mixing, _| {
                assert_eq!(s, dt, "unexpected CFL split {key}");
                let step = Step {
                    start: now,
                    end,
                    dt,
                    rain_rate: 0.,
                    strips,
                    mixing,
                };
                let (balance, _) = state
                    .advance(
                        p,
                        &step,
                        (2, 1328),
                        widths,
                        &incoming,
                        &mut exchange,
                        &mut gross,
                    )
                    .unwrap();
                above += balance.above;
                row[0] = end;
                for j in 1..=20 {
                    row[j] = strips[j * factor - 1].out * area;
                }
                for value in row {
                    history.write_all(&value.to_le_bytes()).unwrap();
                }
            },
        );
        water += flux.runoff * p.area;
        incoming.clear();
        if amount > 0. {
            let mut b = scaled(a, amount / a.volume, end);
            // Only the historical fixture reconstructs water from its
            // fractional mineral dose. Keep the same f64 face integral
            // on both sides of the matched timing comparison.
            if !legacy {
                b.volume = amount;
            }
            if mode == "point" {
                incoming.push(b);
            } else {
                state.mobile[0].mix(&b.load);
                exchange.accepted.mix(&b.load);
                accepted += b.volume;
            }
        }
        now = end;
    }
    history.flush().unwrap();
    assert!(incoming.is_empty());
    assert_eq!(sent, a.volume);
    // REPORT
}

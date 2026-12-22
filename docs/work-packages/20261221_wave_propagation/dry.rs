use std::io::{BufWriter, Write};

// Only the error surface required by the two pinned rill functions.
#[derive(Debug)]
enum DirectRuntimeError {
    DirectDomainViolation { field: &'static str },
    DirectClosureToleranceExceeded { field: &'static str },
}
fn validate_finite(field: &'static str, value: f64) -> Result<(), DirectRuntimeError> {
    assert!(value.is_finite(), "{field}");
    Ok(())
}
include!("physics.rs");

struct Law {
    critical: f64,
    spacing: f64,
    kr: f64,
    rill: f64,
    width: f64,
    friction: (f64, f64),
    slopes: [f64; 2],
    roots: [f64; 2],
}
#[derive(Default, Clone, Copy)]
struct Contact {
    above: f64,
    potential: f64,
}
impl Law {
    fn shear(&self, q: f64, zone: usize) -> f64 {
        erosion_shears(
            q / self.width * self.spacing,
            self.slopes[zone],
            self.rill,
            self.spacing,
            false,
            self.friction.0,
            self.friction.1,
        )
        .unwrap()
        .0
    }
    fn record(&self, contact: &mut Contact, zone: usize, q: f64, area: f64, dt: f64) {
        if q > self.roots[zone] {
            let tau = self.shear(q, zone);
            assert!(tau > self.critical);
            let wetted = area * (self.rill / self.spacing);
            contact.above += wetted * dt;
            contact.potential += self.kr * (tau - self.critical) * wetted * dt;
        }
    }
}
fn dry(base: Base, volume: f64, slot: f64, params: &[f64]) {
    let [
        critical,
        width,
        spacing,
        kr,
        rill,
        cover,
        height,
        max_height,
        live,
        upper,
        lower,
        first,
        rest,
    ] = params.try_into().unwrap();
    let law = Law {
        critical,
        spacing,
        kr,
        rill,
        width,
        friction: erosion_rill_friction(cover, height, max_height, live).unwrap(),
        slopes: [upper, lower],
        roots: [first, rest],
    };
    for (i, q) in law.roots.iter().copied().enumerate() {
        assert!(law.shear(q, i) <= critical && law.shear(q.next_up(), i) > critical);
    }
    let mut file = BufWriter::new(std::fs::File::create_new("dry.csv").unwrap());
    writeln!(file,"fixture,n,c,section,step_s,steps,water_error,kernel_error,closure,exact_m2_s,pred_m2_s,actual_m2_s,exact_kg,pred_kg,actual_kg,exact_m3,pred_m3,actual_m3,actual_exact_l1,pred_exact_l1,pred_actual_l1,pred_early_m3,actual_early_m3,pred_lower_m3,actual_lower_m3,pred_upper_m3,actual_upper_m3,pred_peak_m3_s,actual_peak_m3_s").unwrap();
    for (name, divisor) in [("loaded", 8.), ("quarter", 4.), ("long", 1.)] {
        for n in [20, 40, 80, 160, 320, 640] {
            for c in [0.375, 0.75] {
                rectangle(&mut file, base, &law, volume, slot / divisor, name, n, c);
            }
        }
    }
    file.flush().unwrap();
}

fn rectangle(
    file: &mut impl Write,
    base: Base,
    law: &Law,
    volume: f64,
    duration: f64,
    name: &str,
    n: usize,
    c: f64,
) {
    let dx = f64::from(base.plane.length) / n as f64;
    let rate = volume / duration;
    let velocity = (f64::from(base.plane.alpha).powi(2) * rate
        / (base.area / f64::from(base.plane.length)))
    .cbrt();
    let nominal = c * dx / (1.5 * velocity);
    let area = base.area / n as f64;
    let factor = n / 20;
    let mut wave = Wave::new(n);
    let mut work = Workspace::new(vec![0.; n]);
    let mut contacts = [[Contact::default(); 3]; 20];
    let mut history = Vec::new();
    let mut now = 0.;
    let mut tick = 1;
    let mut sent = 0.;
    let mut outlet = 0.;
    let mut balance = 0_f64;
    const STOP: f64 = 600.;
    while now < STOP {
        let edge = tick as f64 * nominal;
        let mut end = edge.min(STOP);
        if now < duration {
            end = end.min(duration);
        }
        if end == edge {
            tick += 1;
        }
        let dt = end - now;
        let input = volume * (end.min(duration) / duration) - sent;
        assert!(input >= 0. && dt > 0.);
        sent += input;
        let flux = wave.advance_observed(
            base.plane,
            dt,
            0.,
            true,
            &mut work,
            |_, _, s, strips, _, _| {
                assert_eq!(dt, s);
                let mut samples = [0.; 20];
                for (i, w) in strips.iter().enumerate() {
                    assert!(w.out >= 0. && (w.out < w.mobile || w.mobile == 0. && w.out == 0.));
                    let k = i / factor;
                    let amount = w.out * area;
                    law.record(
                        &mut contacts[k][2],
                        usize::from(k > 0),
                        amount / dt,
                        area,
                        dt,
                    );
                    if (i + 1) % factor == 0 {
                        samples[k] = amount;
                    }
                }
                history.push((now, end, samples));
            },
        );
        assert_eq!(
            flux.entry + flux.excess + flux.reinfiltration + flux.capture,
            0.
        );
        wave.accept(input, base.area);
        outlet += flux.runoff * base.area;
        let total = outlet + wave.mean().mobile_m * base.area;
        balance = balance.max((sent - total).abs() / sent.max(total));
        now = end;
    }
    assert!(balance <= 1e-7 && sent == volume);
    let mut kernel = 0_f64;
    for j in 1..=n {
        let k = (j - 1) / factor;
        let zone = usize::from(k > 0);
        let station = j % factor == 0;
        let face = Face::new(j as f64 * dx, velocity, duration);
        let weights = delay(j, c);
        let mean = j as f64 / c;
        let var = mean * (1. - c) / c;
        let mut shifts = Vec::new();
        let (mut mass, mut m1, mut m2) = (0., 0., 0.);
        for (i, w) in weights.into_iter().enumerate() {
            let lag = (j + i) as f64;
            shifts.push(((lag - mean) * nominal, w));
            mass += w;
            m1 += w * lag;
            m2 += w * (lag - mean).powi(2);
        }
        kernel = kernel
            .max((mass - 1.).abs())
            .max((m1 / mean - 1.).abs())
            .max((m2 / var - 1.).abs());
        // Independent harmonic check including phase and the first possible lag.
        if station {
            for mode in [1., 2., 4.] {
                let theta = TAU * mode / n as f64;
                let omega = c * theta;
                let (mut re, mut im) = (0., 0.);
                for (i, &(_, w)) in shifts.iter().enumerate() {
                    let (sin, cos) = (omega * (i + j) as f64).sin_cos();
                    re += w * cos;
                    im -= w * sin;
                }
                let (x, y) = (omega.cos() - 1. + c, omega.sin());
                let gain = (c / x.hypot(y)).powi(j as i32);
                let (sin, cos) = (-(j as f64) * y.atan2(x)).sin_cos();
                kernel = kernel.max((re - gain * cos).hypot(im - gain * sin));
            }
        }
        assert!(kernel <= 1e-7 && face.front + shifts[0].0 >= 0.);
        // For non-reporting faces stop only when even the latest translated
        // fan is subcritical. Station hydrographs include every interval.
        let latest = shifts.last().unwrap().0;
        let stop = duration + face.b * (rate / law.roots[zone]).cbrt() + latest;
        let mut totals = [0.; 6];
        // A plateau shock arrives exactly on step 1.5j/C for these clocks.
        // Use that identity to resolve ties without comparing rounded speeds.
        let arrival = if face.b <= 2. * duration {
            (1.5 * j as f64 / c) * nominal
        } else {
            face.front
        };
        let mut early = [0.; 2];
        let mut lower = [0.; 2];
        let mut upper = [0.; 2];
        let mut peak = [0_f64; 2];
        for &(start, end, ref samples) in &history {
            if !station && (start >= stop || rate <= law.roots[zone]) {
                break;
            }
            if !station && end <= face.front + shifts[0].0 {
                continue;
            }
            let dt = end - start;
            let exact = (rate * face.seconds(start, end, duration) / area) * area;
            let pred = rate
                * shifts
                    .iter()
                    .map(|&(offset, w)| w * face.seconds(start - offset, end - offset, duration))
                    .sum::<f64>();
            assert!(pred >= 0.);
            law.record(&mut contacts[k][0], zone, exact / dt, area, dt);
            law.record(&mut contacts[k][1], zone, pred / dt, area, dt);
            if station {
                let actual = samples[k];
                for (i, m) in [pred, actual].into_iter().enumerate() {
                    if end < arrival {
                        lower[i] += m;
                    }
                    if start < arrival {
                        upper[i] += m;
                    }
                    if end <= arrival {
                        early[i] += m;
                    }
                    peak[i] = peak[i].max(m / dt);
                }
                for (sum, x) in totals.iter_mut().zip([
                    exact,
                    pred,
                    actual,
                    (actual - exact).abs() / volume,
                    (pred - exact).abs() / volume,
                    (pred - actual).abs() / volume,
                ]) {
                    *sum += x;
                }
            }
        }
        if station {
            assert!(STOP - latest > face.front.max(duration + face.b));
            let tail =
                |shift: f64| rate * face.b.powi(3) / (2. * (STOP - shift - duration).powi(2));
            let remaining: f64 = shifts.iter().map(|&(offset, w)| w * tail(offset)).sum();
            let closure = ((totals[1] + remaining - volume)
                .abs()
                .max((totals[0] + tail(0.) - volume).abs()))
                / volume;
            assert!(closure <= 1e-7);
            write!(
                file,
                "{name},{n},{c},{},{nominal},{},{balance},{kernel},{closure}",
                k + 1,
                history.len()
            )
            .unwrap();
            let [a, b, d] = contacts[k];
            for value in [
                a.above,
                b.above,
                d.above,
                a.potential,
                b.potential,
                d.potential,
            ]
            .into_iter()
            .chain(totals)
            .chain(early)
            .chain(lower)
            .chain(upper)
            .chain(peak)
            {
                write!(file, ",{value}").unwrap();
            }
            writeln!(file).unwrap();
        }
    }
}

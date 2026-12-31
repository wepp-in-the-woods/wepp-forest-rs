include!("loss.rs");
include!("integral.rs");
// Drive a ramp between two spatially uniform discrete D4 solutions.
// Feed the upper plateau exactly its integrated same-bin lateral departure.
fn plateau(law: BinLaw, w: f64, source: f64) -> (f64, f64) {
    let mut side = 0.;
    for _ in 0..f64::MANTISSA_DIGITS {
        side = law.solve(w, source + side / law.dt, law.kh).1;
    }
    let (q, r) = law.solve(w, source + side / law.dt, law.kh);
    assert!(
        (r - side).abs() <= 128. * f64::EPSILON * (w.abs() + source * law.dt + side),
        "w={w} s={source} side={side} next={r}"
    );
    (w + source * law.dt - q, side)
}
fn main() {
    println!("method,steps,kv,vmax,frac,delta,sign,overshoot,inversion,closure,failed");
    for steps in [4, 8, 16, 32, 60, 120] {
        let dt = 1. / steps as f64;
        for (kv, vmax) in [
            (0., 0.),
            (1., 100.),
            (2., 0.2),
            (20., 100.),
            (20., 0.3),
            (1. / 24., 0.001),
        ] {
            let law = BinLaw {
                dt,
                kv,
                kh: 1.,
                vertical: vmax,
                horizontal: 100.,
            };
            for frac in [0., 0.125, 0.25, 0.5, 0.75, 0.875, 1.] {
                let source = 8.;
                for delta in [0.000001, 0.0001, 0.01, 1., 10.] {
                    for sign in [-1., 1.] {
                        let mut levels = [1., 1., 1., 0.75, 0.25, 0., 0., 0.]
                            .map(|d| d * delta - frac * source * dt);
                        if sign > 0. {
                            levels.reverse();
                        }
                        for method in 0..3 {
                            let (start, mut q) = plateau(law, levels[0], source);
                            let (end, _) = plateau(law, *levels.last().unwrap(), source);
                            let mut last = start;
                            let mut error = q;
                            let mut overshoot = 0f64;
                            let mut inversion = 0f64;
                            for (i, &w) in levels.iter().enumerate() {
                                let xs = if i == 0 || i + 1 == levels.len() || method == 0 {
                                    [w; 3]
                                } else {
                                    [levels[i - 1], w, levels[i + 1]]
                                };
                                let (v, s) = if method == 1 {
                                    law.test_flux(xs, source + q / dt, f64::INFINITY, false)
                                } else {
                                    law.integrated(xs, source + q / dt, f64::INFINITY)
                                };
                                let y = w + source * dt + q - v - s;
                                error += w + source * dt - v - y;
                                overshoot =
                                    overshoot.max(start.min(end) - y).max(y - start.max(end));
                                inversion = inversion.max(sign * (last - y));
                                last = y;
                                q = s;
                            }
                            error -= q;
                            let budget = 128. * f64::EPSILON * (delta + source * dt);
                            assert!(error.abs() <= budget);
                            let failed = overshoot.max(inversion) > budget;
                            println!(
                                "{method},{steps},{kv},{vmax},{frac},{delta},{sign},{overshoot},{inversion},{error},{failed}"
                            );
                        }
                    }
                }
            }
        }
    }
}

// One mobile layer on a uniform grade. Depths in mm, lengths in m and time in hours.
include!("../d4/loss.rs");
include!("../d5_integrated/integral.rs");
include!("../d6_face/face.rs");

fn experiment(
    hill: usize,
    length: f64,
    count: usize,
    grade: f64,
    basal: f64,
    steps: usize,
    beta: f64,
    mode: &str,
) {
    let dt = 1. / steps as f64;
    let dx = length / count as f64;
    let kv = 1. / 24.;
    let span = 101.76882 - 4.7118976;
    let u = 3600. * 0.000028 * 0.16 * 1000. / span * grade.atan().sin();
    let kh = u / dx;
    let scale = u / kv;
    let recharge = basal / 2.;
    let w0 = recharge / kv;
    let edge = |x: f64| w0 * (1. - (1. - beta) * (-x / scale).exp());
    let average = |x: f64| {
        w0 * (1. - (1. - beta) * (-x / scale).exp() * (-(-dx / scale).exp_m1()) * scale / dx)
    };
    let exact: Vec<_> = (0..count).map(|i| average(i as f64 * dx)).collect();
    let law = BinLaw {
        kh,
        kv,
        dt,
        vertical: basal,
        horizontal: kh * span,
    };
    let point = |w| Point {
        w,
        area: dx,
        k: kh,
        cap: law.horizontal,
    };
    let mut states = exact.clone();
    let mut max_residual: f64 = 0.;
    let mut flux = 0.;
    let mut leakage = 0.;
    let mut drift = 0.;
    let mut first_leak = 0.;
    let mut previous = 0_f64;
    let mut recent = 0_f64;
    let mut distance = 0_f64;
    let mut start = Vec::new();
    for tick in 0..(48 * 24 * steps) {
        let mut sent = edge(0.) * kh * dt;
        let mut next = states.clone();
        let mut lost = 0.;
        for i in 0..count {
            let input = recharge + sent / dt;
            let w = states[i];
            let (v, h) = if (mode == "exact_first" && i == 0)
                || (mode == "exact_last" && i + 1 == count)
                || mode == "exact_all"
            {
                // Known steady face/mean ratio. A diagnostic substitution only.
                let rate = kh * edge((i + 1) as f64 * dx) / exact[i];
                assert!(rate * dt < 1.);
                law.solve(w, input, rate)
            } else if i + 1 == count || mode == "cascade" || (i == 0 && mode != "reflected") {
                law.solve(w, input, kh)
            } else {
                let left = if i == 0 {
                    2. * edge(0.) - w
                } else {
                    states[i - 1]
                };
                law.face(
                    [point(left), point(w), point(states[i + 1])],
                    input,
                    span - w,
                    Scheme::Flux,
                )
            };
            next[i] = w + (input * dt - v - h);
            assert!(
                next[i] >= 0.
                    && next[i] < span
                    && v >= 0.
                    && h >= 0.
                    && v < basal * dt
                    && h < law.horizontal * dt
            );
            if i == 0 {
                first_leak = v / dt;
            }
            sent = h;
            lost += v;
        }
        let change = next.iter().zip(&states).map(|(x, y)| x - y).sum::<f64>();
        let residual = (edge(0.) * kh * dt + recharge * dt * count as f64 - sent - lost - change)
            .abs()
            / count as f64;
        max_residual = max_residual.max(residual);
        drift = next
            .iter()
            .zip(&states)
            .map(|(x, y)| (x - y).abs())
            .fold(0., f64::max);
        if tick == 47 * 24 * steps {
            start = states.clone();
        }
        if tick >= 47 * 24 * steps {
            recent = recent.max(drift);
            for (x, y) in next.iter().zip(&start) {
                distance = distance.max((x - y).abs());
            }
        } else if tick >= 23 * 24 * steps && tick < 24 * 24 * steps {
            previous = previous.max(drift);
        }
        states = next;
        flux = sent * dx / dt;
        leakage = lost / dt / count as f64;
    }
    let exact_out = u * edge(length);
    let exact_leak = recharge + (edge(0.) * u - exact_out) / length;
    let err = states
        .iter()
        .zip(&exact)
        .map(|(x, y)| (x - y).abs())
        .sum::<f64>()
        / count as f64;
    let first = exact[0] * kv;
    let band = count / if hill == 381 { 5 } else { 6 };
    let band_mean = |x: &[f64]| x[..band].iter().sum::<f64>() * kv / band as f64;
    let crest_exact = band_mean(&exact);
    let crest = band_mean(&states);
    if mode == "flux" || mode == "cascade" || mode == "exact_last" {
        let expected = (recharge + edge(0.) * kh) / (kv + kh);
        assert!((states[0] - expected).abs() < 1e-10);
    }
    assert!(max_residual < 1e-12);
    if mode == "exact_all" || beta == 1. {
        assert!(err < 1e-10 && (flux - exact_out).abs() < 1e-10);
    }
    println!(
        "{hill},{mode},{beta},{steps},{count},{dx},{scale},{recharge},{first},{first_leak},{exact_leak},{leakage},{exact_out},{flux},{err},{drift},{max_residual},{previous},{recent},{distance},{crest_exact},{crest}"
    );
}
fn main() {
    println!(
        "hill,mode,inlet,steps,columns,dx_m,scale_m,recharge,first_exact,first_mean,basal_exact,basal_mean,toe_exact,toe,l1_mm,drift_mm,residual_mm,day24_step_mm,day48_step_mm,day48_excursion_mm,crest_exact,crest"
    );
    for (hill, length, n, grade, k) in [
        (381, 5., 5, 0.039525002, 0.000000035277075),
        (681, 5.5, 6, 0.185, 0.0000000035277707),
    ] {
        for factor in [1, 2, 4, 8, 16] {
            for steps in [8, 16] {
                for beta in [0., 0.5, 1.] {
                    for mode in [
                        "cascade",
                        "flux",
                        "reflected",
                        "exact_first",
                        "exact_last",
                        "exact_all",
                    ] {
                        experiment(
                            hill,
                            length,
                            n * factor,
                            grade,
                            3600000. * k,
                            steps,
                            beta,
                            mode,
                        );
                    }
                }
            }
        }
    }
}

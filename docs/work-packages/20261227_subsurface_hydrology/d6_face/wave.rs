include!("../d4/loss.rs");
include!("../d5_integrated/integral.rs");
include!("face.rs");
use Scheme::*;

fn update(p: [Point; 3], dt: f64, rate: f64, vertical: f64, method: Scheme) -> (f64, f64, f64) {
    let c = p[1];
    let law = BinLaw {
        dt,
        kh: c.k,
        kv: vertical,
        vertical: 100.,
        horizontal: c.cap,
    };
    let (v, h) = law.face(p, rate / c.area, f64::INFINITY, method);
    let end = c.w + (rate / c.area * dt - v - h);
    (end, v * c.area, h * c.area)
}

fn steady(method: Scheme) {
    for (case, k, area, q, kv) in [
        ("side_thread", [1., 2., 4.], [1.; 3], [4.; 3], 0.),
        ("vary_area", [0.5, 1., 2.], [1., 2., 3.], [4.; 3], 0.),
        ("leakage", [1., 2., 4.], [1.; 3], [5., 4., 3.], 0.5),
        ("steady_recharge", [1., 2., 4.], [1.; 3], [3., 4., 5.], 0.),
        ("cap", [1., 2., 4.], [1.; 3], [4.; 3], 0.),
    ] {
        let p = std::array::from_fn(|j| Point {
            area: area[j],
            k: k[j],
            w: q[j] / area[j] / k[j] + if j == 1 && case == "cap" { 0.5 } else { 0. },
            cap: if case == "cap" { 4. } else { 100. },
        });
        let (end, v, h) = update(p, 0.125, q[1] + kv * p[1].w * p[1].area, kv, method);
        println!(
            "steady,{case},{method:?},1,8,{},{},{end},{v},{h}",
            p[1].w,
            (end - p[1].w).abs()
        );
    }
}

// Independent exact cell integrals for q_t + q_tau = 0 in travel time tau.
// A unit-width strip. Each cell has travel time 1/k and length dx.
fn avg(a: f64, b: f64, period: f64) -> f64 {
    let omega = std::f64::consts::TAU / period;
    2. + ((omega * a).cos() - (omega * b).cos()) / (omega * (b - a))
}
fn wave(method: Scheme, case: &str, n: usize, steps: usize) {
    let dx = 32. / n as f64;
    let period = if case == "resolved" { 32. } else { 8. };
    let dt = 1. / steps as f64;
    let mut tau = vec![0.];
    let mut line = Vec::new();
    for i in 0..n {
        let x = (i as f64 + 0.5) * dx;
        let speed = match case {
            "rise" => 0.5 + x / 32.,
            "fall" => 1.5 - x / 32.,
            "jump" | "resolved" => {
                if x < 16. {
                    1.5
                } else {
                    0.25
                }
            }
            "uniform" => 1.,
            _ => unreachable!(),
        };
        let k = speed / dx;
        let a = tau[i];
        let b = a + 1. / k;
        line.push(Point {
            w: avg(-b, -a, period) / speed,
            k,
            area: dx,
            cap: 100. / dx,
        });
        tau.push(b);
    }
    let mut budget = 0.;
    let mut max_out = 0_f64;
    for step in 0..16 * steps {
        let t = step as f64 * dt;
        let mut incoming = avg(t, t + dt, period) * dt;
        budget += incoming;
        let mut last = line[0];
        for i in 0..n {
            let c = line[i];
            let r = line[(i + 1).min(n - 1)];
            let chosen = if method == Exact && (last.k != c.k || r.k != c.k || c.k * dt > 0.5) {
                Cascade
            } else {
                method
            };
            let (end, _, side) = update([last, c, r], dt, incoming / dt, 0., chosen);
            budget += (c.w - end) * dx;
            last = c;
            line[i].w = end;
            incoming = side;
            max_out = max_out.max((end * dx * c.k - 2.).abs() - 1.);
        }
        budget -= incoming;
    }
    let mut err = 0.;
    for (i, c) in line.iter().enumerate() {
        err += (c.q() - avg(16. - tau[i + 1], 16. - tau[i], period)).abs() / c.k;
    }
    let scale = (n * 16 * steps) as f64 * f64::EPSILON;
    assert!(budget.abs() < scale * 32.);
    println!(
        "wave,{case},{method:?},{dx},{steps},{},{},{max_out},{budget},0",
        tau[n],
        err / tau[n]
    );
}

// Pure lateral flow must preserve an ordered discharge ramp between plateaus.
// Independently vary all five travel times. Include one very fast cell.
fn ramps(method: Scheme) {
    let mut failures = 0;
    let mut worst = 0_f64;
    let mut cases = 0;
    let speeds = [0.01, 0.125, 0.45, 0.5, 0.625, 0.875, 1., 1.5];
    let mut culprit = (0, 0.);
    for mut code in 0..8usize.pow(5) {
        let id = code;
        let ks: [f64; 5] = std::array::from_fn(|_| {
            let v = speeds[code % 8];
            code /= 8;
            v
        });
        for dir in [-1., 1.] {
            cases += 1;
            let mut q = 2. - dir;
            let mut prev = q;
            let p: [Point; 5] = std::array::from_fn(|j| Point {
                area: 1.,
                cap: 100.,
                k: ks[j],
                w: (2. + dir * [-1., -0.75, 0., 0.75, 1.][j]) / ks[j],
            });
            let mut bad = 0_f64;
            for j in 0usize..5 {
                let x = [p[j.saturating_sub(1usize)], p[j], p[(j + 1).min(4)]];
                let (y, _, side) = update(x, 1., q, 0., method);
                let flow = y * ks[j];
                bad = bad.max(dir * (prev - flow)).max((flow - 2.).abs() - 1.);
                prev = flow;
                q = side;
            }
            if bad > worst {
                worst = bad;
                culprit = (id, dir);
            }
            if bad > 128. * f64::EPSILON * 3. {
                failures += 1;
            }
        }
    }
    println!(
        "ramp,ordered,{method:?},1,1,{cases},{worst},{failures},{},{}",
        culprit.0, culprit.1
    );
}

// Leaky analytical steady throughflow. In travel time dQ/dtau = -kv Q.
// Opening cell water is the exact integral of Q across the cell.
fn leaky(method: Scheme, n: usize, kv: f64) {
    let dx = 32. / n as f64;
    let mut tau = 0_f64;
    let mut line = Vec::new();
    let mut exact = Vec::new();
    let mut tail = 0.;
    for i in 0..n {
        let k = (0.5 + (i as f64 + 0.5) / n as f64) / dx;
        tail = 4. * (-kv * (tau + 1. / k)).exp();
        let w = (4. * (-kv * tau).exp() - tail) / (dx * kv);
        line.push(Point {
            w,
            k,
            area: dx,
            cap: 100. / dx,
        });
        exact.push(w);
        tau += 1. / k;
    }
    let dt = 0.125;
    let mut out = 0.;
    for _ in 0..8 * 64 {
        let mut q = 4.;
        let mut last = line[0];
        for i in 0..n {
            let c = line[i];
            let (end, _, side) = update([last, c, line[(i + 1).min(n - 1)]], dt, q, kv, method);
            last = c;
            line[i].w = end;
            q = side / dt;
        }
        out = q;
    }
    let drift = line
        .iter()
        .zip(exact)
        .map(|(p, w)| (p.w - w).abs())
        .sum::<f64>()
        / n as f64;
    println!(
        "leak,kv{kv},{method:?},{dx},8,{tau},{drift},{out},{tail},{}",
        out - tail
    );
}
fn main() {
    transitions();
    println!("test,case,method,dx,steps,scale,error,diagnostic,a,b");
    for m in [Cascade, Raw, Flux, Balanced] {
        steady(m);
        if m != Raw {
            ramps(m);
            for n in [16, 32, 64, 128] {
                for kv in [0.05, 0.2] {
                    leaky(m, n, kv);
                }
            }
        }
    }
    for m in [Cascade, Exact, Raw, Flux, Balanced] {
        for case in ["uniform", "rise", "fall", "jump", "resolved"] {
            for n in [16, 32, 64, 128] {
                wave(m, case, n, 8);
            }
            wave(m, case, 64, 32);
        }
    }
}

// Check coefficient continuity at both correction budget transitions.
// Use a steep enough ramp to exercise the limiter at Courant one.
fn transitions() {
    let trial = |v: f64| {
        let k = 8. * v;
        let p = [0.01, 2., 8.].map(|q| Point {
            area: 1.,
            w: q / k,
            k,
            cap: 100.,
        });
        let (_, _, q) = update(p, 0.125, 0.01, 0., Flux);
        let (_, _, base) = update(p, 0.125, 0.01, 0., Cascade);
        if v >= 1. {
            assert_eq!(q, base);
        }
        q
    };
    for x in [0.5_f64, 1.] {
        let q = trial(x);
        for v in [x.next_down(), x.next_up()] {
            assert!((trial(v) - q).abs() <= 128. * f64::EPSILON * q);
        }
    }
    for idx in 0..3 {
        let mut p = [1., 2., 3.].map(|w| Point {
            area: 1.,
            w,
            k: 1.,
            cap: 4.,
        });
        p[idx].k = 0.;
        assert_eq!(
            update(p, 0.125, 1., 1., Cascade),
            update(p, 0.125, 1., 1., Flux)
        );
    }
}

include!("../d4/loss.rs");
include!("face.rs");
use std::f64::consts::PI;
use std::{io::Write, time::Instant};
fn smooth(x: f64) -> f64 {
    let r = (x - 10.).clamp(0., 20.);
    r / 2. - 5. * (PI * r / 10.).sin() / PI
}
fn avg(f: impl Fn(f64) -> f64, x: f64, dx: f64) -> f64 {
    (f(x + dx) - f(x)) / dx
}
fn shock(x: f64, t: f64) -> f64 {
    // A left state of 1 fills a -0.5 deficit ahead. A trailing zero
    // propagates at unit speed until the two fronts collide.
    let a = (t - 20.).max(0.);
    let b = 20. + t / 1.5;
    (x - a).max(0.) - 1.5 * (x - b).max(0.)
}
fn reference(n: usize) -> Vec<f64> {
    // Independent explicit upwind (Godunov for this monotone flux).
    let mut u = vec![-0.5f64; n];
    u[..n / 4].fill(1.);
    for i in 0..n {
        let mut q = if i < n / 2 { 1. } else { 0. };
        for y in &mut u {
            let out = (*y).clamp(0., 1.);
            *y += 0.5 * (q - out);
            q = out;
        }
    }
    u
}
fn norm(a: &[f64], b: &[f64], dx: f64) -> f64 {
    a.iter().zip(b).map(|(x, y)| (x - y).abs()).sum::<f64>() * dx
}
fn group(s: &[f64], n: usize) -> Vec<f64> {
    let k = s.len() / n;
    s.chunks_exact(k)
        .map(|y| y.iter().sum::<f64>() / k as f64)
        .collect()
}
fn run(n: usize, steps: usize, method: usize, kind: &str, rf: &[f64], out: &mut impl Write) {
    let dx = 80. / n as f64;
    let dt = 1. / steps as f64;
    let shape = |t: f64| {
        (0..n)
            .map(|i| {
                avg(
                    |x| match kind {
                        "smooth" => smooth(x - t),
                        "shock" => shock(x, t),
                        "constant" => 0.5 * x,
                        _ => 0.,
                    },
                    i as f64 * dx,
                    dx,
                )
            })
            .collect::<Vec<_>>()
    };
    let pulse = kind == "pulse";
    let mut w = shape(0.);
    let mut next = w.clone();
    let init = w.iter().sum::<f64>() * dx;
    let mut sum = 0.;
    let mut moment = 0.;
    let mut second = 0.;
    let mut early = 0.;
    let mut stored = 0.;
    let mut peak: f64 = 0.;
    let mut l1 = 0.;
    let mut error = 0f64;
    let mut balance = 0f64;
    let mut lower = 0f64;
    let mut upper = 0f64;
    let mut variation = 0f64;
    let mut at81 = 0.;
    let mut input = 0.;
    let start = Instant::now();
    let hours = if pulse { 320 } else { 40 };
    let mut flux = 0.;
    let mut worst = 0f64;
    let mut cumulative = 0f64;
    let mut ring = 0f64;
    for t in 0..hours * steps {
        let feed = match kind {
            "constant" => 0.5,
            "shock" if t < 20 * steps => 1.,
            "pulse" if t < steps => 1.,
            _ => 0.,
        };
        input += feed * dt;
        let mut incoming = feed * dt;
        let mut stock = 0.;
        let mut prior = feed;
        let mut tv = 0.;
        for (i, &x) in w.iter().enumerate() {
            let kh = if method == 1 && i > 0 && i + 1 < n {
                face(w[i - 1], x, w[i + 1], 1., 1. / dx)
            } else {
                1. / dx
            };
            let q = dx * losses(x, incoming / dt / dx, dt, 0., kh, 0., 1. / dx).1;
            let y = x + (incoming - q) / dx;
            if y < lower || y > upper {
                lower = lower.min(y);
                upper = upper.max(y);
            }
            stock += y;
            tv += (y - prior).abs();
            prior = y;
            worst = worst.max(((y - x) * dx - incoming + q).abs());
            next[i] = y;
            incoming = q;
        }
        variation = variation.max(tv);
        std::mem::swap(&mut w, &mut next);
        let time = (t as f64 + 0.5) * dt;
        let q = incoming;
        sum += q;
        if pulse {
            let exact = if (80 * steps..81 * steps).contains(&t) {
                dt
            } else {
                0.
            };
            l1 += (q - exact).abs();
            cumulative = cumulative.max((sum - ((t + 1) as f64 * dt - 80.).clamp(0., 1.)).abs());
            moment += (time - 80.5) * q;
            second += ((time - 80.5).powi(2) + dt * dt / 12.) * q;
            peak = peak.max(q / dt);
            flux += q;
            if (t + 1) % steps == 0 {
                if steps == 8 && n <= 320 && t < 130 * steps {
                    writeln!(out, "{method},{dx},{},{flux},{sum}", t / steps).unwrap();
                }
                flux = 0.;
            }
            if t + 1 == 80 * steps {
                early = sum;
                stored = stock * dx;
            }
            if t + 1 == 81 * steps {
                at81 = sum;
            }
        }
        balance = balance.max((init + input - stock * dx - sum).abs());
        if kind == "constant" {
            ring = ring.max(w.iter().map(|x| (x - 0.5).abs()).fold(0f64, f64::max));
        }
    }
    let elapsed = start.elapsed().as_secs_f64();
    if !pulse {
        l1 = norm(&w, &shape(40.), dx);
    }
    if kind == "shock" {
        error = norm(&w, &group(rf, n), dx);
    }
    let mean = if pulse { 80.5 + moment / sum } else { 0. };
    let var = if pulse {
        second / sum - (moment / sum).powi(2)
    } else {
        0.
    };
    let eps = (hours * steps + n) as f64 * f64::EPSILON;
    assert!(balance < eps * 80. && worst < eps * dx);
    assert!(lower >= if kind == "shock" { -0.5 - eps } else { -eps });
    assert!(upper <= 1. + eps && ring <= eps);
    println!(
        "{kind},{method},{dx},{steps},{l1},{error},{peak},{mean},{var},{early},{at81},{stored},{sum},{cumulative},{lower},{upper},{variation},{worst},{balance},{elapsed}"
    );
}
fn main() {
    let dir = std::env::args().nth(1).unwrap();
    let file = |name: &str| {
        std::io::BufWriter::new(std::fs::File::create(format!("{dir}/{name}.csv")).unwrap())
    };
    let mut rf = file("reference");
    writeln!(rf, "cells,dx,dt,error,increment").unwrap();
    let mut high = vec![];
    for n in [640, 1280, 2560, 5120, 10240, 20480] {
        let fine = reference(n);
        let dx = 80. / n as f64;
        let exact: Vec<_> = (0..n)
            .map(|i| avg(|x| shock(x, 40.), i as f64 * dx, dx))
            .collect();
        let change = if high.is_empty() {
            f64::NAN
        } else {
            norm(&group(&fine, n / 2), &high, 2. * dx)
        };
        writeln!(
            rf,
            "{n},{dx},{},{},{change}",
            dx / 2.,
            norm(&fine, &exact, dx)
        )
        .unwrap();
        high = fine;
    }
    let mut out = file("shape");
    writeln!(out, "method,dx,hour,outlet,cumulative").unwrap();
    println!(
        "case,limited,dx,steps,L1,ref_L1,peak,mean,variance,early,at81,stored,total,max_cdf,min,max,tv,cell_error,plane_error,seconds"
    );
    for n in [20, 40, 80, 160, 320, 640] {
        for steps in [4, 8, 16, 32, 60, 120] {
            if steps * 40 < n {
                continue;
            }
            for method in 0..2 {
                for kind in ["constant", "smooth", "shock", "pulse"] {
                    run(n, steps, method, kind, &high, &mut out);
                }
            }
        }
    }
}

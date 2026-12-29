// Standalone numerical checks on the isolated transport kernel.
mod valley;
use valley::{Day, Law, sweep};
fn close(x: f64, y: f64) {
    assert!((x - y).abs() < 2e-11 * (1. + y.abs()), "{x} vs {y}");
}
fn main() {
    // Constant upstream supply at equilibrium, including a store at capacity.
    for n in [1, 24, 96] {
        for s in [0., 10., 100.] {
            let a = Law::new(100., 20., 0.7, 0.25, None, n);
            let (w, q, p) = a.advance(s, s * a.decay);
            close(w, s);
            close(q, s * a.decay);
            close(p, 0.);
        }
    }
    // k=1, S(0)=0, input=2 and C=1. First fill at ln(2) days.
    let a = Law::new(1., 2., 1., 0.5, None, 1);
    let (w, q, p) = a.advance(0., 2.);
    close(w, 1.);
    close(q, 2_f64.ln());
    close(p, 1. - 2_f64.ln());
    for i in [0., 1., 2., 10., 100.] {
        for start in [0., 0.5, 1.] {
            let (w, q, p) = a.advance(start, i);
            close(start + i, w + q + p);
            assert!((0.0..=1.).contains(&w) && q >= 0. && p >= 0.);
        }
    }
    // Tributaries merge into a shallow, restrictive terminal valley store.
    let laws = [
        Law::new(10., 30., 0.8, 2., Some(2), 24),
        Law::new(10., 30., 0.8, 2., Some(2), 24),
        Law::new(1., 30., 0.8, 0.1, None, 24),
    ];
    let mut d = [Day::default(); 3];
    d[0].water = 10.;
    d[1].water = 10.;
    sweep(&laws, &mut d, 24);
    close(d[0].outgoing + d[1].outgoing, d[2].incoming);
    assert!(d[2].overflow > 0. && d[2].mouth > 0.);
    close(
        20.,
        d.iter()
            .map(|x| x.water + x.deep + x.spring + x.overflow + x.mouth)
            .sum(),
    );
    for x in d {
        close(x.deep * 4., x.spring);
    }
    // Pulse at upstream boundary of a uniform 1 km valley. Speed 100 m/d,
    // local e-folding time 30 d. Exact well-mixed cascade has Erlang exits.
    println!("reaches,steps,exit_fraction,exact_mixed,mean_day,sd_day,plug_fraction");
    for n in [1, 2, 5, 10, 20, 40, 80] {
        for steps in [24, 96] {
            let k = n as f64 / 10.;
            let laws: Vec<_> = (0..n)
                .map(|i| {
                    Law::new(
                        100. / n as f64,
                        30.,
                        1.,
                        k,
                        (i + 1 < n).then_some(i + 1),
                        steps,
                    )
                })
                .collect();
            let mut d = vec![Day::default(); n];
            d[0].water = 1.;
            let (mut exit, mut t, mut t2, mut spring) = (0., 0., 0., 0.);
            for day in 0..300 {
                sweep(&laws, &mut d, steps);
                let y = d[n - 1].mouth;
                if day == 0 {
                    assert!(y > 0.);
                }
                let time = day as f64 + 0.5;
                exit += y;
                t += y * time;
                t2 += y * time * time;
                for x in &mut d {
                    spring += x.spring;
                    assert_eq!(x.overflow, 0.);
                    let w = x.water;
                    *x = Day::default();
                    x.water = w;
                }
                if d.iter().map(|x| x.water).sum::<f64>() < 1e-15 {
                    break;
                }
            }
            close(exit + spring, 1.);
            let exact = (k / (k + 1. / 30.)).powi(n as i32);
            close(exit, exact);
            println!(
                "{n},{steps},{exit:.10},{exact:.10},{:.6},{:.6},{:.10}",
                t / exit,
                (t2 / exit - (t / exit).powi(2)).sqrt(),
                (-1_f64 / 3.).exp()
            );
        }
    }
}

mod loss;
use loss::losses;
use std::hint::black_box;
use std::time::Instant;
type State = [f64; 7];
// Two cells. Upper drainable capacity 30, lower 20. Change conductivities
// at hour boundaries. All depths mm, constants in h^-1 and mm/h.
fn run(n: usize, case: usize, method: usize) -> State {
    let dt = 1. / n as f64;
    let mut y = [20., if case == 2 { 19. } else { 0. }, 0., 0., 0., 0., 0.];
    for hour in 0..6 {
        let rain = if hour >= 3 {
            0.
        } else {
            [8., 10., 16., 10.][case]
        };
        let (v, h, k, l, bed) = match case {
            2 => {
                if hour < 2 {
                    (20., 5., 1. / 24., 0.1, 0.3)
                } else {
                    (12., 8., 1. / 24., 0.3, 0.6)
                }
            }
            3 => (10., 3., 0., 0., 0.),
            _ => (2.5, 3., 0., 0., 0.),
        };
        for _ in 0..n {
            let [mut up, mut low, ..] = y;
            let room = ((20. - low) / dt + (low * k).min(bed) + l * low.min(20.)).max(0.);
            let mut input = rain;
            if method == 3 {
                up += rain * dt;
                input = 0.;
            }
            if method == 4 {
                input = 0.;
            }
            let (q, r) = match method {
                1 => {
                    let q = losses(up, rain, dt, v / 30., 0., v.min(room), 0.).0;
                    let r = losses(up + rain * dt - q, 0., dt, 0., h / 30., 0., h).1;
                    (q, r)
                }
                2 => {
                    let r = losses(up, rain, dt, 0., h / 30., 0., h).1;
                    let q = losses(up + rain * dt - r, 0., dt, v / 30., 0., v.min(room), 0.).0;
                    (q, r)
                }
                _ => losses(up, input, dt, v / 30., h / 30., v.min(room), h),
            };
            if method == 5 {
                low += q;
            }
            let (b, s) = losses(
                low,
                if method >= 5 { 0. } else { q / dt },
                dt,
                k,
                l,
                bed,
                20. * l,
            );
            y[0] += rain * dt - q - r;
            y[1] += q - b - s;
            y[2] += q;
            y[3] += r;
            y[4] += b;
            y[5] += s;
            y[6] += (y[0] - 30.).max(0.);
            y[0] = y[0].min(30.);
        }
    }
    y
}
fn main() {
    for (w, i, t, k, l) in [
        (0., 4., 1., 0., 0.),
        (0., 2., 1e-12, 0.25, 0.75),
        (1., 0., 1e-12, 1., 0.),
        (10., 0., 1., 0., 2.),
        (10., 0., 1., 800., 200.),
        (-1., 3., 1., 1., 2.),
        (20., 6., 1., 0.3, 0.6),
        (0., 0., 1., 1., 0.),
    ] {
        let (v, h) = losses(w, i, t, k, l, 1e6, 1e6);
        println!("linear,{w},{i},{t},{k},{l},{v},{h}");
    }
    for c in 0..4 {
        for m in 0..7 {
            for n in [1, 2, 4, 8, 12, 16, 24, 30, 60, 120, 240, 480, 960, 1920] {
                let start = Instant::now();
                let count = 1 + 5000 / n;
                for _ in 0..count {
                    black_box(run(black_box(n), c, m));
                }
                let ns = start.elapsed().as_nanos() / count as u128;
                let [a, b, q, r, v, h, o] = run(n, c, m);
                println!("trial,{c},{m},{n},{a},{b},{q},{r},{v},{h},{o},{ns}");
            }
        }
    }
}

include!("loss.rs");
include!("integral.rs");
include!("timing.rs");

fn main() {
    println!("forcing,steps,split,donor,receiver,vertical,toe,closure");
    for (name, initial, supply) in [("wetting", -0.5, 8.), ("recession", 4., 0.)] {
        for steps in [4, 8, 16, 32, 60, 120, 240, 480] {
            for split in [false, true] {
                let dt = 1. / steps as f64;
                let law = BinLaw {
                    dt,
                    kv: 1.,
                    kh: 1.,
                    vertical: 100.,
                    horizontal: 100.,
                };
                let (mut w, mut y, mut down, mut toe) = (initial, 0., 0., 0.);
                for _ in 0..steps {
                    let single = |x, source| {
                        let (v, s) = law.integrated([x; 3], source, 100.);
                        (v, [s, 0.])
                    };
                    let (v, f) = if split {
                        law.halves([w; 3], supply, [0.; 2])
                    } else {
                        single(w, supply)
                    };
                    let (u, g) = if split {
                        law.halves([y; 3], 0., f)
                    } else {
                        single(y, f[0] / dt)
                    };
                    w += supply * dt - v - f[0] - f[1];
                    y += f[0] + f[1] - u - g[0] - g[1];
                    down += u + v;
                    toe += g[0] + g[1];
                }
                let err = initial + supply - w - y - toe - down;
                assert!(err.abs() < (steps + 4) as f64 * 8. * f64::EPSILON);
                println!("{name},{steps},{split},{w},{y},{down},{toe},{err}");
            }
        }
    }
}

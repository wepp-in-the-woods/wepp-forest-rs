// A donor begins 0.5 mm below threshold. Its neighbour starts at threshold.
// Both have two active outlets of 1/h once positive. No cap binds.
include!("loss.rs");
include!("integral.rs");
fn main() {
    println!("steps,donor,receiver,toe,closure");
    for steps in [4, 8, 16, 32, 60, 120, 240, 480, 960, 1920] {
        let dt = 1. / steps as f64;
        let law = BinLaw {
            dt,
            kv: 1.,
            kh: 1.,
            vertical: 100.,
            horizontal: 100.,
        };
        let (mut x, mut y, mut vertical, mut toe) = (-0.5, 0., 0., 0.);
        for _ in 0..steps {
            let (q, r) = law.integrated([x; 3], 8., 100.);
            let (a, b) = law.integrated([y; 3], r / dt, 100.);
            x += 8. * dt - q - r;
            y += r - a - b;
            vertical += q + a;
            toe += b;
        }
        let err = 7.5 - x - y - vertical - toe;
        assert!(err.abs() < 8. * (steps + 4) as f64 * f64::EPSILON);
        println!("{steps},{x},{y},{toe},{err}");
    }
}

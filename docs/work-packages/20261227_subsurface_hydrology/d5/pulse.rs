include!("link.rs");
include!("../d4/loss.rs");

fn widths(bottom: f64) -> Bin {
    let mut result = [0.; 10];
    result[0] = 100.;
    result[1] = 100.;
    for (i, t) in result.iter_mut().enumerate().skip(2) {
        *t = (bottom - 200. * (i - 1) as f64).clamp(0., 200.);
    }
    result
}

fn remap() {
    let mut src = [0.; 10];
    // Two 1 mm draws over 200 m2. True surface supply 2 mm over 100 m2.
    src[2] = 0.2;
    src[8] = 0.2;
    for z in [400., 970., 1600., 1800.] {
        let dst = widths(z);
        let mut a = credit(src, &overlap(widths(1600.), dst), 100.);
        let last = dst.iter().rposition(|x| *x > 0.).unwrap();
        a[0] += 0.001;
        a[1] += 0.001;
        let mut expected = [0.; 10];
        expected[0] = 0.001;
        expected[1] = 0.001;
        expected[2] = 0.002;
        expected[last.min(8)] += 0.002;
        assert_eq!(a, expected);
        assert!((a.iter().sum::<f64>() - 0.006).abs() < f64::EPSILON);
        // Mixed receipt would have credited the first two layers 3 mm each.
        let top = (src.iter().sum::<f64>() / 100. + 0.002) / 2.;
        assert_eq!(top, 0.003);
        eprintln!("{z},{top},{a:?}");
    }
    // A contact at 330 mm on the Cedar source. At the Blackwood 581
    // transition split the 400-600 donor over 80 + 100 + 20 mm missing.
    for (dst, layer, expected) in [
        (
            [100., 100., 130., 70., 0., 0., 0., 0., 0., 0.],
            2,
            [0., 0., 0.65, 0.35, 0., 0., 0., 0., 0., 0.],
        ),
        (
            [100., 100., 200., 80., 100., 0., 0., 0., 0., 0.],
            3,
            [0., 0., 0., 0.4, 0.6, 0., 0., 0., 0., 0.],
        ),
    ] {
        let mut v = [0.; 10];
        v[layer] = 0.4;
        let map = overlap(widths(1600.), dst);
        assert_eq!(map[layer], expected);
        for area in [20., 100., 640.] {
            let receipt = credit(v, &map, area);
            assert!((area * receipt.iter().sum::<f64>() - 0.4).abs() < f64::EPSILON);
        }
    }
}

fn main() {
    remap();
    println!(
        "dx,steps,volume,mean_h,variance_h2,at_80h,stored_80h,first_bin,worst_link,worst_balance"
    );
    for n in [20, 40, 80, 160] {
        for steps in [1, 4, 8, 16, 60, 120] {
            let dx = 80. / n as f64;
            let dt = 1. / steps as f64;
            let mut w = vec![0.; n];
            let (mut volume, mut moment, mut second, mut at, mut stored, mut first) =
                (0., 0., 0., 0., 0., 0.);
            let mut worst = 0_f64;
            let mut link = 0_f64;
            for t in 0..320 * steps {
                let mut arrival = if t < steps { dt } else { 0. };
                for cell in &mut w {
                    // Volumes with a constant area, k = c/dx, c = 1 m/h.
                    let q = losses(*cell, arrival / dt, dt, 0., 1. / dx, 0., 1.).1;
                    let before = *cell;
                    *cell += arrival - q;
                    link = link.max((before + arrival - q - *cell).abs());
                    assert!(*cell >= 0.);
                    arrival = q;
                }
                let time = (t as f64 + 0.5) * dt;
                if t == 0 {
                    first = arrival;
                }
                volume += arrival;
                moment += arrival * time;
                second += arrival * time * time;
                let transient = w.iter().sum::<f64>();
                if t + 1 == 80 * steps {
                    at = volume;
                    stored = transient;
                }
                worst = worst.max((((t + 1) as f64 * dt).min(1.) - volume - transient).abs());
            }
            // Integrate moments assuming constant discharge in each bin.
            let mean = moment / volume;
            let variance = second / volume - mean * mean + dt * dt / 12.;
            assert!(worst < (320 * steps + n) as f64 * f64::EPSILON);
            assert!((mean - 80.5).abs() < 320. * (320 * steps + n) as f64 * f64::EPSILON);
            println!(
                "{dx},{steps},{volume},{mean},{variance},{at},{stored},{first},{link},{worst}"
            );
        }
    }
}

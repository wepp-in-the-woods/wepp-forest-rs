#[test]
fn costs() {
    use std::hint::black_box;
    let mut w = file("time", "rule,n,repeat,hours,seconds,checksum");
    // Time only soil posts on the three wetting histories. Neither ledger nor I/O here.
    for k in [
        "control", "hourcap", "internal", "head33", "head10", "sec33",
    ] {
        for &n in if k == "internal" {
            &[1][..]
        } else {
            &[1, 16, 64][..]
        } {
            let repeats = if k.starts_with("head") || k == "sec33" {
                if n == 1 { 10 } else { 1 }
            } else {
                if n == 1 { 120 } else { 10 }
            };
            for r in 0..6 {
                let mut seconds = 0.;
                let mut check = 0.;
                for split in [50, 100, 150] {
                    let mut c = make(true, 914, split, 1);
                    let h = curves(&c, k);
                    let initial = c.layers.clone();
                    let start = Instant::now();
                    for _ in 0..repeats {
                        c.layers.clone_from(&initial);
                        for hour in 1..=480 {
                            let (x, fin) = schedule("steady", hour);
                            vertical(&mut c, k, black_box(x), n, &h);
                            let (a, b, _) = drain(&mut c, k, fin, 0.4, 15.);
                            check += a as f64 + b as f64;
                        }
                        black_box(&c);
                    }
                    seconds += start.elapsed().as_secs_f64();
                }
                if r > 0 {
                    writeln!(w, "{k},{n},{r},{},{seconds},{check}", repeats * 1440).unwrap();
                }
            }
        }
    }
}

// Reference advances use a separate frozen snapshot for all neighbor states.
// Vary area, liquid threshold, vertical rates, horizontal and vertical caps.
#[test]
fn sync_variable_faces() {
    for steps in [8, 16, 32, 120] {
        for sealed in [false, true] {
            let dt = 1. / steps as f64;
            let mut cols: [Batch; 9] = std::array::from_fn(|i| {
                let mut c = Batch {
                    n: 1,
                    area: 2. + (i % 3) as f64,
                    ..Batch::default()
                };
                let k = if sealed && i == 4 {
                    0.
                } else {
                    [1., 2., 1.5, 4.1, 5., 8.1, 1.1, 0.2, 0.1][i]
                };
                c.dz[0] = 0.1;
                c.state[0] = [0.01, 0.02, 0.03, 0.05, 0.07, 0.09, 0.06, 0.08, 0.025][i];
                c.rates[0] = [
                    0.013 + 0.002 * i as f64,
                    0.2,
                    0.1 + i as f64 / 8.,
                    k,
                    0.04,
                    0.3,
                ];
                c.source[0] = 0.011;
                c
            });
            let mut state = cols.each_ref().map(|c| c.state[0]);
            let mut totals = [[0.; 3]; 9];
            let mut count = 0;
            for _ in 0..steps {
                let old = state;
                let mut sent = 0.;
                for (i, c) in cols.iter().enumerate() {
                    let [guard, limit, kv, kh, v, h] = c.rates[0];
                    let p = |j: usize| Point {
                        area: cols[j].area,
                        k: cols[j].rates[0][3],
                        cap: cols[j].rates[0][5],
                        w: old[j] - cols[j].rates[0][0],
                    };
                    let input = c.source[0] + sent / c.area / dt;
                    let base = losses(old[i] - guard, input, dt, kv, kh, v, h);
                    let (a, b) = if i == 0 || i == 8 {
                        base
                    } else {
                        BinLaw {
                            dt,
                            kv,
                            kh,
                            vertical: v,
                            horizontal: h,
                        }
                        .face(
                            [p(i - 1), p(i), p(i + 1)],
                            input,
                            limit - old[i],
                            Scheme::Flux,
                        )
                    };
                    count += usize::from((a, b) != base);
                    state[i] = old[i] + input * dt - a - b;
                    totals[i][0] += a;
                    totals[i][1] += b;
                    totals[i][2] += sent;
                    sent = c.area * b;
                }
            }
            assert!(count > 0);
            sweep(&mut cols.iter_mut().collect::<Vec<_>>(), steps, true, true);
            for (i, c) in cols.iter().enumerate() {
                for (a, b) in [
                    (state[i], c.state[0]),
                    (totals[i][0], c.deep),
                    (totals[i][1], c.total[0]),
                    (totals[i][2], c.incoming),
                ] {
                    assert!(
                        (a - b).abs() < (steps + 9) as f64 * f64::EPSILON,
                        "{steps} {i} {a} {b}"
                    );
                }
            }
        }
    }
}

// Exercise the generated sweep, including the actual upward redistribution.
#[test]
fn sync_depth_receipt() {
    use openwepp_input_contract::parsers::soil as input;
    let make = |bottom| {
        let profile=input::parse_soil(&format!("7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n{bottom} 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n"),Default::default()).unwrap();
        Column::new(&profile, 0, true).unwrap()
    };
    // Two saturated horizontal outlets each deliver 0.2 m³ in one hour.
    // Different donor and receiver areas, shorter and deeper receivers.
    let exchange = |c: &mut Column, supply| {
        let mut donor = make(1600);
        donor.prepare_hour(0., 1.);
        let mut src = donor.submit(0., 200.);
        for i in 0..src.n {
            src.rates[i] = [0., 1., 0., 0., 0., 0.];
            src.state[i] = 0.;
        }
        for i in [2, 8] {
            src.rates[i] = [0., 1., 0., 1., 0., 0.001];
            src.state[i] = 0.01;
        }
        c.prepare_hour(0., 1.);
        let mut dst = c.submit(supply, 100.);
        sweep(&mut [&mut src, &mut dst], 8, true);
        assert!((dst.incoming - 0.4).abs() < 32. * f64::EPSILON);
        c.settle(&dst)
    };
    for bottom in [400, 970, 1600, 1800] {
        let mut c = make(bottom);
        let end = c.layers.len() - 1;
        for l in &mut c.layers {
            l.st = 0.;
        }
        assert_eq!(exchange(&mut c, 0.002), 0.);
        let mut expected = vec![0.; end + 1];
        expected[0] = 0.001;
        expected[1] = 0.001;
        expected[2] += 0.002;
        expected[end.min(8)] += 0.002;
        for (l, x) in c.layers.iter().zip(expected) {
            assert!((l.st - x).abs() < 8. * f64::EPSILON * 0.006);
        }
        let edge = 1e-6f64;
        for fin in [0., edge.next_down(), edge, edge.next_up()] {
            for frozen in [false, true] {
                for l in &mut c.layers {
                    l.ice = if frozen { f64::from(l.ul) / 2. } else { 0. };
                    l.st = f64::from(l.ul) - l.ice;
                }
                let before = c.layers.iter().map(|l| l.st).sum::<f64>();
                let seep = exchange(&mut c, 0.);
                let (side, up, tile) = c.drain_hourly(fin, 0., 1., None);
                let after = c.layers.iter().map(|l| l.st).sum::<f64>();
                let excess = c
                    .layers
                    .iter()
                    .map(|l| (l.st + l.ice - f64::from(l.ul)).max(0.))
                    .sum::<f64>();
                assert_eq!((side, tile), (0., 0.));
                let error = after - before + up + seep - 0.004;
                assert!(error.abs() < 32. * f64::EPSILON * before);
                assert!(up > 0. && excess <= 8. * f64::EPSILON);
                eprintln!("CASE,{bottom},{fin},{frozen},{seep},{up},{excess},{error}");
            }
        }
    }
}

// Independent double-buffered reference for the in-place stencil and
// simultaneous downward loss. Exercise ascending and descending limbs.
#[test]
fn sync_snapshots() {
    for steps in [8, 16, 32, 120] {
        for integrated in [false, true] {
            let dt = 1. / steps as f64;
            let law = BinLaw {
                dt,
                kv: 2.,
                kh: 1.,
                vertical: 1.,
                horizontal: 1.,
            };
            let mut prev = [0., 0.01, 0.02, 0.06, 0.03, 0.015, 0.];
            let mut cols = prev.map(|w| {
                let mut c = Batch {
                    n: 1,
                    area: 2.,
                    ..Batch::default()
                };
                c.dz[0] = 1.;
                c.state[0] = w;
                c.rates[0] = [0.02, 1., 2., 1., 1., 1.];
                c.source[0] = 0.05;
                c
            });
            let mut pairs = [(0., 0.); 7];
            for _ in 0..steps {
                let mut next = prev;
                let mut inflow = 0.;
                for i in 0..7 {
                    let stencil = if integrated && (1..6).contains(&i) {
                        [prev[i - 1], prev[i], prev[i + 1]]
                    } else {
                        [prev[i]; 3]
                    };
                    let (v, h) =
                        law.integrated(stencil.map(|w| w - 0.02), 0.05 + inflow / dt, 1. - prev[i]);
                    next[i] += 0.05 * dt + inflow - v - h;
                    pairs[i].0 += v;
                    pairs[i].1 += h;
                    inflow = h;
                }
                prev = next;
            }
            let mut line: Vec<_> = cols.iter_mut().collect();
            sweep(&mut line, steps, integrated);
            for i in 0..7 {
                for (a, b) in [
                    (prev[i], cols[i].state[0]),
                    (pairs[i].0, cols[i].deep),
                    (pairs[i].1, cols[i].total[0]),
                ] {
                    assert!((a - b).abs() < (steps + 7) as f64 * f64::EPSILON);
                }
            }
        }
    }
}

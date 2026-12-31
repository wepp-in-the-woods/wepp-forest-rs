#[test]
fn depth_receipt() {
    use openwepp_input_contract::parsers::soil as input;
    let make = |bottom| {
        let profile=input::parse_soil(&format!("7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n{bottom} 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n"),Default::default()).unwrap();
        soil::Column::new(&profile, 0, true).unwrap()
    };
    let donor = make(1600);
    let mut m3 = [[0.; 10]; 24];
    m3[2][2] = 0.2;
    m3[2][8] = 0.2;
    let mut bins = vec![[0.; 10]; 24 * STEPS];
    bins[2 * STEPS][2] = 0.2;
    bins[3 * STEPS - 1][8] = 0.2;
    let link = Link {
        from: donor.widths(),
        incoming: &bins,
        emitted: std::cell::RefCell::new(vec![[0.; 10]; 24 * STEPS]),
        volumes: &m3,
        area: 100.,
        enabled: true,
        day: None,
    };
    for bottom in [400, 970, 1600, 1800] {
        let mut c = make(bottom);
        let end = c.layers.len() - 1;
        for l in &mut c.layers {
            l.st = 0.;
        }
        c.prepare_hour(0., 1.);
        let deep = link.receive(2, &mut c, 0.006).unwrap();
        assert_eq!(deep, 0.);
        let mut expected = vec![0.; end + 1];
        expected[0] = 0.001;
        expected[1] = 0.001;
        expected[2] += 0.002;
        expected[end.min(8)] += 0.002;
        for (l, x) in c.layers.iter().zip(expected) {
            assert!((l.st - x).abs() < 8. * Depth::EPSILON * 0.006);
        }
        let edge = 1e-6 as Depth;
        for fin in [0., edge.next_down(), edge, edge.next_up()] {
            for frozen in [false, true] {
                for l in &mut c.layers {
                    l.ice = if frozen { l.ul as Depth / 2. } else { 0. };
                    l.st = l.ul as Depth - l.ice;
                }
                c.prepare_hour(0., 1.);
                let before = c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
                let seep = link.receive(2, &mut c, 0.004).unwrap();
                let (side, up, tile) = c.drain_hourly(fin, 0., 1., None);
                let after = c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
                let excess = c
                    .layers
                    .iter()
                    .map(|l| (l.st + l.ice - l.ul as Depth).max(0.))
                    .sum::<Depth>();
                assert_eq!((side, tile), (0., 0.));
                let err = after - before + f64::from(up + seep) - 0.004;
                assert!(err.abs() < 32. * f64::from(Depth::EPSILON) * before);
                eprintln!("CASE,{DISTRIBUTED},{bottom},{fin},{frozen},{seep},{up},{excess},{err}");
                if !frozen || fin > edge || GUARDED {
                    assert!(up > 0. && excess <= 8. * Depth::EPSILON);
                } else {
                    assert!(excess > 0. && up == 0.);
                }
            }
        }
    }
}

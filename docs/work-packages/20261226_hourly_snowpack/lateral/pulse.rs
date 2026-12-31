#[test]
fn receiving_layer_pulse() {
    use openwepp_input_contract::parsers::soil as input;
    let make = |bottom| {
        let profile = input::parse_soil(&format!(
            "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n{bottom} 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n"),
            Default::default()).unwrap();
        soil::Column::new(&profile, 0, true).unwrap()
    };
    let mut m3 = [[0.; 10]; 24];
    // Independent 1 mm withdrawals over 200 m² from two distinct layers.
    m3[2][2] = 0.2;
    m3[2][8] = 0.2;
    for bottom in [400, 970, 1600, 1800] {
        for enabled in [true, false] {
            let link = Link {
                volumes: &m3,
                area: 100.,
                enabled,
                day: None,
            };
            let mut c = make(bottom);
            for l in &mut c.layers {
                l.st = 0.;
            }
            // Four mm lateral + two mm genuine surface supply.
            assert_eq!(link.receive(2, &mut c, 0.006).unwrap(), 0.);
            let mut expected = vec![0.; c.layers.len()];
            expected[0] = if enabled { 0.001 } else { 0.003 };
            expected[1] = expected[0];
            if enabled {
                expected[2] += 0.002;
                expected[8.min(c.layers.len() - 1)] += 0.002;
            }
            for (l, want) in c.layers.iter().zip(expected) {
                assert!((l.st - want).abs() < 1e-8);
            }
            for l in &mut c.layers {
                l.st = l.ul as Depth;
            }
            let before = c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
            let deep = link.receive(2, &mut c, 0.004).unwrap();
            let (side, up, tile) = c.drain_hourly(0., 0., 100., None);
            let after = c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
            assert!(up > 0. && side == 0. && tile == 0.);
            assert!((after - before + f64::from(up + deep) - 0.004).abs() < 1e-6);
        }
    }
}

#[test]
fn donor_length_and_support() {
    use openwepp_input_contract::parsers::soil as input;
    let profile = input::parse_soil(
        "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n1600 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
        Default::default()).unwrap();
    for length in [80., 40., 20., 8.] {
        for relative in [-1, 0, 1] {
            let mut c = soil::Column::new(&profile, 0, true).unwrap();
            for l in &mut c.layers {
                l.st = 0.;
            }
            let n = c.layers.len();
            c.layers[n - 2].st = c.layers[n - 2].ul as Depth;
            let limit = c.layers[n - 1].ul as Depth;
            c.layers[n - 1].st = match relative {
                -1 => limit.next_down(),
                1 => limit.next_up(),
                _ => limit,
            };
            let mut draws = [0.; 10];
            let before = c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
            let (lat, up, tile) = c.drain_link(&mut draws, 0., 0.2, length, None);
            let after = c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
            // Uniform lateral K = 32.4 mm/h. The bottom is always eligible.
            let supported = if relative < 0 { 0.2 } else { 0.4 };
            let expected = 0.0324 * supported * (0.2_f64 / 1.04_f64.sqrt()) / f64::from(length);
            assert!((f64::from(lat) - expected).abs() < expected * 1e-5);
            assert_eq!(draws[n - 2] > 0., relative >= 0);
            assert_eq!(draws[n - 1] > 0., relative < 0);
            assert!(up == 0. && tile == 0.);
            assert!((before - after - f64::from(lat)).abs() < 1e-7);
        }
    }
}

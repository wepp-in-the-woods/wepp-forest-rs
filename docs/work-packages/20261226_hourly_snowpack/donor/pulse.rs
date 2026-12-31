#[test]
fn donor_experiment() {
    use openwepp_input_contract::parsers::soil as input;
    let profile = input::parse_soil(
        "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n1600 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
        Default::default()).unwrap();
    let make = || {
        let mut c = soil::Column::new(&profile, 0, true).unwrap();
        for l in &mut c.layers {
            l.st = 0.;
        }
        c
    };
    let mode = if DISTRIBUTED { "D" } else { "S" };
    let (share, delay) = soil::treatment();
    let tag = std::fs::read_to_string("inflow").unwrap();
    let mut report = String::new();
    for n in [1, 2, 4, 10] {
        let length = 80. / n as f32;
        // A uniform, two-layer wet zone over a restrictive base.
        for offset in [-1, 0, 1] {
            let mut c = make();
            let j = c.layers.len() - 1;
            let cap = c.layers[j].ul as Depth;
            c.layers[j - 1].st = c.layers[j - 1].ul as Depth;
            c.layers[j].st = match offset {
                -1 => cap.next_down(),
                1 => cap.next_up(),
                _ => cap,
            };
            let mut draws = [0.; 10];
            let (q, _, _) = c.drain_link(&mut draws, 0., 0.2, length, None);
            let expected =
                0.0324 * (if offset < 0 { 0.2 } else { 0.4 }) * (0.2_f64 / 1.04_f64.sqrt())
                    / f64::from(length);
            assert!((f64::from(q) - expected).abs() < 1e-5 * expected);
            let upper = if offset < 0 {
                0.
            } else if share {
                0.5
            } else {
                1.
            };
            assert!((draws[j - 1] / expected - upper).abs() < 1e-5);
            report += &format!(
                "support,{mode},{},{n},{offset},{},{},{}\n",
                tag.trim(),
                q,
                draws[j - 1],
                draws[j]
            );
        }
        // Isolate the bottom-only lateral operator. All reaches have unit
        // width, no leakage, no ET, no input after an initial 0.08 m³ pulse.
        let mut cells: Vec<_> = (0..n).map(|_| make()).collect();
        let j = cells[0].layers.len() - 1;
        let bottom = &cells[0].layers[j];
        let rate =
            f64::from(bottom.lateral_k) * 3600. * f64::from(bottom.dz) * 0.2_f64.atan().sin()
                / (f64::from(length) * f64::from(bottom.ul - bottom.threshold));
        for c in &mut cells {
            c.layers[j].st = c.layers[j].threshold as Depth;
        }
        let initial = 0.08;
        cells[0].layers[j].st += (initial / f64::from(length)) as Depth;
        assert!(cells[0].layers[j].st < cells[0].layers[j].ul as Depth);
        let mut held = vec![0. as Depth; n];
        let mut passed = 0.;
        let mut median = 0;
        let mut logged = false;
        for hour in 1..=17520 {
            let mut incoming = 0.;
            for (i, c) in cells.iter_mut().enumerate() {
                let arriving = if delay {
                    std::mem::replace(&mut held[i], incoming)
                } else {
                    incoming
                };
                c.layers[j].st += arriving;
                let before = c.layers[j].st;
                let (q, up, tile) = c.drain_link(&mut [0.; 10], 0., 0.2, length, None);
                assert!(q >= 0. && up == 0. && tile == 0.);
                if n == 1 && q > 0. && c.layers[j].st == before && !logged {
                    report += &format!(
                        "stall,{mode},{},{n},{hour},{},{},{},{}\n",
                        tag.trim(),
                        f64::from(before),
                        f64::from(c.layers[j].threshold),
                        f64::from(q),
                        f64::from(before - before.next_down())
                    );
                    logged = true;
                }
                incoming = q;
            }
            passed += f64::from(incoming) * f64::from(length);
            if median == 0 && passed >= initial / 2. {
                median = hour;
            }
            if matches!(hour, 1 | 2 | 4 | 10 | 24 | 168 | 720 | 4380 | 8760 | 17520) {
                let residual = cells
                    .iter()
                    .map(|c| f64::from(c.layers[j].st - c.layers[j].threshold as Depth))
                    .sum::<f64>()
                    * f64::from(length);
                let transit = held.iter().map(|v| f64::from(*v)).sum::<f64>() * f64::from(length);
                report += &format!(
                    "pulse,{mode},{},{n},{hour},{rate},{passed},{residual},{transit},{median}\n",
                    tag.trim()
                );
            }
        }
    }
    std::fs::write(format!("{mode}-{}.txt", tag.trim()), report).unwrap();
}

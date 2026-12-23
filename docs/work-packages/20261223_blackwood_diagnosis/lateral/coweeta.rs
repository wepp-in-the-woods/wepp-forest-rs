// Append only to a scratch copy of src/continuous/soil.rs.
// Boll et al. (2015), pp. 334–337. Diagnostic soil inputs bypass climate and ET.
#[test]
fn boll_coweeta_column() {
    use openwepp_input_contract::parsers::soil::parse_soil;
    let solver = if DISTRIBUTED { "D" } else { "S" };
    for case in [
        "drain",
        "wet_hour",
        "half_hourly_rate",
        "wet_day",
        "wet_pulse",
    ] {
        let dry = case != "drain";
        // Published v.2010 density, K in mm/day and FC for the wetting comparison.
        // Wilting point and anisotropy are held at Table 1 values.
        let (bd, k, fc, sat) = if dry {
            (1.5, 47.63 / 24., 0.26, 0.)
        } else {
            (1.3, 168., 0.25, 0.84)
        };
        let input = format!(
            "7778\nCoweeta\n1 0\n'Coweeta' 'SL' 1 0.23 {sat} 4702762 0.007896 3.5\n\
             914 {bd} {k} 1 {fc} .05 60 22 3.5 23.3 0\n1 10000 0\n"
        );
        let profile = parse_soil(&input, Default::default()).unwrap();
        for shorten in [false, true] {
            for use_fc in [false, true] {
                // Keep the upper 400 mm and the number of cells fixed. Include two
                // controls with the same combined 200 mm receiving thickness.
                for (z1, z2) in [(100, 100), (50, 50), (150, 150), (50, 150), (150, 50)] {
                    if (z1, z2) != (100, 100)
                        && (!shorten || use_fc || !matches!(case, "wet_hour" | "half_hourly_rate"))
                    {
                        continue;
                    }
                    let mut c = Column::new(&profile, 0, true).unwrap();
                    let height = c.layers.iter().map(|l| l.dz).sum::<f32>();
                    let resize = |l: &mut Layer, dz: f32| {
                        let fraction = dz / l.dz;
                        l.fc *= fraction;
                        l.ul *= fraction;
                        l.st *= fraction as Depth;
                        l.threshold *= fraction;
                        l.dz = dz;
                    };
                    if shorten {
                        let l = c.layers.last_mut().unwrap();
                        resize(l, l.dz - (height - 0.914));
                    }
                    if (z1, z2) != (100, 100) {
                        for (l, mm) in c.layers.iter_mut().zip([z1, z2, 400 - z1 - z2]) {
                            resize(l, mm as f32 / 1000.);
                        }
                    }
                    for l in &mut c.layers {
                        if dry {
                            l.st = 0.;
                        }
                        if use_fc {
                            l.threshold = l.fc;
                        }
                    }
                    let depth_mm = c.layers.iter().map(|l| l.dz).sum::<f32>() * 1000.;
                    let threshold = if use_fc { "FC" } else { "DRFC" };
                    let water = stock(&c);
                    let mut first = 0;
                    let mut donor = 0;
                    let mut next_ratio = None;
                    let mut bottom_ratio = None;
                    c.flows = Some(vec![]);
                    let mut total = 0.;
                    let mut five = 0.;
                    let mut returned = 0.;
                    let mut input_m = 0.;
                    let mut last = 0.;
                    let days = if dry { 125 } else { 30 };
                    for h in 1..=days * 24 {
                        let intake: Depth = match case {
                            "wet_hour" => 0.002,
                            "half_hourly_rate" => 0.001,
                            "wet_day" => 0.002 / 24.,
                            "wet_pulse" if (h - 1) % 24 == 0 => 0.002,
                            _ => 0.,
                        };
                        if (h - 1) % 24 == 0 {
                            last = 0.;
                        }
                        input_m += intake as f64;
                        let opening2 = c.layers[1].st as f64;
                        c.flows.as_mut().unwrap().clear();
                        assert_eq!(c.percolate(intake).unwrap(), 0.);
                        let (lat, ret, tile) = c.drain_hourly(
                            match case {
                                "wet_hour" => 0.048,
                                "half_hourly_rate" => 0.024,
                                "drain" => 0.,
                                _ => 0.002,
                            },
                            0.4,
                            15.,
                            None,
                        );
                        assert_eq!(tile, 0.);
                        assert!(lat >= 0. && ret >= 0.);
                        if case == "half_hourly_rate"
                            && shorten
                            && !use_fc
                            && (h == 80 || (first == 0 && lat > 0.))
                        {
                            let mut down = [0.; 2];
                            let mut up = 0.;
                            for flux in c.flows.as_ref().unwrap() {
                                match *flux {
                                    Flow::Down(i, v) if i < 2 => down[i] = v,
                                    Flow::Up(1, v) => up = v,
                                    _ => (),
                                }
                            }
                            let second = &c.layers[1];
                            let direct = intake as f64 * z2 as f64 / (z1 + z2) as f64;
                            let capacity = second.ul;
                            let closing2 = second.st;
                            let fc = second.fc;
                            let d1 = down[0];
                            let d2 = down[1];
                            println!(
                                "STEP,{solver},{z1},{z2},{h},{opening2},{direct},{d1},{d2},{up},{closing2},{capacity},{fc},{lat}"
                            );
                        }
                        if first == 0 && lat > 0. {
                            first = h;
                            let i = c
                                .flows
                                .as_ref()
                                .unwrap()
                                .iter()
                                .find_map(|f| {
                                    if let Flow::Lateral(i, _) = f {
                                        Some(*i)
                                    } else {
                                        None
                                    }
                                })
                                .unwrap();
                            donor = i + 1;
                            let ratio = |j: usize| {
                                let l = &c.layers[j];
                                let debits: f64 = c
                                    .flows
                                    .as_ref()
                                    .unwrap()
                                    .iter()
                                    .filter_map(|f| match f {
                                        Flow::Lateral(k, draw) if j == *k => Some(*draw),
                                        _ => None,
                                    })
                                    .sum();
                                (l.st as f64 + debits) / l.ul as f64
                            };
                            if donor < c.layers.len() {
                                next_ratio = Some(ratio(donor));
                            }
                            bottom_ratio = Some(ratio(c.layers.len() - 1));
                        }
                        total += lat as f64;
                        last += lat as f64;
                        returned += ret as f64;
                        if h == 120 {
                            five = total;
                        }
                    }
                    let residual = (water + input_m - stock(&c) - total - returned) * 1000.;
                    let volume = total * 15. * 0.9;
                    let fraction = if total > 0. { five / total } else { 0. };
                    let final_mm = last * 1000.;
                    let return_mm = returned * 1000.;
                    let day = (first + 23) / 24;
                    let next = next_ratio.map(|v| v.to_string()).unwrap_or_default();
                    let bottom = bottom_ratio.map(|v| v.to_string()).unwrap_or_default();
                    println!(
                        "BOLL,{solver},{case},{depth_mm:.0},{threshold},{days},{first},{day},{water},{input_m},{volume},{fraction},{final_mm},{return_mm},{residual},{donor},{next},{bottom},{z1},{z2}"
                    );
                }
            }
        }
    }
}

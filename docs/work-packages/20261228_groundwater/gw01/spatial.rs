    #[test]
    fn gw1_profile_response() {
        let particles = wepp_forest_rs::continuous::probe_particles();
        let mut f = std::io::BufWriter::new(std::fs::File::create("sections.csv").unwrap());
        writeln!(f,"case,reach,year,day,step,sections,base,fresh,pickup,deposit,rejected,export,expected,closure").unwrap();
        for case in [
            "D10-local",
            "Rule-local",
            "D10-zero",
            "Rule-zero",
            "K2-local",
        ] {
            let raw = std::fs::read_to_string(format!("../trace-{case}/source.csv")).unwrap();
            let mut lines = raw
                .lines()
                .filter(|r| r.starts_with("739,") || r.starts_with("759,"));
            while let Some(first) = lines.next() {
                let mut chunk = std::iter::once(first).chain(lines.by_ref().take(4));
                let v: [Vec<f64>; 5] = std::array::from_fn(|_| {
                    chunk
                        .next()
                        .unwrap()
                        .split(',')
                        .map(|x| x.parse().unwrap())
                        .collect()
                });
                let id = v[0][0] as usize;
                if v[0][5] != 0. {
                    continue;
                }
                let profile = include_str!("../profiles.txt")
                    .lines()
                    .find(|l| l.starts_with(&format!("{id} ")))
                    .unwrap()
                    .split_whitespace()
                    .map(|x| x.parse::<f64>().unwrap())
                    .collect::<Vec<_>>();
                let width = profile[1] as f32;
                let k2 = case == "K2-local";
                let bed = Bed::new(
                    900.,
                    0.0001,
                    if k2 { 2e-6 } else { 1e-6 },
                    f64::from(width) * 3.281,
                );
                let response = R3Response {
                    settling_exponent: if k2 { 4. } else { 0. },
                    ..Default::default()
                };
                let q = v[0][21] as f32;
                let supplies = v.each_ref().map(|x| Load {
                    hill: x[8] + x[13],
                    side: x[9] + x[14],
                    channel: x[10] + x[15],
                    stored_hill: x[11] + x[16],
                    stored_channel: x[12] + x[17],
                });
                let mass = supplies.iter().map(|m| m.total()).sum::<f64>();
                let held = v.iter().map(|r| r[36] + r[37]).sum::<f64>();
                let fraction = if mass > 0. {
                    (1. - held / mass).clamp(0., 1.)
                } else {
                    1.
                };
                let expected = v.iter().map(|r| r[32] + r[33]).sum::<f64>();
                for (name, n, mapped) in
                    [("one", 1, false), ("ten", 10, false), ("profile", 10, true)]
                {
                    let wet = slopes(&profile, n, mapped)
                        .iter()
                        .map(|&slope| {
                            let geom = Geometry {
                                width,
                                length: profile[2] as f32 / n as f32,
                                slope,
                                rough: 0.04,
                                focal: width * 19.99 / 8.,
                                critical_outlet: false,
                            };
                            Inventory::<5>::new(Default::default(), response)
                                .hydraulics(
                                    &bed,
                                    &geom,
                                    q,
                                    19. * CHANNEL_PSF_PER_PA,
                                    0.03,
                                    &particles,
                                )
                                .unwrap()
                        })
                        .collect::<Vec<_>>();
                    let mut init = Inventory::<5>::new(Default::default(), response);
                    init.loose = v.each_ref().map(|r| Stored {
                        stored_hill: r[6] / n as f64,
                        stored_channel: r[7] / n as f64,
                    });
                    init.cut_kg = v[0][18] / n as f64;
                    let mut stocks = vec![init; n];
                    let mut sums = [0.; 6];
                    for _ in 0..UPDATES {
                        let mut moving = [Load::default(); 5];
                        for (j, (stock, law)) in stocks.iter_mut().zip(&wet).enumerate() {
                            for k in 0..5 {
                                let mut part = supplies[k].scale(fraction / UPDATES as f64);
                                let side = part.side / n as f64;
                                if j == 0 {
                                    part.hill = (part.hill - part.side).max(0.) + side;
                                    part.side = side;
                                    moving[k].add(part);
                                } else {
                                    moving[k].hill += side;
                                    moving[k].side = side;
                                }
                            }
                            let mut rows = [ExchangeRow::default(); 5];
                            stock.one_update(&moving, law.as_ref(), &mut rows).unwrap();
                            sums[0] += law.as_ref().map_or(0., |h| h.base);
                            for r in &rows {
                                sums[1] += r.fresh;
                                sums[2] += r.released.total();
                                sums[3] += r.deposited.total();
                                sums[4] += r.rejected.total();
                            }
                            moving = rows.map(|r| r.outgoing);
                        }
                        sums[5] += moving.iter().map(|m| m.total()).sum::<f64>();
                    }
                    let closure = mass * fraction + sums[1] + sums[2] - sums[3] - sums[5];
                    if n == 1 {
                        let reference = [
                            v.iter().map(|r| r[22]).sum::<f64>(),
                            v.iter().map(|r| r[23] + r[24]).sum(),
                            v.iter().map(|r| r[25] + r[26]).sum(),
                            v.iter().map(|r| r[27] + r[28]).sum(),
                            expected,
                        ];
                        for (a, b) in sums[1..].iter().zip(reference) {
                            assert!(
                                (a - b).abs() < 1e-8 * (1. + b),
                                "{case} {id} {} {} {} {sums:?} {reference:?}",
                                v[0][1],
                                v[0][2],
                                v[0][3]
                            );
                        }
                    }
                    write!(f, "{case},{id},{},{},{},{name}", v[0][1], v[0][2], v[0][3]).unwrap();
                    for x in sums {
                        write!(f, ",{x}").unwrap();
                    }
                    writeln!(f, ",{expected},{closure}").unwrap();
                }
            }
        }
    }
}

// Compiled only in a scratch copy of channel_storage.rs.
#[cfg(test)]
mod spatial_probe {
    use super::*;

    // Integrate the original linear profile exactly between cell edges.
    fn slopes(profile: &[f64], n: usize, mapped: bool) -> Vec<f32> {
        if !mapped || n == 1 {
            return vec![(profile[3] as f32).max(1e-4); n];
        }
        let count = n as f64;
        (0..n)
            .map(|i| {
                let mut sum = 0.;
                for segment in profile[4..].windows(4).step_by(2) {
                    let a = segment[0].max(i as f64 / count);
                    let b = segment[2].min((i + 1) as f64 / count);
                    if b > a {
                        let m = (segment[3] - segment[1]) / (segment[2] - segment[0]);
                        sum += (b - a) * (segment[1] + m * ((a + b) / 2. - segment[0]));
                    }
                }
                ((sum * count) as f32).max(1e-4)
            })
            .collect()
    }

    #[test]
    fn fixed_flow_profile() {
        let p = wepp_forest_rs::continuous::probe_particles();
        let critical = 19. * CHANNEL_PSF_PER_PA;

        let mut f = std::fs::File::create("pulse.csv").unwrap();
        writeln!(f,"element,profile,cells,q_m3_s,source,input_kg,mean_slope,peak_shear_pa,pulse_out_kg,flush_out_kg,hill_out_kg,fresh_kg,closing_kg,error_kg").unwrap();
        for line in include_str!("../profiles.txt").lines() {
            let profile = line
                .split_whitespace()
                .map(|x| x.parse::<f64>().unwrap())
                .collect::<Vec<_>>();
            let element = profile[0] as usize;
            let width = profile[1] as f32;
            let bed = Bed::new(900., 0.0001, 1e-6, f64::from(width) * 3.281);
            for mapped in [false, true] {
                if element == 821 && mapped {
                    continue;
                }
                for n in [1, 2, 5, 10, 20, 40] {
                    let s = slopes(&profile, n, mapped);
                    let geometry: Vec<_> = s
                        .iter()
                        .map(|&slope| Geometry {
                            width,
                            length: profile[2] as f32 / n as f32,
                            slope,
                            rough: 0.04,
                            focal: width * 19.99 / 8.,
                            critical_outlet: false,
                        })
                        .collect();
                    for q in [0.01_f32, 0.1, 1., 10., 30., 60.] {
                        let shear = geometry
                            .iter()
                            .map(|g| {
                                sediment_section(
                                    f64::from(q * CHANNEL_FT3_PER_M3),
                                    f64::from(g.slope).atan().sin(),
                                    critical,
                                    0.03,
                                    f64::from(g.rough),
                                    bed.bottom[1],
                                    false,
                                )
                                .1 / CHANNEL_PSF_PER_PA
                            })
                            .fold(0., f64::max);
                        for side in [false, true] {
                            for mass in [0., 100., 1000., 10000.] {
                                if mass == 0. && side {
                                    continue;
                                }
                                let init =
                                    || Inventory::<5>::new(Default::default(), Default::default());
                                let mut cells = vec![init(); n];
                                let mut reference = init();
                                let mut export = [0.; 2];
                                let mut hill = 0.;
                                let mut fresh = 0.;
                                let mix = p.iter().map(|v| v.2).sum::<f64>();
                                for (period, output) in export.iter_mut().enumerate() {
                                    let input = p.map(|v| {
                                        let part = if period == 0 { mass * v.2 / mix } else { 0. };
                                        Load {
                                            hill: part,
                                            side: if side { part } else { 0. },
                                            ..Load::default()
                                        }
                                    });
                                    for _ in 0..UPDATES {
                                        let mut incoming = [Load::default(); 5];
                                        for (j, (stock, g)) in
                                            cells.iter_mut().zip(&geometry).enumerate()
                                        {
                                            if side || j == 0 {
                                                for k in 0..5 {
                                                    let count = if side { n } else { 1 };
                                                    incoming[k].add(
                                                        input[k]
                                                            .scale(1. / (count * UPDATES) as f64),
                                                    );
                                                }
                                            }
                                            let wet = stock
                                                .hydraulics(&bed, g, q, critical, 0.03, &p)
                                                .unwrap();
                                            let mut rows = [ExchangeRow::default(); 5];
                                            stock
                                                .one_update(&incoming, wet.as_ref(), &mut rows)
                                                .unwrap();
                                            fresh += rows.iter().map(|r| r.fresh).sum::<f64>();
                                            incoming = rows.map(|r| r.outgoing);
                                        }
                                        *output += incoming.iter().map(|m| m.total()).sum::<f64>();
                                        hill += incoming
                                            .iter()
                                            .map(|m| m.hill + m.stored_hill)
                                            .sum::<f64>();
                                    }
                                    if n == 1 {
                                        let rows = reference
                                            .step(&bed, input, &geometry[0], q, critical, 0.03, &p)
                                            .unwrap();
                                        assert_eq!(reference.loose, cells[0].loose);
                                        assert_eq!(reference.cut_kg, cells[0].cut_kg);
                                        assert!(
                                            (*output
                                                - rows
                                                    .iter()
                                                    .map(|v| v.outgoing.total())
                                                    .sum::<f64>())
                                            .abs()
                                                < 1e-9
                                        );
                                    }
                                }
                                let closing = cells.iter().map(|c| c.loose_mass()).sum::<f64>();
                                let error = mass + fresh - closing - export.iter().sum::<f64>();
                                assert!(error.abs() < 1e-8);
                                let mean = s.iter().map(|&x| f64::from(x)).sum::<f64>() / n as f64;
                                writeln!(f,"{element},{},{n},{q},{},{mass},{mean},{shear},{},{},{hill},{fresh},{closing},{error}",if mapped {"mapped"} else {"uniform"},if side {"side"} else {"head"},export[0],export[1]).unwrap();
                            }
                        }
                    }
                }
            }
        }
    }
}

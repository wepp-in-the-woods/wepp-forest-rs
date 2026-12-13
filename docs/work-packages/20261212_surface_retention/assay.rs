// Included only in an archived copy of surface.rs.
#[test]
fn exchange_assay() {
    let mut out = BufWriter::new(File::create(std::env::var_os("ASSAY").unwrap()).unwrap());
    writeln!(out,"sample,activity,access,retain,fast_n,day,dry_left_pct,observed_n_pct,loose_n_pct,live_n_pct,dead_n_pct,total_n_pct,net_soil_draw_pct").unwrap();
    for line in std::env::var("INPUT").unwrap().lines().skip(1) {
        let (name, data) = line.split_once(',').unwrap();
        let values: Vec<f64> = data.split(',').map(|s| s.parse().unwrap()).collect();
        let &[cn, opening, pulse, days, mass1, obs1, mass2, obs2] = values.as_slice() else {
            panic!()
        };
        let activities: &[f64] = if days == 30. { &[1.] } else { &[0.1, 0.25, 1.] };
        for &activity in activities {
            for access in [1., 0.1, 0.01] {
                for retain in [false, true] {
                    for fast_n in [0.71, 0.39] {
                        let composition = Composition {
                            carbon_fraction: 0.44,
                            nitrogen_fraction: 0.44 / cn,
                            fast_c_fraction: 0.39,
                            fast_n_fraction: fast_n,
                            turnover_rate: Some(0.022),
                        };
                        let mut l = Litter::new(composition, Default::default(), cn / 0.44);
                        l.access = access;
                        l.retain = retain;
                        let mut n = Species {
                            id: 1,
                            soil: vec![Pool::default()],
                            plant: 0.,
                            snow: [0.; 2],
                            surface: l.n(),
                            stress: 1.,
                            flux: Flux::default(),
                            opening: 0.,
                        };
                        n.soil[0].mobile = opening;
                        let mut start = 1_f32;
                        let mut prev = start;
                        let mut supply = opening;
                        for (period, end, obs) in [(1, mass1, obs1), (2, mass2, obs2)] {
                            if end == 0. {
                                break;
                            }
                            if period == 2 {
                                n.soil[0].mobile += pulse;
                                supply += pulse;
                            }
                            for i in 1..=days as usize {
                                let next = start
                                    + ((end / 100.) as f32 - start) * (i as f32 / days as f32);
                                l.events(
                                    &[Residue::Decay(prev, next)],
                                    activity,
                                    &mut n,
                                    &[],
                                    &mut [],
                                    &mut [],
                                );
                                l.finish("assay", None).unwrap();
                                let top = &n.soil[0];
                                assert!(top.mobile >= 0. && top.ammonium >= 0. && top.active >= 0.);
                                assert!(
                                    (l.n() + top.mobile + top.ammonium + top.active - supply - 1.)
                                        .abs()
                                        < 1e-10
                                );
                                prev = next;
                            }
                            start = prev;
                            let draw = supply - n.soil[0].mobile - n.soil[0].ammonium;
                            writeln!(out,"{name},{activity},{access},{retain},{fast_n},{},{end},{obs:.4},{:.4},{:.4},{:.4},{:.4},{:.4}",days*period as f64,(l.fast.n+l.slow.n)*100.,l.live_n*100.,l.dead_n*100.,l.n()*100.,draw*100.).unwrap();
                        }
                    }
                }
            }
        }
    }
    out.flush().unwrap();
}

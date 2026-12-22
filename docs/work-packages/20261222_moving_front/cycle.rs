// Synthetic control, one W06 strip. The room limit isolates mobile
// reinfiltration. Reducing depression capacity at rewet is a sensitivity.
fn cycle(site: &Site, row: &str) {
    let values: Vec<_> = row.split(',').collect();
    let field = |i: usize| values[i].parse::<f64>().unwrap();
    let clock = Clock::new(site, 32, 0.375);
    let ks = field(16);
    let h0 = clock.rate * clock.nominal * 1.5 / 0.375 / clock.area;
    // Make all requested first-step entries attainable without suction.
    let h = (ks * clock.nominal).min(h0);
    let area = clock.area;
    let mut flows = output(
        "cycle.csv",
        "id,path,limit,parts,rewet,phase,depth_m,in_m,room_m,depression_m,entry_m,reinfiltration_m,capture_m,spill_m,retained_m,mobile_m,out_m,initial_kg,det_kg,dep_kg,export_kg,suspended_kg,water_error",
    );
    let mut classes = output(
        "fate.csv",
        "id,path,limit,parts,rewet,phase,origin,class,initial_kg,det_kg,dep_kg,export_kg,suspended_kg,residual_kg",
    );
    for path in ["none", "capture", "intake", "both"] {
        for (limit, total_loss) in [
            ("zero", 0.),
            ("half", h / 2.),
            ("below", h.next_down()),
            ("at", h),
            ("above", h.next_up()),
        ] {
            if (path == "none") != (limit == "zero") {
                continue;
            }
            let (room, dep) = match path {
                "capture" => (0., total_loss),
                "intake" => (total_loss, 0.),
                "both" => (total_loss / 2., total_loss / 2.),
                _ => (0., 0.),
            };
            for parts in [1, 4, 16, 64, 256, 1024, 4096] {
                for rewet in ["keep", "release"] {
                    if dep == 0. && rewet == "release" {
                        continue;
                    }
                    let mut wave = Wave::uniform(1, h);
                    let mut work = Workspace::new(vec![room]);
                    let mut stock = Load::default();
                    let initial = site
                        .p
                        .particles
                        .map(|p| p.frac * h * area * (0.6589020236634798 / 0.03596318587850541));
                    stock.insert(DONOR, initial);
                    let mut exchange = Exchange::default();
                    let mut local = [0.; 5];
                    let mut supply = h;
                    let mut entry = 0.;
                    let mut runoff = 0.;
                    for phase in ["loss", "lull", "rewet"] {
                        let new = if phase == "rewet" { h0 } else { 0. };
                        let depression = if rewet == "release" && phase == "rewet" {
                            0.
                        } else {
                            dep
                        };
                        let plane = Plane {
                            ks,
                            suction: field(17),
                            depression,
                            length: clock.dx as f32,
                            alpha: site.alpha as f32,
                            percolation: 0.,
                        };
                        wave.accept(new * area, area);
                        supply += new;
                        let (mut intake, mut reinf, mut capture, mut spill, mut flow) =
                            (0., 0., 0., 0., 0.);
                        for _ in 0..parts {
                            let b = wave.advance_observed(
                                plane,
                                clock.nominal / parts as f64,
                                0.,
                                true,
                                &mut work,
                                |_, _, dt, strips, _, _| {
                                    let water = strips[0];
                                    let mut budget = Budget::default();
                                    let out = site
                                        .p
                                        .cell(
                                            Contact {
                                                area,
                                                slope: site.slope(0.5),
                                                q: water.out * area / dt,
                                                dt,
                                                rain_rate: 0.,
                                                water,
                                                volume: water.mobile * area,
                                            },
                                            site.width,
                                            &mut stock,
                                            LOCAL,
                                            &mut budget,
                                            &mut exchange,
                                            &mut [0.; 2],
                                        )
                                        .unwrap();
                                    exchange.exported.mix(&out);
                                    add(&mut local, budget.rill);
                                },
                            );
                            intake += b.entry;
                            reinf += b.reinfiltration;
                            capture += b.capture;
                            spill += b.excess;
                            flow += b.runoff;
                        }
                        runoff += flow;
                        entry += intake;
                        let w = wave.mean();
                        let error =
                            (supply - entry - runoff - w.mobile_m - w.retained_m).abs() / supply;
                        assert!(error <= 1e-7);
                        if phase == "loss" && parts == 1 {
                            assert_eq!(reinf, room.min(h));
                            assert_eq!(capture, (h - reinf).min(dep));
                            if total_loss >= h {
                                assert_eq!(stock.classes(), [0.; 5]);
                                assert_eq!(exchange.deposited.classes(), initial);
                            }
                        }
                        let key = format!("{},{path},{limit},{parts},{rewet},{phase}", site.id);
                        writeln!(flows,"{key},{h},{new},{room},{depression},{intake},{reinf},{capture},{spill},{},{},{flow},{},{},{},{},{},{error}",w.retained_m,w.mobile_m,total(initial),total(local),total(exchange.deposited.classes()),total(exchange.exported.classes()),total(stock.classes())).unwrap();
                        for origin in [DONOR, LOCAL] {
                            let by = |a: &Load| {
                                a.0.iter().find(|p| p.0 == origin).map_or([0.; 5], |p| p.1)
                            };
                            for i in 0..5 {
                                let (a, b) = if origin == DONOR {
                                    (initial[i], 0.)
                                } else {
                                    (0., local[i])
                                };
                                let (d, e, m) = (
                                    by(&exchange.deposited)[i],
                                    by(&exchange.exported)[i],
                                    by(&stock)[i],
                                );
                                let r = a + b - d - e - m;
                                assert!(
                                    [a, b, d, e, m].iter().all(|x| x.is_finite() && *x >= 0.)
                                        && r.abs() <= 1e-7 * (a + b).max(d + e + m)
                                );
                                writeln!(
                                    classes,
                                    "{key},{},{},{a},{b},{d},{e},{m},{r}",
                                    origin.0,
                                    i + 1
                                )
                                .unwrap();
                            }
                        }
                    }
                }
            }
        }
    }
}

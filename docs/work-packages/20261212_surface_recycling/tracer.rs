// Test-only bookkeeping for a closed incubation. Track native mineral N,
// fertilizer N and straw N separately through both ions and both organic pools.
#[cfg(test)]
#[derive(Clone, Copy, Default)]
struct Origin {
    nitrate: f64,
    ammonium: f64,
    live: f64,
    active: f64,
    loose: f64,
    gross: f64,
}

#[cfg(test)]
impl Origin {
    fn total(self) -> f64 {
        self.nitrate + self.ammonium + self.live + self.active + self.loose
    }

    fn advance(&mut self, l: &Litter, straw: bool) {
        let d = &l.day;
        let p = l.params;
        let turnover = self.live * p.turnover_rate; // unit activity
        let released = if straw { d.processed.n } else { 0. };
        self.loose -= released;
        self.live -= turnover;
        self.active += p.fresh_retained * released + (1. - p.turnover_return) * turnover;
        let [mut no3, nh4] = p.supply(released, turnover);
        let local = if straw { l.local } else { 0. };
        no3 -= local;
        assert!(no3 >= 0.);

        // Fresh credits are fully available. Only the accessible part
        // of each opening stock mixes with today's credits for uptake.
        let mut growth = local;
        for (pool, credit, (available, taken)) in [
            (&mut self.nitrate, no3, l.donors[0]),
            (&mut self.ammonium, nh4, l.donors[1]),
        ] {
            let share = if available > 0. {
                taken / available
            } else {
                assert_eq!(taken, 0.);
                0.
            };
            assert!((0.0..=1.).contains(&share));
            let uptake = (*pool * l.access + credit) * share;
            *pool += credit - uptake;
            growth += uptake;
        }
        self.live += growth;
        self.gross += growth;
        for v in [
            self.loose,
            self.live,
            self.nitrate,
            self.ammonium,
            self.active,
        ] {
            assert!(v >= -1e-12 && v.is_finite());
        }
    }
}

#[cfg(test)]
fn check(x: f64, y: f64) {
    assert!((x - y).abs() < 1e-10, "{x} vs {y}");
}

#[test]
fn source_assay() {
    let mut out = BufWriter::new(File::create(std::env::var_os("ASSAY").unwrap()).unwrap());
    writeln!(out,"sample,dose,oxidation,access,fast_n,lag,priority,day,mass_pct,total_n_pct,live_soil,live_native,live_fertilizer,live_straw,gross_soil,gross_straw,active_soil,respired_c").unwrap();
    for line in std::env::var("INPUT").unwrap().lines().skip(1) {
        let mut cols = line.split(',');
        let name = cols.next().unwrap();
        let v: Vec<f64> = cols.map(|x| x.parse().unwrap()).collect();
        let &[cn, initial, dose, end, _, _, _] = v.as_slice() else {
            panic!()
        };
        // mg per g of initial straw. 150 g soil per 1.5 g residue.
        let initial = initial * 10.;
        let native = 10.94 * 0.1;
        let added = dose * 0.1;
        for oxidation in [0., 0.1, 1.] {
            for access in [1., 0.01] {
                for fast_n in [0.71, 0.67, 0.63, 0.55, 0.39] {
                    for lag in [0., 14.] {
                        for priority in [0., 0.25, 0.5, 0.75, 1.] {
                            let composition = Composition {
                                carbon_fraction: 0.44,
                                nitrogen_fraction: 0.44 / cn,
                                fast_c_fraction: 0.39,
                                fast_n_fraction: fast_n,
                                turnover_rate: Some(0.022),
                            };
                            let mut l =
                                Litter::new(composition, Default::default(), cn * initial / 0.44);
                            l.access = access;
                            l.lag = lag;
                            l.priority = priority;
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
                            let mut sources = [Origin::default(); 3];
                            sources[0].nitrate = native;
                            sources[1].ammonium = added;
                            sources[2].loose = initial;
                            n.soil[0].mobile = native + sources[1].nitrate;
                            n.soil[0].ammonium = sources[1].ammonium;
                            let mut prev = 1_f32;
                            let mut respiration = 0.;
                            for day in 1..=30 {
                                let converted = n.soil[0].ammonium * oxidation;
                                n.soil[0].ammonium -= converted;
                                n.soil[0].mobile += converted;
                                for s in &mut sources {
                                    let shift = s.ammonium * oxidation;
                                    s.ammonium -= shift;
                                    s.nitrate += shift;
                                }
                                let next = 1. + ((end / 100.) as f32 - 1.) * (day as f32 / 30.);
                                l.events(
                                    &[Residue::Decay(prev, next)],
                                    1.,
                                    &mut n,
                                    &[],
                                    &mut [],
                                    &mut [],
                                );
                                l.finish("source", None).unwrap();
                                for (i, s) in sources.iter_mut().enumerate() {
                                    s.advance(&l, i == 2);
                                    check(s.total(), [native, added, initial][i]);
                                }
                                let sum =
                                    |f: fn(&Origin) -> f64| sources.iter().map(f).sum::<f64>();
                                check(sum(|s| s.live), l.live_n);
                                check(sum(|s| s.loose), l.fast.n + l.slow.n);
                                check(sum(|s| s.active), n.soil[0].active);
                                check(sum(|s| s.nitrate), n.soil[0].mobile);
                                check(sum(|s| s.ammonium), n.soil[0].ammonium);
                                respiration += l.day.respiration;
                                prev = next;
                                if [7, 14, 30].contains(&day) {
                                    let [a, b, c] = sources;
                                    write!(out, "{name},{dose},{oxidation},{access},{fast_n},{lag},{priority},{day}")
                                    .unwrap();
                                    for x in [
                                        100. * next as f64,
                                        100. * l.n() / initial,
                                        a.live + b.live,
                                        a.live,
                                        b.live,
                                        c.live,
                                        a.gross + b.gross,
                                        c.gross,
                                        a.active + b.active,
                                        respiration,
                                    ] {
                                        write!(out, ",{x:.6}").unwrap();
                                    }
                                    writeln!(out).unwrap();
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    out.flush().unwrap();
}

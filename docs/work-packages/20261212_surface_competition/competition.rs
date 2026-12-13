// Runs only inside the archived recycling assay. All stocks in mg per g
// of initial dry residue (or mg per core for the October comparison).
#[derive(Clone, Copy, Default)]
struct Label {
    surface: Origin,
    soil: f64,
    fixed: f64,
}

impl Label {
    fn total(self) -> f64 {
        self.surface.total() + self.soil + self.fixed
    }
}

struct System {
    litter: Litter,
    n: Species,
    tag: [Label; 3],
    initial: [f64; 3],
    original_straw: f64,
    soil_resp: f64,
    surface_resp: f64,
    dead_c: f64,
    processed: f64,
    previous: f32,
}

impl System {
    fn new(cn: f64, straw: f64, native: f64, fast: f64, priority: f64, lag: f64) -> Self {
        let comp = Composition {
            carbon_fraction: 0.44,
            nitrogen_fraction: 0.44 / cn,
            fast_c_fraction: 0.39,
            fast_n_fraction: fast,
            turnover_rate: Some(0.022),
        };
        let mut litter = Litter::new(comp, Default::default(), cn * straw / 0.44);
        litter.priority = priority;
        litter.lag = lag;
        let mut n = Species {
            id: 1,
            soil: vec![Pool::default()],
            plant: 0.,
            snow: [0.; 2],
            surface: litter.n(),
            stress: 1.,
            flux: Flux::default(),
            opening: 0.,
        };
        n.soil[0].mobile = native;
        let mut tag = [Label::default(); 3];
        tag[0].surface.nitrate = native;
        tag[2].surface.loose = straw;
        Self {
            litter,
            n,
            tag,
            initial: [native, 0., straw],
            original_straw: straw,
            soil_resp: 0.,
            surface_resp: 0.,
            dead_c: 0.,
            processed: 0.,
            previous: 1.,
        }
    }

    fn pulse(&mut self, added: f64, fixed: f64) {
        self.initial[1] += added;
        self.tag[1].fixed += added * fixed;
        self.tag[1].surface.ammonium += added * (1. - fixed);
        self.n.soil[0].ammonium += added * (1. - fixed);
    }

    fn verify(&self) {
        let top = &self.n.soil[0];
        for (source, initial) in self.tag.iter().zip(self.initial) {
            check(source.total(), initial);
            let s = source.surface;
            for v in [
                s.nitrate,
                s.ammonium,
                s.loose,
                s.active,
                s.live,
                source.soil,
                source.fixed,
            ] {
                assert!(v >= -1e-11 && v.is_finite());
            }
        }
        let sum = |f: fn(&Label) -> f64| self.tag.iter().map(f).sum::<f64>();
        check(sum(|v| v.surface.live), self.litter.live_n);
        check(
            sum(|v| v.surface.loose),
            self.litter.fast.n + self.litter.slow.n,
        );
        check(sum(|v| v.surface.active), top.active);
        check(sum(|v| v.surface.nitrate), top.mobile);
        check(sum(|v| v.surface.ammonium), top.ammonium);
        check(sum(|v| v.soil), top.microbial);
        check(
            self.processed,
            self.soil_resp + self.dead_c + top.microbial * 8.,
        );
    }

    fn soil(&mut self, carbon: f64) {
        // Prescribe daily C processed by a separate, N-free soil substrate.
        let top = &mut self.n.soil[0];
        let p = coupled::Parameters {
            gas_rate: 0.,
            ..Default::default()
        };
        let t = coupled::LayerDay {
            temp: 20.,
            water: 6.,
            saturation: 10.,
            carbon_pct: 0.,
            soil_mass: 1.,
            decay: 1.,
            residue: carbon / coupled::RESIDUE_C,
            fresh: 0.,
            live: top.microbial,
            ammonium: top.ammonium,
            nitrate: top.mobile,
        }
        .configured(p);
        check(t.processed_c, carbon);
        let returned = t.turnover * p.turnover_return;
        let share = |take: f64, available: f64| {
            assert!(take >= 0. && take <= available);
            if available > 0. { take / available } else { 0. }
        };
        let fa = share(t.from_nh4, top.ammonium + returned);
        let fnit = share(t.from_no3, top.mobile);
        for v in &mut self.tag {
            let dead = v.soil * p.turnover_rate;
            let s = &mut v.surface;
            s.ammonium += dead * p.turnover_return;
            s.active += dead * (1. - p.turnover_return);
            let a = fa * s.ammonium;
            let b = fnit * s.nitrate;
            s.ammonium -= a;
            s.nitrate -= b;
            v.soil = v.soil - dead + a + b;
        }
        top.ammonium = (top.ammonium + returned) - t.from_nh4;
        top.mobile -= t.from_no3;
        top.active += t.turnover - returned;
        top.microbial = top.microbial - t.turnover + t.from_nh4 + t.from_no3;
        self.processed += carbon;
        self.dead_c += t.turnover * p.microbial_cn;
        self.soil_resp += t.respired_c;
        self.verify();
    }

    fn step(&mut self, next: f32, carbon: f64, oxidation: f64, first: bool) {
        let top = &mut self.n.soil[0];
        let shift = top.ammonium * oxidation;
        top.ammonium -= shift;
        top.mobile += shift;
        for v in &mut self.tag {
            let s = &mut v.surface;
            let shift = s.ammonium * oxidation;
            s.ammonium -= shift;
            s.nitrate += shift;
        }
        if first {
            self.soil(carbon);
        }
        self.litter.events(
            &[Residue::Decay(self.previous, next)],
            1.,
            &mut self.n,
            &[],
            &mut [],
            &mut [],
        );
        self.previous = next;
        self.litter.finish("competition", None).unwrap();
        self.surface_resp += self.litter.day.respiration;
        for (i, v) in self.tag.iter_mut().enumerate() {
            v.surface.advance(&self.litter, i == 2);
        }
        self.verify();
        if !first {
            self.soil(carbon);
        }
    }

    // Set measured mineral N at sampling. This is an explicit boundary
    // between conditioning history and the closed 6-day pulse assay.
    fn condition(&mut self, mineral: f64) {
        for (source, initial) in self.tag.iter_mut().zip(&mut self.initial) {
            let s = &mut source.surface;
            *initial -= s.nitrate + s.ammonium;
            s.nitrate = 0.;
            s.ammonium = 0.;
        }
        self.tag[0].surface.nitrate = mineral;
        self.initial[0] += mineral;
        self.n.soil[0].mobile = mineral;
        self.n.soil[0].ammonium = 0.;
        self.verify();
    }

    fn record(&self, out: &mut BufWriter<File>, key: &str) {
        let b = self.tag[1];
        let s = b.surface;
        let pct = 100. / self.initial[1];
        let mineral = s.nitrate + s.ammonium;
        let nonextract = b.soil + s.active + b.fixed;
        check((s.live + mineral + nonextract) * pct, 100.);
        write!(out, "{key}").unwrap();
        for x in [
            self.litter.n() * 100. / self.original_straw,
            s.live,
            s.live * pct,
            mineral * pct,
            b.soil * pct,
            s.active * pct,
            b.fixed * pct,
            nonextract * pct,
            self.surface_resp,
            self.soil_resp,
            self.n.soil[0].mobile + self.n.soil[0].ammonium,
        ] {
            write!(out, ",{x:.7}").unwrap();
        }
        writeln!(out).unwrap();
    }
}

fn output(name: &str, header: &str) -> BufWriter<File> {
    let path = std::path::PathBuf::from(std::env::var_os("RESULTS").unwrap()).join(name);
    let mut out = BufWriter::new(File::create(path).unwrap());
    writeln!(out,"{header},straw_n_pct,live_fertilizer,surface_pct,mineral_pct,soil_live_pct,active_pct,fixed_pct,nonextract_pct,surface_resp_c,soil_resp_c,mineral_n").unwrap();
    out
}

const RATES: [f64; 6] = [0., 2., 10., 30., 60., 100.];

#[test]
fn colorado() {
    let mut out = output(
        "lab.csv",
        "sample,dose,mass,rate,soil_first,oxidation,priority,fast_n,lag",
    );
    for line in std::env::var("INPUT").unwrap().lines().skip(1) {
        let mut cols = line.split(',');
        let name = cols.next().unwrap();
        let v: Vec<f64> = cols.map(|x| x.parse().unwrap()).collect();
        let &[cn, initial, dose, end, _, _, _] = v.as_slice() else {
            panic!()
        };
        for rate in RATES {
            for first in [false, true] {
                for oxidation in [0., 0.1, 1.] {
                    for priority in [0., 1.] {
                        for fast in [0.39, 0.55, 0.63, 0.67, 0.71] {
                            for lag in [0., 14.] {
                                let mut system = System::new(
                                    cn,
                                    initial * 10.,
                                    10.94 * 0.1,
                                    fast,
                                    priority,
                                    lag,
                                );
                                system.pulse(dose * 0.1, 0.);
                                for day in 1..=30 {
                                    let next = 1. + ((end / 100.) as f32 - 1.) * (day as f32 / 30.);
                                    system.step(next, rate * 0.1, oxidation, first);
                                }
                                system.record(&mut out,&format!("{name},{dose},{end},{rate},{first},{oxidation},{priority},{fast},{lag}"));
                            }
                        }
                    }
                }
            }
        }
    }
    out.flush().unwrap();
}

#[test]
fn october() {
    let mut out = output(
        "core.csv",
        "kg_soil,rate,soil_first,oxidation,priority,fixed,loss_multiplier,conditioning,opening_n_pct,day",
    );
    for kg in [0.2, 0.25, 0.3] {
        for rate in RATES {
            for first in [false, true] {
                for oxidation in [0., 0.1, 1.] {
                    for priority in [0., 1.] {
                        for fixed in [0., 0.5] {
                            for mult in [0.5, 1., 2.] {
                                for history in [0.25, 1.] {
                                    let mut system =
                                        System::new(187., 3.5 * 2.4, 84., 0.71, priority, 0.);
                                    let remaining = |day: f64| 0.734_f64.powf(day / 185.) as f32;
                                    system.litter.params.turnover_rate = 0.022 * history;
                                    for day in 1..=185 {
                                        system.step(remaining(day as f64), 0., 0., false);
                                    }
                                    let before = system.litter.n();
                                    system.condition(10.4 * kg);
                                    system.litter.params.turnover_rate = 0.022;
                                    let opening = system.litter.n() * 100. / system.original_straw;
                                    check(opening, before * 100. / (3.5 * 2.4));
                                    system.surface_resp = 0.;
                                    system.pulse(7.8, fixed);
                                    for day in 1..=6 {
                                        system.step(
                                            remaining(185. + day as f64 * mult),
                                            rate * kg,
                                            oxidation,
                                            first,
                                        );
                                        if [1, 3, 6].contains(&day) && (kg == 0.25 || day == 6) {
                                            system.record(&mut out,&format!("{kg},{rate},{first},{oxidation},{priority},{fixed},{mult},{history},{opening:.5},{day}"));
                                        }
                                    }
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

#[test]
fn winter() {
    let mut out = output(
        "winter.csv",
        "c_per_day,soil_first,priority,winter_n_pct,day",
    );
    for carbon in [0., 0.025, 0.1, 0.25] {
        for first in [false, true] {
            for priority in [0., 1.] {
                let mut system = System::new(110.6, 1., 0., 0.71, priority, 0.);
                system.litter.params.turnover_rate *= 0.25;
                let mut winter = 0.;
                for (period, end) in [(1, 0.8739), (2, 0.7625)] {
                    let start = system.previous;
                    if period == 2 {
                        winter = system.litter.n() * 100.;
                        system.pulse(1., 0.);
                    }
                    for day in 1..=145 {
                        system.step(
                            start + (end - start) * (day as f32 / 145.),
                            carbon,
                            0.1,
                            first,
                        );
                    }
                    if period == 2 {
                        system.record(
                            &mut out,
                            &format!("{carbon},{first},{priority},{winter:.6},290"),
                        );
                    }
                }
            }
        }
    }
    out.flush().unwrap();
}

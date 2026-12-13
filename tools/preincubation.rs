//! Isolated Qiu wheat core. Each N donor carries total and fertilizer-derived N.
//! Fixed assay geometry gives the same numerical values in mg/kg and kg/ha.
#[path = "../src/continuous/wq/coupled.rs"]
mod coupled;
mod dilution;
mod litter;
use litter::{Litter, Trial};

#[derive(Clone, Copy, Default, Debug)]
struct Pool {
    n: f64,
    label: f64,
    // Subset of fertilizer N that has returned from organic pools.
    recycled: f64,
}

impl Pool {
    fn take(&mut self, amount: f64) -> Self {
        assert!(amount >= 0. && amount <= self.n + 1e-10);
        let n = amount.min(self.n);
        let label = if n == self.n {
            self.label
        } else {
            self.label * (n / self.n)
        };
        let recycled = if n == self.n {
            self.recycled
        } else {
            self.recycled * (n / self.n)
        };
        self.recycled -= recycled;
        self.n -= n;
        self.label -= label;
        Self { n, label, recycled }
    }
    fn add(&mut self, p: Self) {
        self.n += p.n;
        self.label += p.label;
        self.recycled += p.recycled;
    }
}

fn measured(n: f64, atom: f64, background: f64) -> Pool {
    Pool {
        recycled: 0.,
        n,
        label: n * (atom - background) / (60.21 - background),
    }
}

struct Core {
    fresh: Pool,
    live: Pool,
    washed: Pool,
    don: Pool,
    nh4: Pool,
    no3: Pool,
    loss: Pool,
    unassigned: f64,
    litter: Litter,
    dry: f64,
    respired: f64,
    dead_c: f64,
    ammonium_share: f64,
    flux: dilution::Daily,
}

impl Core {
    fn new(opening: &str, dose: f64) -> Self {
        let no3 = measured(92.9, 48.59, 0.35);
        let nh4 = measured(1.3, 1.18, 0.69);
        let mut washed = measured(1000., 0.41, 0.37);
        let (live, don) = match opening {
            "empty" => (Pool::default(), Pool::default()),
            "nested" => {
                let live = Pool {
                    n: 60.,
                    label: washed.label,
                    recycled: 0.,
                };
                washed.n -= live.n;
                washed.label = 0.;
                (live, Pool::default())
            }
            "separate" | "dissolved" => (
                Pool {
                    n: 60.,
                    label: 12.,
                    recycled: 0.,
                },
                if opening == "dissolved" {
                    Pool {
                        n: 6.,
                        label: 0.6,
                        recycled: 0.,
                    }
                } else {
                    Pool::default()
                },
            ),
            _ => panic!("unknown starting allocation"),
        };
        // The experiment recovers 94.6 at day zero. The remainder is a
        // measurement difference with no assigned carrier or reaction.
        let unassigned = 94.6 - no3.label - nh4.label - washed.label - live.label - don.label;
        assert!(unassigned >= 0.);
        let dry = dose / coupled::RESIDUE_C;
        let mut litter = Litter::default();
        litter.live_c = 8. * live.n;
        Self {
            fresh: Pool {
                n: dry * 0.0095,
                label: 0.,
                recycled: 0.,
            },
            live,
            washed,
            don,
            nh4,
            no3,
            loss: Pool::default(),
            unassigned,
            litter,
            dry,
            respired: 0.,
            dead_c: 0.,
            ammonium_share: 0.,
            flux: Default::default(),
        }
    }

    fn inventory(&self) -> Pool {
        let mut total = Pool::default();
        for p in [
            self.fresh,
            self.live,
            self.washed,
            self.don,
            self.nh4,
            self.no3,
            self.loss,
        ] {
            assert!(p.n >= 0. && p.label >= 0. && p.label <= p.n + 1e-10);
            assert!(p.recycled >= 0. && p.recycled <= p.label + 1e-10);
            total.add(p);
        }
        assert!((total.label + self.unassigned - 94.6).abs() < 1e-9);
        assert!((self.litter.live_c - 8. * self.live.n).abs() < 1e-9);
        total
    }

    fn carbon(&self) -> f64 {
        self.dry * coupled::RESIDUE_C + self.litter.live_c + self.dead_c + self.respired
    }

    fn day(&mut self, trial: &Trial, rate: f64, delay: f64, oxidation: [f64; 2]) -> [f64; 3] {
        // Turnover-derived DON and any opening soluble pool lose the same
        // fraction. A zero delay routes the full returning half immediately.
        let release = if delay == 0. { 1. } else { 1. / delay };
        let mut dissolved = self.don.take(self.don.n * release);
        dissolved.recycled = dissolved.label;
        self.nh4.add(dissolved);
        let sat = 80. * 0.283 * 1.25 / 0.67;
        let d = coupled::LayerDay {
            temp: 18.,
            water: 0.5 * sat,
            saturation: sat,
            carbon_pct: 1.24,
            soil_mass: 1e6,
            decay: 0.05,
            residue: self.dry,
            fresh: self.fresh.n,
            live: self.live.n,
            ammonium: self.nh4.n,
            nitrate: self.no3.n,
        };
        let now = if delay == 0. { 0.5 } else { 0. };
        let flow = self
            .litter
            .step_with_turnover(&d, trial, rate, now, self.ammonium_share);
        let t = flow.transfer;
        self.dry *= 1. - t.fraction;
        self.respired += t.respired_c;
        self.dead_c += flow.turnover_c;
        let mut dead = self.live.take(t.turnover);
        let gross = dead.label;
        self.washed.add(dead.take(0.5 * dead.n));
        let mut returned = dissolved.label;
        if delay == 0. {
            dead.recycled = dead.label;
            self.nh4.add(dead);
            returned += dead.label;
        } else {
            self.don.add(dead);
        }
        let mineral = self.fresh.take(flow.mineral);
        self.no3.add(mineral);
        self.washed.add(self.fresh.take(flow.active));
        self.live.add(self.fresh.take(flow.direct));
        self.nh4.add(self.fresh.take(flow.excess));
        assert!((d.fresh - self.fresh.n - t.released).abs() < 1e-9);
        let a = self.nh4.take(t.from_nh4);
        let n = self.no3.take(t.from_no3);
        self.live.add(a);
        self.live.add(n);
        let gas = self.no3.take(t.gas);
        self.loss.add(gas);
        let stock = self.nh4.n;
        let oxidized = self.nh4.take(stock * oxidation[0]);
        self.no3.add(oxidized);
        let ammonia = self.nh4.take(stock * oxidation[1]);
        self.loss.add(ammonia);
        self.flux = dilution::Daily {
            n,
            a,
            gas,
            ammonia,
            oxidized,
            mineral,
            excess: flow.excess,
        };
        [gross, returned, a.label + n.label]
    }
}

#[test]
fn opening_and_no_double_count() {
    for state in ["empty", "nested", "separate", "dissolved"] {
        let c = Core::new(state, 1000.);
        c.inventory();
        assert!(c.unassigned > 0.);
        assert_eq!(
            c.live.n + c.washed.n,
            if matches!(state, "empty" | "nested") {
                1000.
            } else {
                1060.
            }
        );
    }
}

#[test]
fn no_straw_delay_preserves_label() {
    let mut c = Core::new("separate", 0.);
    let trial = Trial {
        split: false,
        limit: false,
        net: false,
        flexible: false,
        lignin: 0.,
    };
    let before = c.inventory();
    let [dead, returned, captured] = c.day(&trial, 0.05, 1., [0., 0.]);
    assert_eq!((returned, captured), (0., 0.));
    assert!((dead / 2. - c.don.label).abs() < 1e-12);
    let [_, next, _] = c.day(&trial, 0.05, 1., [0., 0.]);
    assert!((next - dead / 2.).abs() < 1e-12);
    assert!((before.n - c.inventory().n).abs() < 1e-10);
}

fn main() {
    if std::env::args().nth(1).as_deref() == Some("--dilution") {
        return dilution::run();
    }
    let args: Vec<f64> = std::env::args()
        .skip(1)
        .map(|s| s.parse().unwrap())
        .collect();
    let oxidation = [args[0], args[1]];
    println!(
        "mode,opening,rate,delay,dose,day,no3,nh4,live,don,mineral_label,live_label,don_label,washed_excl_live,unassigned,loss_label,turned_label,returned_label,uptake_label"
    );
    for mode in ["base", "split_net"] {
        let split = mode == "split_net";
        let trial = Trial {
            split,
            limit: split,
            net: split,
            flexible: false,
            lignin: 0.12,
        };
        for opening in ["empty", "nested", "separate", "dissolved"] {
            for rate in [0.05, 0.1] {
                for delay in [0., 1., 7.] {
                    for dose in [1000., 2500., 5000.] {
                        let mut c = Core::new(opening, dose);
                        let start = c.inventory();
                        let carbon = c.carbon();
                        for day in 0..=56 {
                            let [turned, returned, uptake] = if day == 0 {
                                [0.; 3]
                            } else {
                                c.day(&trial, rate, delay, oxidation)
                            };
                            assert!((start.n - c.inventory().n).abs() < 1e-9);
                            assert!((carbon - c.carbon()).abs() < 1e-9);
                            println!(
                                "{mode},{opening},{rate},{delay},{dose},{day},{},{},{},{},{},{},{},{},{},{},{turned},{returned},{uptake}",
                                c.no3.n,
                                c.nh4.n,
                                c.live.n,
                                c.don.n,
                                c.no3.label + c.nh4.label,
                                c.live.label,
                                c.don.label,
                                c.washed.label,
                                c.unassigned,
                                c.loss.label
                            );
                        }
                    }
                }
            }
        }
    }
}

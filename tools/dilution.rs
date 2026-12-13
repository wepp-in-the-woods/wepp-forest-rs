//! Additional diagnostics for the isolated pre-incubation replay.
use super::{Core, Pool, Trial};

#[derive(Default)]
pub(super) struct Daily {
    pub n: Pool,
    pub a: Pool,
    pub gas: Pool,
    pub ammonia: Pool,
    pub oxidized: Pool,
    pub mineral: Pool,
    pub excess: f64,
}

// Withdraw only unlabeled N from the original washed stock. The total
// requested over 56 days is well below the opening donor in all cases.
fn supply(core: &mut Core, route: &str, amount: f64) {
    assert!(amount >= 0. && amount <= core.washed.n - core.washed.label);
    core.washed.n -= amount;
    match route {
        "off" => assert_eq!(amount, 0.),
        "nh4" => core.nh4.n += amount,
        "no3" => core.no3.n += amount,
        _ => unreachable!(),
    }
}

pub(super) fn run() {
    let args: Vec<f64> = std::env::args()
        .skip(2)
        .map(|s| s.parse().unwrap())
        .collect();
    let oxidation = [args[0], args[1]];
    println!(
        "mode,opening,rate,delay,native,dose,day,no3,no3_label,nh4,nh4_label,live_label,native_n,straw_no3,straw_nh4,oxidized,oxidized_label,uptake_no3,uptake_no3_label,uptake_nh4,uptake_nh4_label,recaptured_label,returned_label,gas,gas_label,ammonia,ammonia_label"
    );
    for (mode, share) in [
        ("base", 0.),
        ("nh4_25", 0.25),
        ("nh4_50", 0.5),
        ("nh4_75", 0.75),
        ("ammonify", 1.),
        ("split_net", 0.),
    ] {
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
                    for route in ["off", "nh4", "no3"] {
                        for dose in [1000., 2500., 5000.] {
                            let mut c = Core::new(opening, dose);
                            c.ammonium_share = share;
                            let start = c.inventory();
                            let carbon = c.carbon();
                            let native = if route == "off" { 0. } else { args[2] };
                            let mut first = 0.;
                            let initial = c.no3.label + c.nh4.label;
                            for day in 1..=56 {
                                supply(&mut c, route, native);
                                let [_, returned, uptake] = c.day(&trial, rate, delay, oxidation);
                                let x = &c.flux;
                                let recaptured = x.n.recycled + x.a.recycled;
                                first += uptake - recaptured;
                                let mut available = 0.;
                                for p in [c.nh4, c.no3, c.loss] {
                                    available += p.label - p.recycled;
                                }
                                assert!((initial - first - available).abs() < 1e-9);
                                assert!((start.n - c.inventory().n).abs() < 1e-9);
                                assert!((carbon - c.carbon()).abs() < 1e-9);
                                print!("{mode},{opening},{rate},{delay},{route},{dose},{day}");
                                for v in [
                                    c.no3.n,
                                    c.no3.label,
                                    c.nh4.n,
                                    c.nh4.label,
                                    c.live.label,
                                    native,
                                    x.mineral.n,
                                    x.excess,
                                    x.oxidized.n,
                                    x.oxidized.label,
                                    x.n.n,
                                    x.n.label,
                                    x.a.n,
                                    x.a.label,
                                    recaptured,
                                    returned,
                                    x.gas.n,
                                    x.gas.label,
                                    x.ammonia.n,
                                    x.ammonia.label,
                                ] {
                                    print!(",{v}");
                                }
                                println!();
                            }
                        }
                    }
                }
            }
        }
    }
}

#[test]
fn isotope_mixing_and_loss() {
    let mut p = Pool {
        n: 10.,
        label: 8.,
        recycled: 2.,
    };
    let out = p.take(5.);
    assert_eq!((p.label, out.recycled), (4., 1.));
    p.add(Pool {
        n: 5.,
        ..Pool::default()
    });
    assert_eq!((p.label / p.n, p.recycled), (0.4, 1.));
}

#[test]
fn alternate_ion_preserves_source_mass() {
    let trial = Trial {
        split: false,
        limit: false,
        net: false,
        flexible: false,
        lignin: 0.,
    };
    let mut c = Core::new("empty", 1000.);
    let mut alt = Core::new("empty", 1000.);
    alt.ammonium_share = 1.;
    for core in [&mut c, &mut alt] {
        core.day(&trial, 0.05, 0., [0., 0.]);
    }
    assert!(c.flux.mineral.n > 0.);
    assert_eq!(c.flux.mineral.n, alt.flux.excess);
    assert_eq!(c.fresh.n, alt.fresh.n);
    assert_eq!(c.live.n, alt.live.n);
    assert!(alt.no3.label / alt.no3.n > c.no3.label / c.no3.n);
}

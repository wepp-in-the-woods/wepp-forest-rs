//! Calibration screen for the production coupled reaction in the isolated wheat core.
#[path = "../src/continuous/wq/coupled.rs"]
mod coupled;
use coupled::{LayerDay, Parameters};
const NITRATE: &str = include_str!("../docs/work-packages/20261212_nitrate_dilution/qiu.csv");
const RESPIRATION: &str =
    include_str!("../docs/work-packages/20261212_coupled_calibration/respiration.csv");

#[derive(Clone, Copy)]
struct Sample {
    day: usize,
    background: f64,
    n: [f64; 3],
    c: [f64; 3],
    atom: [f64; 3],
}

fn read() -> Vec<Sample> {
    fn row(s: &str) -> Vec<f64> {
        s.split(',').map(|x| x.parse().unwrap()).collect()
    }
    let data: Vec<_> = NITRATE
        .lines()
        .skip(2)
        .zip(RESPIRATION.lines().skip(1))
        .map(|(n, c)| {
            let n = row(n);
            let c = row(c);
            assert_eq!(n[0], c[0]);
            Sample {
                day: n[0] as usize,
                background: c[1],
                n: [n[2], n[4], n[6]],
                c: [c[2], c[3], c[4]],
                atom: [n[3], n[5], n[7]],
            }
        })
        .collect();
    assert_eq!(data.len(), 8);
    data
}

fn simulate(
    p: Parameters,
    obs: &[Sample],
    oxidation: [f64; 2],
    report: Option<&str>,
) -> (f64, usize) {
    let mut penalty = 0.000002
        * ((p.microbial_cn / 8. - 1.).powi(2)
            + (p.turnover_rate / 0.05 - 1.).powi(2)
            + (p.turnover_return - 0.5).powi(2)
            + (p.fresh_retained - 0.2).powi(2)
            + p.ammonium_share.powi(2)
            + (p.gas_rate / 0.08 - 1.).powi(2));
    let mut hits = 0;
    for (i, dose) in [1000., 2500., 5000.].into_iter().enumerate() {
        let sat = 80. * 0.283 * 1.25 / 0.67;
        let dry = dose / coupled::RESIDUE_C;
        let mut d = LayerDay {
            temp: 18.,
            water: 0.5 * sat,
            saturation: sat,
            carbon_pct: 1.24,
            soil_mass: 1e6,
            decay: 0.05,
            residue: dry,
            fresh: dry * 0.0095,
            live: 0.,
            ammonium: 1.3,
            nitrate: 92.9,
        };
        let initial = d.nitrate + d.ammonium + d.fresh;
        let mut inactive = 0.;
        let mut lost = 0.;
        let mut respired = 0.;
        let mut turnover_c = 0.;
        let mut tn = 92.9 * (48.59 - 0.35) / (60.21 - 0.35);
        let mut ta = 1.3 * (1.18 - 0.69) / (60.21 - 0.69);
        let initial_label = tn + ta;
        let (mut tl, mut tr, mut tg) = (0., 0., 0.);
        let mut next = 0;
        for day in 1..=56 {
            let x = d.configured(p);
            let [no3, nh4] = p.supply(x.released, x.turnover);
            let dead = if d.live > 0. {
                tl * x.turnover / d.live
            } else {
                0.
            };
            ta += p.turnover_return * dead;
            tr += (1. - p.turnover_return) * dead;
            let from_a = if d.ammonium + nh4 > 0. {
                ta * x.from_nh4 / (d.ammonium + nh4)
            } else {
                0.
            };
            let from_n = if d.nitrate + no3 > 0. {
                tn * x.from_no3 / (d.nitrate + no3)
            } else {
                0.
            };
            tl += from_a + from_n - dead;
            ta -= from_a;
            tn -= from_n;
            let donor = d.nitrate + no3 - x.from_no3;
            let gas = if donor > 0. { tn * x.gas / donor } else { 0. };
            tg += gas + ta * oxidation[1];
            tn += ta * oxidation[0] - gas;
            ta *= 1. - oxidation[0] - oxidation[1];
            assert!((initial_label - tn - ta - tl - tr - tg).abs() < 1e-9);
            d.residue *= 1. - x.fraction;
            d.fresh -= x.released;
            inactive += p.fresh_retained * x.released + (1. - p.turnover_return) * x.turnover;
            d.live = d.live - x.turnover + x.from_nh4 + x.from_no3;
            d.ammonium = (d.ammonium + nh4) - x.from_nh4;
            d.nitrate = (d.nitrate + no3 - x.from_no3) - x.gas;
            lost += x.gas + d.ammonium * oxidation[1];
            d.nitrate += d.ammonium * oxidation[0];
            d.ammonium *= 1. - oxidation[0] - oxidation[1];
            respired += x.respired_c;
            turnover_c += p.microbial_cn * x.turnover;
            assert!(
                (initial - d.live - d.fresh - d.ammonium - d.nitrate - inactive - lost).abs()
                    < 1e-9
            );
            assert!(
                (dose
                    - d.residue * coupled::RESIDUE_C
                    - respired
                    - turnover_c
                    - p.microbial_cn * d.live)
                    .abs()
                    < 1e-9
            );
            assert!(d.nitrate >= 0. && d.ammonium >= 0. && x.respired_c >= 0.);
            let o = obs[next];
            if o.day == day {
                let total = x.respired_c + o.background;
                let atom = if d.nitrate > 1e-10 {
                    0.35 + 59.86 * tn / d.nitrate
                } else {
                    0.
                };
                for (a, b) in [(d.nitrate, o.n[i]), (total, o.c[i]), (atom, o.atom[i])] {
                    let e = (a / b - 1.).abs();
                    hits += usize::from(e <= 0.5);
                    penalty += (e - 0.499).max(0.).powi(2) + 0.000001 * e * e;
                }
                if let Some(case) = report {
                    println!(
                        "{case},{dose},{day},{},{},{},{},{},{},{},{atom},{tl}",
                        o.n[i],
                        d.nitrate,
                        o.c[i],
                        total,
                        o.c[i] - o.background,
                        x.respired_c,
                        o.atom[i]
                    );
                }
                next += 1;
            }
        }
    }
    (penalty, hits)
}

fn main() {
    let args: Vec<f64> = std::env::args()
        .skip(1)
        .map(|v| v.parse().unwrap())
        .collect();
    let ox = [args[0], args[1]];
    let obs = read();
    let mut state = 93261u64;
    let mut random = || {
        state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
        ((state >> 11) as f64) / (1u64 << 53) as f64
    };
    // One setting for all doses and dates. Fixed seed and explicit bounds.
    let limits = [
        (0.15, 2.),
        (0.2, 0.9),
        (6., 18.),
        (0.005, 0.2),
        (0., 1.),
        (0., 1.),
        (0., 1.),
        (0., 0.3),
    ];
    let params = |v: [f64; 8]| Parameters {
        decay_multiplier: v[0],
        efficiency: v[1],
        microbial_cn: v[2],
        turnover_rate: v[3],
        turnover_return: v[4],
        fresh_retained: v[5],
        ammonium_share: v[6],
        gas_rate: v[7],
    };
    let mut best = [1., 0.4, 8., 0.05, 0.5, 0.2, 0., 0.08];
    let mut score = simulate(params(best), &obs, ox, None);
    let mut candidate = best;
    let mut local = score;
    for j in 0..120000 {
        let restart = j % 1500 == 0;
        let mut test = candidate;
        for (k, (low, high)) in limits.into_iter().enumerate() {
            if restart {
                test[k] = low + random() * (high - low);
            } else if random() < 0.35 {
                let scale = 0.2 * 0.001f64.powf((j % 1500) as f64 / 1500.);
                test[k] = (test[k] + scale * (2. * random() - 1.) * (high - low)).clamp(low, high);
            }
        }
        let value = simulate(params(test), &obs, ox, None);
        if restart || value.0 < local.0 {
            candidate = test;
            local = value;
        }
        if value.0 < score.0 {
            best = test;
            score = value;
        }
    }
    let fitted = best.map(|v| (v * 1e6).round() / 1e6);
    eprintln!("[denitrification.coupled]");
    for (key, value) in [
        "decay_multiplier",
        "efficiency",
        "microbial_cn",
        "turnover_rate",
        "turnover_return",
        "fresh_retained",
        "ammonium_share",
        "gas_rate",
    ]
    .into_iter()
    .zip(fitted)
    {
        eprintln!("{key} = {value:.6}");
    }
    println!(
        "case,dose,day,observed_no3,no3,observed_total_c,total_c,observed_increment_c,residue_c,observed_atom,atom,live_label"
    );
    simulate(Parameters::default(), &obs, ox, Some("default"));
    let result = simulate(params(fitted), &obs, ox, Some("fit"));
    assert_eq!(
        result.1, 72,
        "N, isotope and total C calibration outside 50%"
    );
}

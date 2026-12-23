include!("volume.rs");
include!("check.rs");

fn pulse(
    out: &mut impl std::io::Write,
    name: &str,
    ids: &[usize],
    map: &HashMap<usize, Geometry>,
    crest: f64,
    rise: usize,
    trial: bool,
) {
    let center = 3600 + rise;
    let dt = STEP_SECONDS as f64;
    let mut q: Rates = std::array::from_fn(|i| {
        (crest * (1. - (i * STEP_SECONDS).abs_diff(center) as f64 / rise as f64).max(0.)) as f32
    });
    let amounts = |rates: &Rates| -> Vec<f64> {
        rates
            .windows(2)
            .map(|v| (f64::from(v[0]) + f64::from(v[1])) * 0.5 * dt)
            .collect()
    };
    let mut vol = amounts(&q);
    let input = vol.iter().sum::<f64>();
    let t0 = moments(&q).1;
    let zero = vec![0.; N];
    let mut stock = 0.;
    let start = std::time::Instant::now();
    for id in ids {
        let g = &map[id];
        if trial {
            let mut reach = VolumeReach::default();
            reach.route(g, &mut vol, &zero);
            assert!(reach.cells.iter().all(|v| v.is_finite() && *v >= 0.));
            stock += reach.cells.iter().sum::<f64>();
        } else {
            let mut reach = Reach::default();
            let src =
                Sources::new(&Default::default(), &[&q], SourceSampling::IntervalAverage).unwrap();
            q = reach
                .solve(g, src, &[0.; N], &mut Manning::default())
                .unwrap()
                .0;
            stock += reach.storage;
        }
    }
    let elapsed = start.elapsed().as_micros();
    if !trial {
        vol = amounts(&q);
    }
    assert!(vol.iter().all(|&v| v.is_finite() && v >= 0.));
    let exported = vol.iter().sum::<f64>();
    let lag = if trial {
        vol.iter()
            .enumerate()
            .map(|(i, v)| v * ((i as f64 + 0.5) * dt - t0))
            .sum::<f64>()
            / exported
    } else {
        moments(&q).1 - t0
    };
    let peak = if trial {
        vol.iter().copied().fold(0., f64::max) / dt
    } else {
        moments(&q).2
    };
    let bins: Vec<_> = vol
        .chunks_exact(600 / STEP_SECONDS)
        .map(|b| b.iter().sum::<f64>() / 600.)
        .collect();
    let peak600 = bins.iter().copied().fold(0., f64::max);
    let residual = input - exported - stock;
    let method = if trial { "volume" } else { "endpoint" };
    let rough = map[&ids[0]].rough;
    writeln!(out,"{method},{name},{rough},{crest},{rise},{STEP_SECONDS},{input},{exported},{stock},{residual},{lag},{peak},{peak600},{elapsed}").unwrap();
}
fn main() {
    std::thread::Builder::new()
        .stack_size(128 << 20)
        .spawn(|| {
            check();
            let mut out = std::io::BufWriter::new(std::io::stdout().lock());
            for rough in [0.04, 0.10] {
                let (mut map, path) = deck(rough);
                for trial in [false, true] {
                    for crest in [1., 10., 50.] {
                        for rise in [600, 3600] {
                            for (label, ids) in [
                                ("short", &[609][..]),
                                ("long", &[759][..]),
                                ("outlet", &[916][..]),
                                ("lower", &path[52..]),
                                ("path", &path[..]),
                            ] {
                                pulse(&mut out, label, ids, &map, crest, rise, trial);
                            }
                        }
                    }
                    let length = map[&759].length;
                    for n in [1, 2, 5, 10, 20] {
                        map.get_mut(&759).unwrap().length = length / n as f32;
                        pulse(
                            &mut out,
                            &format!("split{n}"),
                            &vec![759; n],
                            &map,
                            1.,
                            600,
                            trial,
                        );
                    }
                    map.get_mut(&759).unwrap().length = length;
                }
            }
        })
        .unwrap()
        .join()
        .unwrap();
}

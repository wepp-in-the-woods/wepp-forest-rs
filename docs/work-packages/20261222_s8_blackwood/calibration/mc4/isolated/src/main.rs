#![allow(dead_code, unused_variables)]
use std::{collections::HashMap, error::Error};
#[derive(Copy, Clone, Default)]
enum SourceSampling {
    #[default]
    Point,
    IntervalAverage,
}
#[derive(Default)]
struct Hill {
    surface: f32,
}
impl Hill {
    fn distribute(
        &self,
        volume: f32,
        start: usize,
        q: &mut Rates,
        sampling: SourceSampling,
    ) -> Result<(), Box<dyn Error>> {
        assert_eq!(volume, 0.);
        Ok(())
    }
    fn slow(&self) -> f32 {
        0.
    }
}
mod slope {
    pub struct Point {
        pub xinput: f64,
        pub slpinp: f64,
    }
    pub struct SlopeOfe {
        pub points: Vec<Point>,
        pub fwidth: f64,
        pub slplen: f64,
    }
}
struct Section {
    chnn: f64,
    chnz: f64,
    icntrl: i32,
    ienslp: i32,
}
include!("production.rs");

fn deck(rough: f64) -> (HashMap<usize, Geometry>, Vec<usize>) {
    let slp = include_str!("../width.slp")
        .lines()
        .skip(2)
        .collect::<Vec<_>>();
    let chn = include_str!("../pw0.chn")
        .lines()
        .skip(4)
        .collect::<Vec<_>>();
    let struc = include_str!("../pw0.str")
        .lines()
        .skip(1)
        .collect::<Vec<_>>();
    assert_eq!((slp.len(), chn.len(), struc.len()), (945, 3150, 315));
    let mut map = HashMap::new();
    let mut routes = HashMap::<usize, (f64, Vec<usize>)>::new();
    for i in 0..315 {
        let id = i + 602;
        let width = slp[i * 3]
            .split_whitespace()
            .nth(1)
            .unwrap()
            .parse()
            .unwrap();
        let mut info = slp[i * 3 + 1].split_whitespace();
        let count: usize = info.next().unwrap().parse().unwrap();
        let length: f64 = info.next().unwrap().parse().unwrap();
        let points = slp[i * 3 + 2]
            .replace(',', " ")
            .split_whitespace()
            .map(|s| s.parse::<f64>().unwrap())
            .collect::<Vec<_>>();
        assert_eq!(points.len(), 2 * count);
        let plane = slope::SlopeOfe {
            fwidth: width,
            slplen: length,
            points: points
                .chunks_exact(2)
                .map(|x| slope::Point {
                    xinput: x[0],
                    slpinp: x[1],
                })
                .collect(),
        };
        let sec = &chn[i * 10..i * 10 + 10];
        assert_eq!(sec[3], "2");
        let chnz: f64 = sec[7].split_whitespace().next().unwrap().parse().unwrap();
        assert_eq!(sec[8].split_whitespace().next().unwrap(), "0.04");
        let section = Section {
            chnn: rough,
            chnz,
            icntrl: sec[4].parse().unwrap(),
            ienslp: sec[5].parse().unwrap(),
        };
        map.insert(id, make_geometry(&plane, &section));
        let (prior, mut path) = struc[i]
            .split_whitespace()
            .skip(4)
            .take(3)
            .map(|v| v.parse::<usize>().unwrap())
            .filter(|x| *x > 0)
            .map(|x| routes[&x].clone())
            .max_by(|a, b| a.0.total_cmp(&b.0))
            .unwrap_or_default();
        path.push(id);
        routes.insert(id, (prior + length, path));
    }
    let path = routes.remove(&916).unwrap().1;
    assert_eq!(path.len(), 58);
    (map, path)
}
fn moments(q: &Rates) -> (f64, f64, f64, f64) {
    let dt = DT as f64;
    let mut m = 0.;
    let mut v = 0.;
    let mut peak = 0.;
    let mut time = 0.;
    for (i, pair) in q.windows(2).enumerate() {
        let a = pair[0] as f64;
        let b = pair[1] as f64;
        let volume = (a + b) * dt / 2.;
        m += volume * (i as f64) * dt + dt * dt * (a + 2. * b) / 6.;
        v += volume;
        if b > peak {
            peak = b;
            time = (i + 1) as f64 * dt;
        }
    }
    (v, m / v, peak, time)
}
fn run_case(
    out: &mut impl std::io::Write,
    name: &str,
    path: &[usize],
    map: &HashMap<usize, Geometry>,
    crest: f64,
    rise: usize,
) {
    let center = 3600 + rise;
    let mut q: Rates = std::array::from_fn(|i| {
        (crest * (1. - (i * STEP_SECONDS).abs_diff(center) as f64 / rise as f64).max(0.)) as f32
    });
    let (v0, t0, _, _) = moments(&q);
    let mut store = 0.;
    let mut length = 0.;
    for (j, id) in path.iter().enumerate() {
        let g = &map[id];
        let (v1, t1, p1, _) = moments(&q);
        let src =
            Sources::new(&Default::default(), &[&q], SourceSampling::IntervalAverage).unwrap();
        let mut reach = Reach {
            interval: Some(Box::default()),
            ..Reach::default()
        };
        let mut mann = Manning::default();
        let (new, _, _) = reach.solve(g, src, &[0.; N], &mut mann).unwrap();
        assert!(new.iter().all(|v| v.is_finite() && *v >= 0.));
        let (v2, t2, p2, tp) = moments(&new);
        let raw = &reach.interval.as_ref().unwrap().trace;
        let above = raw.iter().zip(new.iter()).filter(|(a, b)| a > b).count();
        let neg = raw.iter().filter(|&&v| v < 0.).count();
        let qref = p1 as f32 / 2.;
        let grid = McGrid::new(g, qref, &mut mann, false);
        let c = g.celerity(qref, g.normal_depth(qref));
        length += g.length as f64;
        store += reach.storage;
        let rough = g.rough;
        let dt = STEP_SECONDS;
        let lag = t2 - t1;
        let offset = tp - center as f64;
        let cumulative = t2 - t0;
        let balance = v0 - v2 - store;
        let order = j + 1;
        writeln!(out,"{name},{crest},{rise},{rough},{dt},{order},{id},{},{},{},{},{length},{qref},{c},{},{},{},{},{},{},{above},{neg},{p1},{p2},{offset},{lag},{cumulative},{v0},{v1},{v2},{store},{balance}",g.width,g.focal,g.slope,g.length,grid.n,grid.tk,grid.cx,grid.c1,grid.c2,grid.c3).unwrap();
        if name == "short" && rise == 600 && dt == 600 && crest == 1. {
            eprintln!(
                "n={rough} input={:?} raw={:?} accepted={:?}",
                &q[5..11],
                &raw[5..11],
                &new[5..11]
            );
        }
        q = new;
    }
}
fn main() {
    std::thread::Builder::new()
        .stack_size(128 * 1024 * 1024)
        .spawn(|| {
            let stdout = std::io::stdout();
            let mut out = std::io::BufWriter::new(stdout.lock());
            for rough in [0.04, 0.10] {
                let (mut map, path) = deck(rough);
                if std::env::args().nth(1).as_deref() == Some("--split") {
                    let length = map[&759].length;
                    for parts in [1, 2, 5, 10, 20] {
                        map.get_mut(&759).unwrap().length = length / parts as f32;
                        run_case(
                            &mut out,
                            &format!("split{parts}"),
                            &vec![759; parts],
                            &map,
                            1.,
                            600,
                        );
                    }
                    continue;
                }
                for peak in [1., 10., 50.] {
                    for rise in [600, 3600] {
                        for (label, ids) in [
                            ("short", &[609][..]),
                            ("long", &[759][..]),
                            ("outlet", &[916][..]),
                            ("lower", &path[52..]),
                            ("path", &path[..]),
                        ] {
                            run_case(&mut out, label, ids, &map, peak, rise);
                        }
                    }
                }
            }
        })
        .unwrap()
        .join()
        .unwrap();
}

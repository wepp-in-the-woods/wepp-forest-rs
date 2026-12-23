use openwepp_input_contract::parsers::soil::parse_soil;
use std::io::{BufWriter, Write};
use std::time::Instant;
type Writer = BufWriter<std::fs::File>;
fn file(tag: &str, header: &str) -> Writer {
    let mut f = BufWriter::new(
        std::fs::File::create(format!(
            "../results/{tag}_{}.csv",
            if DISTRIBUTED { "D" } else { "S" }
        ))
        .unwrap(),
    );
    writeln!(f, "{header}").unwrap();
    f
}
fn col(wet: bool) -> Column {
    let (b, k, fc, sat) = if wet {
        (1.5, 47.63 / 24., 0.26, 0.)
    } else {
        (1.3, 168., 0.25, 0.84)
    };
    let input = format!(
        "7778\nCoweeta\n1 0\n'Coweeta' 'SL' 1 0.23 {sat} 4702762 0.007896 3.5\n914 {b} {k} 1 {fc} .05 60 22 3.5 23.3 0\n1 10000 0\n"
    );
    let mut c = Column::new(&parse_soil(&input, Default::default()).unwrap(), 0, true).unwrap();
    if wet {
        for l in &mut c.layers {
            l.st = 0.;
        }
    }
    c
}
fn resize(l: &mut Layer, dz: f32) {
    let r = dz / l.dz;
    l.fc *= r;
    l.ul *= r;
    l.threshold *= r;
    l.st *= r as Depth;
    l.dz = dz;
}
fn make(wet: bool, z: usize, split: usize, refine: usize) -> Column {
    let mut c = col(wet);
    if z == 914 {
        let height = c.layers.iter().map(|l| l.dz).sum::<f32>();
        let l = c.layers.last_mut().unwrap();
        resize(l, l.dz - (height - 0.914));
    }
    if split != 100 {
        resize(&mut c.layers[0], split as f32 / 1000.);
        resize(&mut c.layers[1], (200 - split) as f32 / 1000.);
    }
    // Refine below the fixed receiving zone to leave soil entry unaltered.
    if refine > 1 {
        let other = c.layers.split_off(2);
        for mut l in other {
            let width = l.dz / refine as f32;
            resize(&mut l, width);
            for _ in 0..refine {
                c.layers.push(l.clone())
            }
        }
    }
    c
}
#[derive(Clone, Copy)]
struct Curve {
    sec: bool,
    b: f64,
    he: f64,
    wp: f64,
    dz: f64,
    ts: f64,
    k: f64,
    ul: f64,
}
impl Curve {
    fn new(l: &Layer, p: f64) -> Self {
        let dz = l.dz as f64;
        let wp = l.wp as f64;
        let fc = wp + l.fc as f64 / dz;
        let ts = wp + l.ul as f64 / dz;
        assert!(wp > 0. && wp < fc && fc < ts && l.ice == 0.);
        let b = (1500. / p).ln() / (fc / wp).ln();
        Self {
            sec: false,
            dz,
            wp,
            ts,
            b,
            k: l.frost_k as f64,
            ul: l.ul as f64,
            he: p / 9.80665 * (ts / fc).powf(-b),
        }
    }
    fn average(self, low: f64, high: f64) -> f64 {
        if high <= self.he {
            return self.k;
        }
        let p = 2. + 3. / self.b;
        if high == low {
            return self.k * (self.he / low).powf(p);
        }
        let middle = low.max(self.he);
        let integral = (middle - low)
            + middle
                * (self.he / middle).powf(p)
                * (-((1. - p) * ((high - middle) / middle).ln_1p()).exp_m1())
                / (p - 1.);
        self.k * integral / (high - low)
    }
    fn sat(self, v: f64) -> f64 {
        (self.wp + v.min(self.ul).max(0.) / self.dz) / self.ts
    }
    fn head(self, v: f64) -> f64 {
        -self.he * self.sat(v).powf(-self.b)
    }
    fn k(self, v: f64) -> f64 {
        self.k * self.sat(v).powf(2. * self.b + 3.)
    }
}
// Positive down. Heads for excess and roundoff-limited endpoints use the nearest
// physical endpoint, never change mass. K frozen only over this face update.
fn face(a: Curve, b: Curve, x: f64, y: f64, dt: f64) -> f64 {
    let (ka, kb) = if a.sec {
        let left = -a.head(x);
        let right = -b.head(y);
        let low = left.min(right);
        let high = left.max(right);
        (a.average(low, high), b.average(low, high))
    } else {
        (a.k(x), b.k(y))
    };
    if ka == 0. || kb == 0. {
        return 0.;
    }
    let conduct = dt / (0.5 * a.dz / ka + 0.5 * b.dz / kb);
    let distance = (a.dz + b.dz) * 0.5;
    let demand = |u: f64| conduct * (distance + (a.head(x - u) - b.head(y + u)));
    let free = demand(0.);
    if free == 0. {
        return 0.;
    }
    let bound = if free > 0. {
        x.min((b.ul - y).max(0.))
    } else {
        -y.min((a.ul - x).max(0.))
    };
    if bound == 0. {
        return 0.;
    }
    let mut lo = 0.;
    let mut hi = free.abs().min(bound.abs());
    let sign = free.signum();
    let residual = |t: f64| sign * demand(sign * t) - t;
    if residual(hi) >= 0. {
        return sign * hi;
    }
    // Bracket the unique monotone root to one unit roundoff in layer water scale.
    let tol = f64::EPSILON * (a.ul + b.ul);
    while hi - lo > tol {
        let mid = (lo + hi) * 0.5;
        if residual(mid) > 0. {
            lo = mid;
        } else {
            hi = mid;
        }
    }
    sign * ((lo + hi) * 0.5)
}
fn grad(c: &mut Column, input: Depth, curves: &[Curve], dt: f64) {
    let top = input * c.layers[0].dz as Depth / (c.layers[0].dz as Depth + c.layers[1].dz as Depth);
    c.layers[0].st += top;
    c.layers[1].st += input - top;
    // Downward-only deep loss at the original WEPP daily availability rate.
    let end = c.layers.len() - 1;
    let l = &mut c.layers[end];
    let k = c.bottom.conductivity(l, true) as Depth;
    let sep = (86400. * k).min((l.st - l.fc as Depth).max(0.)) * (dt / 86400.) as Depth;
    l.st -= sep;
    if let Some(log) = &mut c.flows {
        if sep > 0. {
            log.push(Flow::Down(end, sep as f64))
        }
    }
    for i in (0..end).rev() {
        let x = c.layers[i].st;
        let y = c.layers[i + 1].st;
        let v = face(curves[i], curves[i + 1], x as f64, y as f64, dt) as Depth;
        c.layers[i].st -= v;
        c.layers[i + 1].st += v;
        if let Some(log) = &mut c.flows {
            if v > 0. {
                log.push(Flow::Down(i, v as f64))
            } else if v < 0. {
                log.push(Flow::Up(i + 1, -v as f64))
            }
        }
    }
}
fn curves(c: &Column, k: &str) -> Vec<Curve> {
    if k.starts_with("head") || k == "sec33" {
        c.layers
            .iter()
            .map(|l| Curve {
                sec: k == "sec33",
                ..Curve::new(l, if k == "head10" { 10. } else { 33. })
            })
            .collect()
    } else {
        vec![]
    }
}
fn vertical(c: &mut Column, k: &str, input: Depth, n: usize, h: &[Curve]) {
    if k == "control" && n == 1 {
        c.percolate(input).unwrap();
        return;
    }
    for _ in 0..n {
        if h.is_empty() {
            c.timing(input / n as Depth, k, n);
        } else {
            grad(c, input / n as Depth, h, 3600. / n as f64);
        }
    }
}
fn drain(c: &mut Column, k: &str, fin: Depth, s: f32, l: f32) -> (Depth, Depth, Depth) {
    if k == "chain" {
        c.chain(fin, s, l, None)
    } else {
        c.drain_hourly(fin, s, l, None)
    }
}
const KINDS: [&str; 9] = [
    "control", "surface", "forward", "chain", "hourcap", "internal", "head33", "head10", "sec33",
];
const TRIALS: [&str; 5] = ["control", "hourcap", "head33", "head10", "sec33"];
const LEDGER: &str = "case,rule,depth,split,n,refine,hour,layer,dz,opening,direct,down,up,back,capacity,fc,threshold,prelat,sat,eligible,debit,overflow,closing,deep,substeps";
fn step(
    c: &mut Column,
    k: &str,
    x: Depth,
    n: usize,
    h: &[Curve],
    fin: Depth,
    s: f32,
    len: f32,
    log: Option<(&mut Writer, &str)>,
) -> (f64, f64, f64, usize, f64) {
    let mut opening = vec![];
    if log.is_some() {
        opening = c.layers.iter().map(|l| l.st as f64).collect()
    }
    c.flows.as_mut().unwrap().clear();
    vertical(c, k, x, n, h);
    let mut pre = vec![];
    let marker = c.flows.as_ref().unwrap().len();
    if log.is_some() {
        pre = c.layers.iter().map(|l| l.st as f64).collect()
    }
    let (lat, ret, tile) = drain(c, k, fin, s, len);
    assert_eq!(tile, 0.);
    let mut donor = 0;
    let mut deep = 0.;
    let end = c.layers.len() - 1;
    for f in c.flows.as_ref().unwrap() {
        match *f {
            Flow::Lateral(i, _) if donor == 0 => donor = i + 1,
            Flow::Down(i, m) if i == end => deep += m,
            _ => (),
        }
    }
    let min = c
        .layers
        .iter()
        .map(|l| l.st as f64)
        .fold(f64::INFINITY, f64::min);
    assert!(min >= 0. && lat.is_finite() && ret.is_finite());
    if let Some((w, id)) = log {
        let mut rows = vec![[0.; 4]; end + 1];
        for (j, f) in c.flows.as_ref().unwrap().iter().enumerate() {
            match *f {
                Flow::Down(i, m) => rows[i][0] += m,
                Flow::Up(i, m) => {
                    rows[i][if j < marker { 1 } else { 2 }] += m;
                    if j >= marker {
                        pre[i] = c.layers[i].ul as f64;
                        pre[i - 1] = (pre[i - 1] as Depth + m as Depth) as f64;
                    }
                }
                Flow::Lateral(i, m) => rows[i][3] += m,
                _ => (),
            }
        }
        let z = c.layers[0].dz as f64 + c.layers[1].dz as f64;
        for (i, l) in c.layers.iter().enumerate() {
            let [down, up, back, debit] = rows[i];
            let direct = if k == "surface" {
                if i == 0 { x as f64 } else { 0. }
            } else if i < 2 {
                x as f64 * l.dz as f64 / z
            } else {
                0.
            };
            let supported =
                |j: usize| j == end || pre[j + 1] as Depth >= c.layers[j + 1].ul as Depth;
            let ok = if k == "chain" {
                (i..=end).all(supported)
            } else {
                supported(i)
            };
            let eligible = ok && pre[i] as Depth >= l.threshold as Depth;
            let overflow = if i == 0 { ret as f64 } else { 0. };
            writeln!(w,"{id},{},{},{},{direct},{down},{up},{back},{},{},{},{},{},{},{debit},{overflow},{},{},{n}",i+1,l.dz,opening[i],l.ul,l.fc,l.threshold,pre[i],pre[i]/l.ul as f64,eligible as usize,l.st,if i==end{deep}else{0.}).unwrap();
        }
    }
    (lat as f64, ret as f64, deep, donor, min)
}
fn schedule(tag: &str, hour: usize) -> (Depth, Depth) {
    match tag {
        "drain" => (0., 0.),
        "steady" if hour <= 360 => (0.001, 0.024),
        "steady" => (0., 0.),
        "wet_hour" => (0.002, 0.048),
        "wet_day" => (0.002 / 24., 0.002),
        "wet_pulse" => (if (hour - 1) % 24 == 0 { 0.002 } else { 0. }, 0.002),
        _ => unreachable!(),
    }
}
fn trial(
    w: &mut Writer,
    ledger: &mut Writer,
    tag: &str,
    k: &str,
    z: usize,
    split: usize,
    n: usize,
    refine: usize,
    record: bool,
) {
    let mut c = make(tag != "drain", z, split, refine);
    let curves = curves(&c, k);
    c.flows = Some(vec![]);
    let run = format!("{tag},{k},{z},{split},{n},{refine}");
    let hours = match tag {
        "steady" => 480,
        "drain" => 720,
        _ => 3000,
    };
    let initial = stock(&c);
    let (
        mut input,
        mut lat,
        mut ret,
        mut deep,
        mut first,
        mut donor,
        mut five,
        mut last,
        mut rec,
        mut maxerr,
        mut shallow,
    ) = (0., 0., 0., 0., 0, 0, 0., 0., 0., 0.0f64, 0.);
    let mut max_excess = 0.0f64;
    let mut recstart = 0.;
    let mut half = 0;
    for t in 1..=hours {
        let (x, fin) = schedule(tag, t);
        let id = if record {
            format!("{run},{t}")
        } else {
            String::new()
        };
        let trace = if record {
            Some((&mut *ledger, id.as_str()))
        } else {
            None
        };
        let (a, b, d, j, _) = step(&mut c, k, x, n, &curves, fin, 0.4, 15., trace);
        if a > 0. && first == 0 {
            first = t;
            donor = j;
        }
        if t <= 120 {
            five += a
        }
        if t > hours - 24 {
            last += a
        }
        if tag == "steady" && t > 360 {
            rec += a;
        }
        if tag == "steady" && t == 360 {
            recstart = a
        }
        if t > 360 && a <= recstart / 2. && half == 0 && recstart > 0. {
            half = t - 360;
        }
        input += x as f64;
        lat += a;
        ret += b;
        deep += d;
        if j == 1
            && c.flows
                .as_ref()
                .unwrap()
                .iter()
                .all(|v| !matches!(v,Flow::Lateral(i,_) if *i>0))
        {
            shallow += a;
        }
        let err = initial + input - stock(&c) - lat - ret - deep;
        maxerr = maxerr.max(err.abs());
        for layer in &c.layers {
            max_excess = max_excess.max(layer.st as f64 - layer.ul as f64);
        }
    }
    let closing = stock(&c);
    let residual = initial + input - closing - lat - ret - deep;
    writeln!(w,"{run},{hours},{},{first},{donor},{initial},{input},{lat},{ret},{deep},{closing},{five},{last},{rec},{recstart},{half},{shallow},{residual},{maxerr},{max_excess}",n*hours).unwrap();
}
#[test]
fn campaigns() {
    let mut w = file(
        "summary",
        "case,rule,depth,split,n,refine,hours,steps,onset,first_donor,initial,input,lateral,return,deep,closing,first5,last24,recession,at360,half_hours,shallow,residual,max_error,max_excess",
    );
    let mut ledger = file("layers", LEDGER);
    for split in [50, 100, 150] {
        for k in KINDS {
            let ns: &[usize] = if TRIALS.contains(&k) {
                &[1, 4, 16, 64, 256]
            } else {
                &[1]
            };
            for &n in ns {
                // Compare all time levels on the same 360 h supply plus 120 h recession.
                trial(&mut w, &mut ledger, "steady", k, 914, split, n, 1, true);
            }
        }
    }
    for k in TRIALS {
        for refine in [2, 4, 8] {
            for n in [1, 16, 64] {
                trial(&mut w, &mut ledger, "steady", k, 914, 100, n, refine, false);
            }
        }
        for z in [914, 1000] {
            for tag in ["drain", "wet_hour", "wet_day", "wet_pulse"] {
                for n in [1, 16, 64] {
                    trial(&mut w, &mut ledger, tag, k, z, 100, n, 1, false);
                }
            }
        }
    }
}

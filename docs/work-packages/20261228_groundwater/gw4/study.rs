//! Offline GW4 driver. The first line is length, width and unique hill area.
//! Remaining rows are dates followed by 24 hourly m³ from the D6 observer.
#[path = "../../../../src/groundwater.rs"]
mod groundwater;
use groundwater::{Aquifer, Reach, intervals};
use std::io::{self, BufRead, Write};

fn main() {
    let mut lines = io::stdin().lock().lines().map(Result::unwrap);
    let args = lines.next().unwrap();
    let mut numbers = args.split(',').map(|a| a.parse::<f64>().unwrap());
    let (l, w, a) = (
        numbers.next().unwrap(),
        numbers.next().unwrap(),
        numbers.next().unwrap(),
    );
    let depth: f64 = std::env::args().nth(1).unwrap().parse().unwrap();
    let reach = Reach::new(l, w, depth, 10., 0.8).unwrap();
    let common = Aquifer::new(a, 1. / 6.).unwrap();
    let mut b = common.initial(0.).unwrap();
    let mut s = reach.initial(0.).unwrap();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in lines {
        let (date, values) = line.split_once(',').unwrap();
        let hill = values.split(',').map(|x| x.parse::<f64>().unwrap()).sum();
        let mut d = reach.open(s).unwrap();
        let q = d.local_m3();
        assert_eq!(intervals(q).sum::<f64>(), q);
        for _ in 0..24 {
            d.drain_hour(&mut 0., 0.).unwrap();
        }
        let r = d.close(hill).unwrap();
        let f = common.advance(b, std::slice::from_ref(&r)).unwrap();
        assert_eq!(intervals(f.gain).sum::<f64>(), f.gain);
        s = r.closing;
        b = f.closing;
        writeln!(
            out,
            "{date},{hill},{q},{},{},{},{},{},{b}",
            r.spring,
            r.seepage,
            s.shallow(),
            s.pending(),
            f.gain
        )
        .unwrap();
    }
}

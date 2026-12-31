// Independent projection from the pinned GW3 Forest reader.
use openwepp_input_contract::parsers::hbp::recharge;
use std::{
    env, fs,
    io::{self, Write},
};

fn main() {
    let args: Vec<_> = env::args().collect();
    let hill = args[2].parse().unwrap();
    let data = fs::read(&args[1]).unwrap();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for d in recharge::read(&data, hill).unwrap() {
        let mut masses = [0.; 5];
        let mut surface = 0.;
        let mut kind = u8::from(d.lateral_m3 > 0. || d.tile_m3 > 0.);
        if let Some(e) = d.event {
            kind = 2;
            surface = e.surface_m3;
            for row in e.intervals {
                for (a, m) in masses.iter_mut().zip(&row[1..]) {
                    *a += m;
                }
            }
        }
        write!(out, "{},{},{}", d.year, d.julian, kind).unwrap();
        for x in [surface, d.lateral_m3, d.tile_m3, d.bottom_drainage_m3]
            .into_iter()
            .chain(masses)
        {
            write!(out, ",{x}").unwrap();
        }
        writeln!(out).unwrap();
    }
}

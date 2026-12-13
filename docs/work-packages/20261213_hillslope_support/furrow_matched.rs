//! Read the scratch IR_IN/IR_OUT traces for P2 and check the production solver.
//! Compile with rustc from the package instructions. No deck runs in cargo test.
#[path = "../../../src/continuous/furrow.rs"]
mod furrow;
#[path = "../../../src/infiltration.rs"]
mod infiltration;
#[allow(dead_code)]
#[path = "../../../src/continuous/portable.rs"]
mod portable;

use std::{env, fs, path::PathBuf};

fn main() {
    let root = PathBuf::from(env::args_os().nth(1).expect("observed replay directory"));
    println!("case,ofe,year,day,ks_m_s,sm_m,dtheta,friction,deficit_m,applied_m,runoff_m,peak_m_s");
    for case in ["furrow-fixed", "furrow-depletion", "furrow-both"] {
        let dir = root.join(case);
        let water = fs::read_to_string(dir.join("output/H2.wat.dat")).unwrap();
        let mut dates = water.lines().filter_map(|line| {
            let f: Vec<_> = line.split_whitespace().collect();
            (f.first() == Some(&"1") && f[18].parse::<f32>().unwrap() > 0.)
                .then(|| (f[0], f[2], f[1]))
        });
        let mut input = Vec::new();
        for line in fs::read_to_string(dir.join("log")).unwrap().lines() {
            let mut words = line.split_whitespace();
            let tag = words.next();
            let values = || words.map(|s| s.parse::<f32>().unwrap()).collect::<Vec<_>>();
            match tag {
                Some("IR_IN") => input = values(),
                Some("IR_OUT") => {
                    let (ofe, year, day) = dates.next().unwrap();
                    let field = furrow::Field {
                        length: 135.9,
                        width: input[0],
                        ks: input[1],
                        sm: input[2],
                        dtheta: input[3],
                        ridge: input[4],
                        slope: input[5],
                        friction: input[6],
                    };
                    let fixed = day == "180";
                    let supply = furrow::Supply {
                        flow: if fixed { 0.001 } else { 0.003 },
                        start: 0.,
                        duration: 3600.,
                        deficit: (!fixed).then_some(input[10]),
                    };
                    let e = field.irrigate(supply).unwrap();
                    let native = values();
                    assert_eq!(
                        [e.applied, e.runoff, e.peak],
                        [native[0], native[2], native[3]],
                        "{case} day {day}"
                    );
                    if e.runoff > 0. {
                        assert_eq!(e.duration, native[4]);
                        assert!((e.applied - e.runoff - native[1]).abs() < 1e-8);
                    }
                    println!(
                        "{case},{ofe},{year},{day},{},{},{},{},{},{},{},{}",
                        field.ks,
                        field.sm,
                        field.dtheta,
                        field.friction,
                        input[10],
                        e.applied,
                        e.runoff,
                        e.peak
                    );
                    input.clear();
                }
                _ => {}
            }
        }
        assert!(dates.next().is_none());
    }
}

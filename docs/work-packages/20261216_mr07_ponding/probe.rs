//! Historical MR-07 control for 0b6db4e. See package.md for the build command.
//! This deliberately starts a fresh solve after midnight to measure the reset.
use wepp_forest_rs::event::{Row, solve_plane};

const KS_M_S: f32 = 1e-6;
const RAIN_M_S: f32 = 0.080 / 3600.;
const STEP_S: usize = 60;
const MIDNIGHT_S: usize = 1800; // seconds after 23:30
const END_S: usize = 3600;

fn solve(duration_s: usize, suction_m: f32, depression_m: f32) -> Vec<Row> {
    // Explicit boundaries prevent GRNA's duration-dependent grid from
    // changing the forcing intervals between the full and half solves.
    let shape: Vec<_> = (STEP_S..=duration_s)
        .step_by(STEP_S)
        .map(|s| (s as f32, RAIN_M_S))
        .collect();
    // Nonbinding 2 m storage, no percolation or interception. Unit length
    // and alpha affect only QINF, which is outside the excess comparison.
    solve_plane(
        &shape,
        duration_s as f32,
        KS_M_S,
        suction_m,
        2.,
        0.,
        0.,
        depression_m,
        1.,
        1.,
    )
    .unwrap()
    .0
}

fn at(rows: &[Row], seconds: usize) -> Row {
    *rows.iter().find(|r| r.time == seconds as f32).unwrap()
}

fn main() {
    println!("case,elapsed_s,continuous_excess_mm,fresh_excess_mm");
    for (case, suction_m, depression_m) in [
        ("ponding", 0.010, 0.),
        ("constant_capacity", 0., 0.),
        ("one_mm_store", 0., 0.001),
    ] {
        let full = solve(END_S, suction_m, depression_m);
        let first = solve(MIDNIGHT_S, suction_m, depression_m);
        let second = solve(END_S - MIDNIGHT_S, suction_m, depression_m);
        let midnight = at(&full, MIDNIGHT_S);
        assert!(midnight.ponding_periods > 0 && midnight.excess > 0.);
        let base = at(&first, MIDNIGHT_S);
        assert_eq!(midnight.excess, base.excess);
        for end in [MIDNIGHT_S, MIDNIGHT_S + STEP_S, END_S] {
            let whole = f64::from(at(&full, end).excess);
            let split = f64::from(base.excess) + f64::from(at(&second, end - MIDNIGHT_S).excess);
            println!("{case},{end},{:.6},{:.6}", whole * 1000., split * 1000.);
        }
    }
}

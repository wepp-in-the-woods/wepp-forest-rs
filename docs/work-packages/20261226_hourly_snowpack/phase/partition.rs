// Compile alongside the unmodified Forest phase module in scratch.
#![allow(dead_code)]
mod phase;
use std::io::{self, BufRead};

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let (air, dew) = line.split_once(' ').unwrap();
        let f = phase::snow_fraction(air.parse().unwrap(), dew.parse().unwrap(), 0.).unwrap();
        println!("{f}");
    }
}

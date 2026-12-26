// Isolated weather replay. The script supplies the original temperature
// functions without the run-file adapter, using actual station ordinals.
#![allow(dead_code)]
use std::io::{self, Read, Write};
#[path = "../../../../src/continuous/phase.rs"]
mod phase;
#[path = "../../../../src/continuous/portable.rs"]
mod portable;
#[path = "../../../../src/continuous/snow_radiation.rs"]
mod snow_radiation;
#[path = "../../../../src/continuous/solar.rs"]
mod solar;

fn main() -> io::Result<()> {
    let mut data = Vec::new();
    io::stdin().read_to_end(&mut data)?;
    // One continuous interval per invocation, 9 daily inputs + hourly air/dew.
    const WIDTH: usize = 9 + 48;
    assert_eq!(data.len() % (WIDTH * 8), 0);
    let rows: Vec<[f64; WIDTH]> = data
        .chunks_exact(WIDTH * 8)
        .map(|a| {
            std::array::from_fn(|i| f64::from_le_bytes(a[i * 8..i * 8 + 8].try_into().unwrap()))
        })
        .collect();
    let days: Vec<_> = rows
        .iter()
        .map(|r| Day {
            low: r[2],
            high: r[3],
            wet: r[4] > 0.,
            daylight: daylight_hours(r[0], r[1] as usize),
        })
        .collect();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (row, curve) in rows.iter().zip(smooth(&days)) {
        let [lat, j, lo, hi, _, sun, dew, min, max, ..] = *row;
        let geo = solar::geometry(lat as f32, 0., 0.);
        let sky = solar::sunmap((sun / 0.04184) as f32, j as i32, geo);
        let rad = snow_radiation::Radiation::day(j as i32, geo.radlat, sun, sky).unwrap();
        let pair = phase::Humidity::RelativePct { min, max };
        for (h, temp) in curve.into_iter().enumerate() {
            let air = f64::from(temp);
            let observed = f64::from(row[9 + h] as f32);
            let incoming = |t, d| rad.incident(h, t, d, 0.).1;
            let h4 = |t| pair.dew_point(t, lo, hi).unwrap();
            let instant = incoming(observed, row[33 + h]);
            let sw = rad.shortwave_w_m2[h];
            for v in [
                air,
                sky.rpoth_mj_m2.into(),
                sky.cloud_fraction.into(),
                rad.cloud,
                sw,
                instant,
                incoming(air, dew),
                incoming(air, h4(air)),
                incoming(observed, h4(observed)),
                incoming(observed, dew),
                h4(air),
                h4(observed),
            ] {
                out.write_all(&v.to_le_bytes())?;
            }
        }
    }
    out.flush()
}

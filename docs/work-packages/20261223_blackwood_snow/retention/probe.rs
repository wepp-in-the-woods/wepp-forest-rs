// Included only in the scratch copy of continuous/winter.rs.
// Each process runs one station, one OFE and one hydrology mode.
use std::io::{BufWriter, Write};

struct Diagnostics {
    dates: std::collections::BTreeMap<i32, [f64; 5]>,
    copies: [Snow; 4],
    file: BufWriter<std::fs::File>,
}

impl Diagnostics {
    fn new() -> Self {
        let mut dates = std::collections::BTreeMap::new();
        for line in std::fs::read_to_string("starts.txt").unwrap().lines() {
            let mut f = line.split_whitespace();
            let key = f.next().unwrap().parse().unwrap();
            let values = std::array::from_fn(|_| f.next().unwrap().parse().unwrap());
            assert!(f.next().is_none() && dates.insert(key, values).is_none());
        }
        Self {
            dates,
            copies: Default::default(),
            file: BufWriter::new(std::fs::File::create_new("hours.bin").unwrap()),
        }
    }
}

thread_local! {
    static DIAG: std::cell::RefCell<Diagnostics> =
        std::cell::RefCell::new(Diagnostics::new());
}

impl Snow {
    pub(super) fn step(
        &mut self,
        day: &Day,
        j: i32,
        sky: SunmapResult,
        latitude: f32,
        cover: f32,
        params: &SnowParams,
        input: Input,
        trace: bool,
        first_day: bool,
        frost_hour: impl FnMut(f32, f32, f32, Depth, Depth),
    ) -> Result<WinterRelease, String> {
        DIAG.with_borrow_mut(|diag| {
            let key = day.year * 1000 + j;
            if let Some(&[kind, swe, depth, density, age]) = diag.dates.get(&key) {
                // The first run supplies its own RST daily anchor. The others
                // receive that same full-precision opening state from its log.
                assert!(input.air.is_some() && self.depth > 0.);
                let (d, rho, days) = if depth.is_nan() {
                    (self.depth, self.density, self.age)
                } else {
                    (depth as Depth, density as Depth, age as u32)
                };
                if kind == 4. {
                    let mut wet = Snow {
                        depth: d,
                        density: rho,
                        age: days,
                        ..Default::default()
                    };
                    wet.measured(
                        day,
                        j,
                        sky,
                        latitude,
                        cover,
                        params,
                        input.clone(),
                        false,
                        first_day,
                        |_, _, _, _, _| {},
                        4,
                        &mut diag.file,
                    )?;
                } else {
                    assert!(input.hourly.iter().all(|&x| x == 0.));
                    // One-day numerical branch checks on the RST daily control.
                    // Use the dry day at Ward, preserving its radiation and wind.
                    if key == 2022113 && depth.is_nan() && std::path::Path::new("ward").exists() {
                        for i in 0..9 {
                            let delta = (i % 3) as f64 - 1.;
                            let mut forcing = day.clone();
                            let mut weather = input.clone();
                            let mut density = 350.;
                            match i / 3 {
                                0 => density += delta,
                                1 => {
                                    forcing.tmin = -4.;
                                    forcing.tmax = 4. + 0.1 * delta;
                                    weather.air = Some([3.; 24]);
                                }
                                _ => {
                                    density = 250. + delta;
                                    forcing.tmin = -4.;
                                    forcing.tmax = -2.;
                                    weather.air = Some([-3.; 24]);
                                }
                            }
                            let mut check = Snow {
                                depth: 1.,
                                density: density as Depth,
                                ..Default::default()
                            };
                            check.measured(
                                &forcing,
                                j,
                                sky,
                                latitude,
                                cover,
                                params,
                                weather,
                                false,
                                first_day,
                                |_, _, _, _, _| {},
                                6 + i,
                                &mut diag.file,
                            )?;
                        }
                    }
                    for (n, pack) in diag.copies.iter_mut().enumerate() {
                        if kind == 1. {
                            let (density, age) = match n {
                                0 => (self.density, self.age),
                                1 => (rho, days),
                                2 => (350., days),
                                _ => (self.density, days),
                            };
                            *pack = Snow {
                                depth: swe as Depth / density,
                                density,
                                age,
                                ..Default::default()
                            };
                        }
                        pack.measured(
                            day,
                            j,
                            sky,
                            latitude,
                            cover,
                            params,
                            input.clone(),
                            false,
                            first_day,
                            |_, _, _, _, _| {},
                            [1, 2, 3, 5][n],
                            &mut diag.file,
                        )?;
                    }
                }
            }
            let result = self.measured(
                day,
                j,
                sky,
                latitude,
                cover,
                params,
                input,
                trace,
                first_day,
                frost_hour,
                0,
                &mut diag.file,
            );
            diag.file.flush().unwrap();
            result
        })
    }
}

// The first column repeats S3. The second checks the whole wet run,
// including minutes on the other side of an hourly exchange.
const LANES: [&str; 2] = ["outlet", "span"];
type Minutes = [[f64; 3]];

fn schedule(series: &[&Minutes], h: usize) -> [usize; 2] {
    let mut outlet = 60;
    let mut short = false;
    let start = h * 60;
    for (k, data) in series.iter().enumerate() {
        if data.is_empty() {
            continue;
        }
        let hour = &data[start..start + 60];
        let wet = |x: &[f64; 3]| x[0] > 0.;
        if hour.iter().any(|x| x[1] > 0. || x[2] > 0.) {
            outlet = outlet.min(5);
        }
        if !hour.iter().any(wet) {
            continue;
        }
        let mixed = !hour.iter().all(wet);
        if mixed || k + 1 == series.len() {
            outlet = outlet.min(5);
        }
        if !mixed {
            continue;
        }
        let mut j = start;
        while j < start + 60 {
            if !wet(&data[j]) {
                j += 1;
                continue;
            }
            // A run shorter than one soil hour can fit inside the S3
            // test. Treat unknown support beyond the day conservatively.
            let before = data[..j]
                .iter()
                .rev()
                .take(60)
                .take_while(|x| wet(x))
                .count();
            let count = data[j..].iter().take(60).take_while(|x| wet(x)).count();
            short |= before + count < 60;
            if j > start && j + count < start + 60 {
                outlet = 1;
            }
            j += count;
        }
    }
    [outlet, if short { 1 } else { outlet }]
}

pub(crate) fn prepare(chain: &mut Chain, days: &[Daily], day: usize) {
    let series: Vec<&Minutes> = days
        .iter()
        .map(|d| d.history.as_ref().map_or(&[][..], |x| x.minute.as_slice()))
        .collect();
    chain.durations = std::array::from_fn(|h| schedule(&series, h));
    // Trace the frozen S2 pulse only. This condition never selects
    // the clock used in the history.
    if day == 2686 && days.len() == 3 && chain.durations[0][0] == 1 {
        for shift in 0..60 {
            let padded: Vec<_> = series
                .iter()
                .map(|m| {
                    let mut a = [[0.; 3]; 120];
                    a[shift..shift + 60].copy_from_slice(&m[..60]);
                    a
                })
                .collect();
            let series: Vec<&Minutes> = padded.iter().map(|m| m.as_slice()).collect();
            let clock = std::array::from_fn(|h| schedule(&series, h));
            // Also run each duration pair through both forms of the join.
            for (test, pair) in [
                clock,
                [[1, 5], [5, 1]],
                [[1, 60], [60, 1]],
                [[5, 60], [60, 5]],
                [[1, 1], [1, 1]],
            ]
            .into_iter()
            .enumerate()
            {
                for midnight in [false, true] {
                    chain.shifts.push(Shift {
                        shift,
                        test,
                        pair,
                        midnight,
                        bins: Default::default(),
                    });
                }
            }
        }
    }
}

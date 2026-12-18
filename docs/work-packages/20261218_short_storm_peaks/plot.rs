// Append to a scratch copy of continuous/wave.rs for access to strip water.
// Read one wet, steady initial condition followed by a rise and shutoff.
pub(super) fn replay() {
    use std::io::{self, BufRead, Write};
    let mut log = io::BufWriter::new(io::stdout().lock());
    for line in io::stdin().lock().lines() {
        let row = line.unwrap();
        let mut fields = row.split_whitespace().map(|x| x.parse::<f64>().unwrap());
        let mut value = || fields.next().unwrap();
        let length = value();
        let alpha = value();
        let ks = value();
        let excess = value();
        let rain = value();
        let wet = value();
        let end = value();
        let p = Plane {
            length: length as f32,
            alpha: alpha as f32,
            ks,
            percolation: ks,
            suction: 0.,
            depression: 0.,
        };
        let mut wave = Wave::default();
        for (i, cell) in wave.cells.iter_mut().enumerate() {
            // At steady state the right face carries the excess from all
            // contributing strips. Invert q = alpha h^(3/2) for each face.
            let x = f64::from(p.length) * (i + 1) as f64 / CELLS as f64;
            cell.mobile_m = (excess * x / f64::from(p.alpha)).powf(2. / 3.);
            cell.ponded = true;
        }
        let opening = wave.mean().mobile_m;
        let mut room = [0.; CELLS];
        let mut runoff = 0.;
        let mut entry = 0.;
        let mut steps = 0;
        write!(log, "0 0").unwrap();
        for (start, dt, input) in [(0., wet, wet * rain), (wet, end - wet, 0.)] {
            let balance = wave.advance_observed(
                p,
                dt,
                input,
                input == 0.,
                &mut room,
                |_, t, _, _, _, out| {
                    runoff += out;
                    steps += 1;
                    write!(log, " {} {}", start + t, runoff * 1000.).unwrap();
                },
            );
            entry += balance.entry;
        }
        writeln!(log).unwrap();
        let supply = opening + wet * rain;
        let residual = supply - entry - runoff - wave.mean().mobile_m;
        assert!(residual.abs() <= (steps * CELLS) as f64 * f64::EPSILON * supply);
    }
}

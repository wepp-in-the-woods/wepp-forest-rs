// Keep WEPP station increases and decreases in the report. Integrate
// the two signs separately if spatial retry subdivided a report cell.
let cells = DIRECT_WAVE1_GRID_POINTS - 1;
let n = boundary.loads.len() - 1;
assert_eq!(n % cells, 0);
if n == cells {
    accumulate_cells(gross, &boundary.loads, boundary.load_scale_kg_m);
} else {
    gross.resize(cells, [0.; 2]);
    for (i, pair) in boundary.loads.windows(2).enumerate() {
        let change = (pair[1] - pair[0]) * boundary.load_scale_kg_m;
        gross[i / (n / cells)][usize::from(change < 0.)] += change;
    }
}
station[0] += det;
station[1] += dep;
/* Scalar interrill delivery for the report. No class transfer reads this field. */
hour.interrill[0] += splash;
add(&mut hour.exported, exported);
// Original water advances never straddle a minute. Apply the interval
// concentration only to direct water. Toe return remains clean.
if mass > 0. {
    for p in departure {
        let bin = (p.at_s / crate::pass_day::STEP_SECONDS as f64).ceil() as usize - 1;
        for (row, m) in arrivals[bin][1..].iter_mut().zip(exported) {
            *row += m * (p.volume / face);
        }
    }
}

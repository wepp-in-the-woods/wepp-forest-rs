// Diagnostic appended only in scratch to access the production solve.
#[derive(Clone, Copy, Default)]
struct Minute {
    direct: f64,
    rain: f64,
    returned: f64,
}
const SECS: usize = 60; // seconds per minute
const MIN: usize = 60; // minutes per hour
const DAY: usize = 24 * MIN;

// Integrate each piecewise constant GRNA increment by overlap.
fn clock(day: &super::Daily, flow: &Flow) -> Result<Vec<Minute>, String> {
    let mut entries = vec![Minute::default(); DAY];
    for pair in day.rows.windows(2) {
        let (a, b) = (pair[0], pair[1]);
        let start = f64::from(a.time);
        let end = f64::from(b.time.min(day.storm_duration));
        if end <= start {
            continue;
        }
        for (i, v) in entries.iter_mut().enumerate().skip(start as usize / SECS) {
            let left = (i * SECS) as f64;
            if left >= end {
                break;
            }
            let share = (end.min(left + SECS as f64) - start.max(left)) / (end - start);
            v.direct += share * f64::from((b.excess - a.excess).max(0.));
            v.rain += share * f64::from((b.liquid - a.liquid).max(0.));
        }
    }
    for (h, slot) in entries.chunks_mut(MIN).enumerate() {
        let d = slot.iter().map(|v| v.direct).sum::<f64>();
        let r = slot.iter().map(|v| v.rain).sum::<f64>();
        let e = flow.excess[h];
        if !(flow.water[h] >= e && (e == 0. || d > 0.) && (flow.rain[h] == 0. || r > 0.)) {
            return Err(format!("hour {} lacks compatible storm timing", h + 1));
        }
        for v in slot {
            if d > 0. {
                v.direct *= e / d;
            }
            if r > 0. {
                v.rain *= flow.rain[h] / r;
            }
            v.returned = (flow.water[h] - e) / MIN as f64;
        }
    }
    Ok(entries)
}

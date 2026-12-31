// Input rates are the cell's winter release in m/s before surface routing.
// Use D6's effective interception debit, the last wet minute for the
// remainder, and uniform allocation of carry without a wet hour.
pub(super) fn local_winter(rates: [f64; N], net_m: f64) -> Partition {
    let gross: f64 = rates.iter().map(|r| r * HOUR).sum();
    let mut rain = [0.; N];
    let mut remaining = net_m.max(0.);
    let mut loss = (gross - remaining).max(0.);
    if let Some(last) = rates.iter().rposition(|&r| r > 0.) {
        let minutes = 60;
        for (i, rate) in rates.iter().enumerate().take(last + 1) {
            if *rate == 0. {
                continue;
            }
            let raw = rate * (HOUR / minutes as f64);
            for j in 1..=minutes {
                let take = loss.min(raw);
                loss -= take;
                let water = if i == last && j == minutes {
                    remaining
                } else {
                    (raw - take).min(remaining)
                };
                remaining -= water;
                rain[i] += water;
            }
        }
    } else {
        rain.fill(remaining / N as f64);
    }
    Partition { rain, soil: rain.map(|v| v as f32), ..Default::default() }
}

//! Single-OFE reporting intervals on the model midnight clock.
//! Untimed storms preserve hourly depths. Routed hydraulic steps use their
//! accepted start and end times directly. Depths are metres, times seconds.
use crate::event::Row;

pub const SECONDS_PER_MINUTE: usize = 60;
pub const MINUTES_PER_HOUR: usize = 60;
const HOURS_PER_DAY: usize = 24;

#[derive(Clone, Copy, Debug)]
pub struct Clock {
    pub minutes: usize,
}

impl Clock {
    pub fn new(minutes: usize) -> Result<Self, String> {
        if minutes == 0 || !MINUTES_PER_HOUR.is_multiple_of(minutes) {
            return Err("step must divide one hour into whole minutes".into());
        }
        Ok(Self { minutes })
    }

    pub fn seconds(self) -> f64 {
        (self.minutes * SECONDS_PER_MINUTE) as f64
    }

    pub fn per_hour(self) -> usize {
        MINUTES_PER_HOUR / self.minutes
    }

    pub fn per_day(self) -> usize {
        self.per_hour() * HOURS_PER_DAY
    }

    // Timed::solve splits every hydraulic step at minute boundaries.
    // An interval finishing exactly on a boundary belongs to the preceding bin.
    pub fn slot(self, start: f64, end: f64) -> Result<usize, String> {
        let i = (start / self.seconds()) as usize;
        if i >= self.per_day() || !(0. <= start && start < end && end <= self.end(i)) {
            return Err(format!(
                "hydraulic step [{start}, {end}] s crosses a reporting boundary"
            ));
        }
        Ok(i)
    }

    pub fn end(self, i: usize) -> f64 {
        (i + 1) as f64 * self.seconds()
    }
}

#[derive(Clone, Copy, Default, Debug)]
pub struct Bin {
    pub direct: f64,
    pub rain: f64,
    pub returned: f64,
    pub water: f64,
}

pub fn intervals(
    minutes: usize,
    rows: &[Row],
    duration_s: f32,
    water: &[f64; HOURS_PER_DAY],
    direct: &[f64; HOURS_PER_DAY],
    rain: &[f64; HOURS_PER_DAY],
) -> Result<Vec<Bin>, String> {
    let clock = Clock::new(minutes)?;
    let mut hourly = [Bin::default(); HOURS_PER_DAY];
    for (h, bin) in hourly.iter_mut().enumerate() {
        if ![water[h], direct[h], rain[h]]
            .iter()
            .all(|v| v.is_finite() && *v >= 0.)
            || water[h] < direct[h]
        {
            return Err(format!("hour {} has invalid depths", h + 1));
        }
        *bin = Bin {
            direct: direct[h],
            rain: rain[h],
            returned: water[h] - direct[h],
            water: water[h],
        };
    }
    // Keep all three production operands exactly. Re-summing minute
    // depths can change the f32 hydraulic inputs at a rounding midpoint.
    if minutes == MINUTES_PER_HOUR {
        return Ok(hourly.to_vec());
    }

    let mut entries = vec![Bin::default(); HOURS_PER_DAY * MINUTES_PER_HOUR];
    let seconds = SECONDS_PER_MINUTE as f64;
    for pair in rows.windows(2) {
        let (a, b) = (pair[0], pair[1]);
        let start = f64::from(a.time);
        let end = f64::from(b.time.min(duration_s));
        if end <= start {
            continue;
        }
        // Same clipping and positive increments as hourly::Partition::new.
        let first = (start / seconds) as usize;
        for (i, v) in entries.iter_mut().enumerate().skip(first) {
            let left = (i * SECONDS_PER_MINUTE) as f64;
            if left >= end {
                break;
            }
            let share = (end.min(left + seconds) - start.max(left)) / (end - start);
            v.direct += share * f64::from((b.excess - a.excess).max(0.));
            v.rain += share * f64::from((b.liquid - a.liquid).max(0.));
        }
    }
    for (h, slot) in entries.chunks_mut(MINUTES_PER_HOUR).enumerate() {
        let d = slot.iter().map(|v| v.direct).sum::<f64>();
        let r = slot.iter().map(|v| v.rain).sum::<f64>();
        let target = hourly[h];
        if (target.direct > 0. && d == 0.) || (target.rain > 0. && r == 0.) {
            return Err(format!("hour {} lacks compatible storm timing", h + 1));
        }
        for v in slot {
            if d > 0. {
                v.direct *= target.direct / d;
            }
            if r > 0. {
                v.rain *= target.rain / r;
            }
            v.returned = target.returned / MINUTES_PER_HOUR as f64;
            v.water = v.direct + v.returned;
        }
    }
    if minutes == 1 {
        return Ok(entries);
    }
    Ok(entries
        .chunks_exact(clock.minutes)
        .map(|slot| Bin {
            rain: slot.iter().map(|v| v.rain).sum(),
            direct: slot.iter().map(|v| v.direct).sum(),
            returned: slot.iter().map(|v| v.returned).sum(),
            water: slot.iter().map(|v| v.water).sum(),
        })
        .collect())
}

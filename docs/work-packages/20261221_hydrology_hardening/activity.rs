// Appended to the historical A05 allocator and timers in scratch.
static EXTRA: [AtomicU64; 8] = [const { AtomicU64::new(0) }; 8];

pub struct Activity;
impl Drop for Activity {
    fn drop(&mut self) {
        eprintln!("ACTIVITY {:?}", EXTRA.each_ref().map(|x| x.load(Relaxed)));
    }
}
pub struct Writer(Instant);
impl Writer {
    pub fn start() -> Self {
        Self(Instant::now())
    }
}
impl Drop for Writer {
    fn drop(&mut self) {
        EXTRA[0].fetch_add(self.0.elapsed().as_nanos() as u64, Relaxed);
    }
}
pub fn interval() {
    EXTRA[1].fetch_add(1, Relaxed);
}

use crate::event::ponding::{Plane, Ponding};

pub fn activity(cells: &[Ponding], room: &[f64], p: Plane, rain: f64, dry: bool) {
    EXTRA[2].fetch_add(1, Relaxed);
    if !dry && rain == 0. {
        EXTRA[6].fetch_add(1, Relaxed);
        if cells.iter().all(|c| !c.active()) {
            EXTRA[7].fetch_add(1, Relaxed);
        }
    }
    if dry && rain == 0. {
        EXTRA[3].fetch_add(1, Relaxed);
        if cells.iter().all(|c| c.mobile_m == 0.) {
            EXTRA[4].fetch_add(1, Relaxed);
            if p.percolation == 0.
                && cells.iter().zip(room).all(|(c, &r)| {
                    !c.active()
                        || (c.ponded
                            && c.retained_m > 0.
                            && c.retained_m <= p.depression
                            && (r == 0. || p.ks == 0.))
                })
            {
                EXTRA[5].fetch_add(1, Relaxed);
            }
        }
    }
}

// Compare exact clock and payload bits in the same compiler build.
// Return-only links have no direct step, so include their bins separately.
pub fn history(h: &super::hourly::History) -> u64 {
    use std::hash::{DefaultHasher, Hasher};
    let mut digest = DefaultHasher::new();
    for a in &h.intake {
        for x in [a.at_s, a.direct_m3, a.return_m3] {
            digest.write_u64(x.to_bits());
        }
    }
    for x in h.returns_m3 {
        digest.write_u64(x.to_bits());
    }
    for s in h.steps.iter() {
        for x in [s.start, s.end, s.dt, s.rain_rate] {
            digest.write_u64(x.to_bits());
        }
        for w in s.strips {
            for x in [w.spill, w.mobile, w.out] {
                digest.write_u64(x.to_bits());
            }
        }
        for m in s.mixing.unwrap_or_default() {
            for x in [m.local_entry, m.spill, m.reinfiltration, m.capture] {
                digest.write_u64(x.to_bits());
            }
        }
    }
    digest.finish()
}

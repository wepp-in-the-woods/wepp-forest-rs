//! GW4 finite groundwater stores. No pass, routing or calendar dependencies.
//! See docs/requirements/groundwater.md §4. Volumes are m³, times are days.
//! The caller owns reach order and supplies exactly one day per physical date.

const HOURS: u8 = 24;
const INTERVALS: usize = 144;
type Check<T> = Result<T, &'static str>;

fn positive(value: f64) -> bool {
    value.is_finite() && value > 0.
}

fn volume(value: f64) -> Check<f64> {
    if value.is_finite() && value >= 0. {
        Ok(value)
    } else {
        Err("invalid groundwater volume")
    }
}

/// Fixed channel footprint and hydraulic parameters. Resolve once at load.
#[derive(Debug)]
pub struct Reach {
    capacity: f64,
    withdrawal: f64,
    local: f64,
    soil_area: f64,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Stock {
    shallow: f64,
    pending: f64,
}

impl Stock {
    pub fn shallow(self) -> f64 {
        self.shallow
    }
    pub fn pending(self) -> f64 {
        self.pending
    }
}

impl Reach {
    pub fn new(
        length_m: f64,
        width_m: f64,
        depth_m: f64,
        turnover_days: f64,
        local: f64,
    ) -> Check<Self> {
        let soil_area = length_m * width_m;
        let capacity = soil_area * depth_m;
        if ![
            length_m,
            width_m,
            depth_m,
            turnover_days,
            soil_area,
            capacity,
        ]
        .into_iter()
        .all(positive)
            || !(0. ..=1.).contains(&local)
        {
            return Err("invalid shallow geometry or recession");
        }
        Ok(Self {
            capacity,
            withdrawal: -(-1. / turnover_days).exp_m1(),
            local,
            soil_area,
        })
    }

    pub fn initial(&self, fill: f64) -> Check<Stock> {
        if !(0. ..=1.).contains(&fill) {
            return Err("invalid shallow fill");
        }
        self.restore(self.capacity * fill, 0.)
    }

    pub fn restore(&self, shallow: f64, pending: f64) -> Check<Stock> {
        if !(0. ..=self.capacity).contains(&shallow) || (pending > 0. && shallow != self.capacity) {
            return Err("inconsistent shallow or pending storage");
        }
        Ok(Stock {
            shallow,
            pending: volume(pending)?,
        })
    }

    pub fn open(&self, stock: Stock) -> Check<ReachDay<'_>> {
        let Stock { shallow, pending } = self.restore(stock.shallow, stock.pending)?;
        let withdrawn = shallow * self.withdrawal;
        // Preserve the smaller transfer even near a pure spring or pure seep.
        let (spring, seepage) = if self.local <= 0.5 {
            let g = self.local * withdrawn;
            (g, withdrawn - g)
        } else {
            let d = (1. - self.local) * withdrawn;
            (withdrawn - d, d)
        };
        Ok(ReachDay {
            reach: self,
            opening: shallow,
            withdrawn,
            spring,
            seepage,
            inflow: volume(spring + pending)?,
            accepted: 0.,
            hours: 0,
        })
    }
}

/// The same local source feeds weather and intake. Pending spill was already
/// outside the shallow store, so releasing it cannot create additional room.
pub struct ReachDay<'a> {
    reach: &'a Reach,
    opening: f64,
    withdrawn: f64,
    spring: f64,
    seepage: f64,
    inflow: f64,
    accepted: f64,
    hours: u8,
}

#[derive(Debug, PartialEq)]
pub struct Balance {
    pub spring: f64,
    pub seepage: f64,
    pub channel_recharge: f64,
    pub closing: Stock,
}

impl ReachDay<'_> {
    pub fn local_m3(&self) -> f64 {
        self.inflow
    }

    /// Call once per hour, including zero potential. Supply the actual
    /// bottom-layer stock (m) immediately before the percolation debit.
    /// No trace-stock flush is allowed here. Return the realized volume.
    pub fn drain_hour(&mut self, liquid_m: &mut f32, potential_m: f32) -> Check<f64> {
        if self.hours == HOURS || !liquid_m.is_finite() || !(0. ..=*liquid_m).contains(&potential_m)
        {
            return Err("invalid channel bottom potential, stock or hour");
        }
        self.hours += 1;
        if potential_m == 0. {
            return Ok(0.);
        }
        let released = if self.hours == HOURS {
            self.withdrawn
        } else {
            self.seepage + self.spring * (f64::from(self.hours) / f64::from(HOURS))
        };
        let room = (self.reach.capacity - self.opening + released - self.accepted).max(0.);
        if room == 0. {
            return Ok(0.);
        }
        let area = self.reach.soil_area;
        let before = f64::from(*liquid_m);
        let potential = f64::from(potential_m);
        let limit = potential.min(room / area);
        let mut after = (before - limit) as f32;
        // A nearest-rounded remaining stock can overdraw the allowance.
        // Move toward the opening stock by one representable step.
        if before - f64::from(after) > potential || (before - f64::from(after)) * area > room {
            after = after.next_up();
        }
        if after < *liquid_m {
            let debit = before - f64::from(after);
            let credit = debit * area;
            if debit <= potential && credit <= room && credit > 0. {
                *liquid_m = after;
                self.accepted += credit;
                return Ok(credit);
            }
        }
        Ok(0.)
    }

    pub fn close(self, hill_recharge: f64) -> Check<Balance> {
        if self.hours != HOURS {
            return Err("incomplete channel day");
        }
        let hill = volume(hill_recharge)?;
        let retained = (self.opening - self.withdrawn + self.accepted).min(self.reach.capacity);
        let room = self.reach.capacity - retained;
        // Only already-debited hill recharge may enter the spill queue.
        let closing = if hill >= room {
            Stock {
                shallow: self.reach.capacity,
                pending: hill - room,
            }
        } else {
            Stock {
                shallow: retained + hill,
                pending: 0.,
            }
        };
        Ok(Balance {
            spring: self.spring,
            seepage: self.seepage,
            channel_recharge: self.accepted,
            closing,
        })
    }
}

pub struct Aquifer {
    area_m2: f64,
    recession_per_mm_day: f64,
}

#[derive(Debug, PartialEq)]
pub struct Regional {
    pub gain: f64,
    pub seepage: f64,
    pub closing: f64,
}

impl Aquifer {
    /// Area sums unique mapped hills only. Do not add channel area.
    pub fn new(area_m2: f64, recession_per_mm_day: f64) -> Check<Self> {
        if !positive(area_m2) || !positive(recession_per_mm_day) {
            return Err("invalid basin area or recession");
        }
        Ok(Self {
            area_m2,
            recession_per_mm_day,
        })
    }

    pub fn initial(&self, depth_mm: f64) -> Check<f64> {
        volume(volume(depth_mm)? * 0.001 * self.area_m2)
    }

    /// Reduce in resolved reach order, independent of worker completion order.
    /// Keep today's deep transfers out of today's regional release.
    pub fn advance(&self, opening: f64, reaches: &[Balance]) -> Check<Regional> {
        let depth_mm = (volume(opening)? / self.area_m2) * 1000.;
        let x = self.recession_per_mm_day * depth_mm;
        // Compute the smaller of release and remaining stock directly.
        let (gain, remaining) = if x <= 1. {
            let gain = opening * (x / (1. + x));
            (gain, opening - gain)
        } else {
            let rest = opening / (1. + x);
            (opening - rest, rest)
        };
        let mut seepage = 0.;
        let mut correction = 0.;
        for reach in reaches {
            let add = reach.seepage - correction;
            let total = seepage + add;
            correction = (total - seepage) - add;
            seepage = total;
        }
        Ok(Regional {
            gain,
            seepage,
            closing: volume(remaining + seepage)?,
        })
    }
}

/// Uniform 600 s interval volumes for either a local source or regional gain.
/// Reconcile to the sequential sum actually delivered in the first 143 slots.
pub fn intervals(total: f64) -> impl Iterator<Item = f64> {
    let share = total / INTERVALS as f64;
    let mut sent = 0.;
    (1..=INTERVALS).map(move |i| {
        let left = total - sent;
        let next = if i == INTERVALS {
            left
        } else {
            share.min(left)
        };
        sent += next;
        next
    })
}

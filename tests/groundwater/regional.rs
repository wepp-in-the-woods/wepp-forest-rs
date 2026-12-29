//! Historical GW4 control only. Production deep seepage has no return.
use wepp_forest_rs::groundwater::Balance;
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

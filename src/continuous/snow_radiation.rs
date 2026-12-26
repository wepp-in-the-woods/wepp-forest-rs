//! Hourly radiation supplied to the single-layer column. Adapted from
//! openWEPP 9a640496, openwepp-meteorology/src/surface_energy.rs
//! (snow_longwave_dilley_unsworth). See 20261226_hourly_snowpack/n2.
use super::{phase::water_kpa, solar};

const FREEZING_K: f64 = 273.15;
const SIGMA: f64 = 5.670_374_419e-8; // W m⁻² K⁻⁴, as in the snow column
const MJ_PER_WH: f64 = 0.0036;
const CLEAR_INDEX: f64 = 0.80;
const OVERCAST_INDEX: f64 = 0.15;
const CLOUD_WEIGHT: f64 = 0.84; // Unsworth–Monteith cloudy fraction

pub(super) struct Radiation {
    pub cloud: f64,
    pub shortwave_w_m2: [f64; 24],
}

impl Radiation {
    /// Daily horizontal radiation determines cloudiness even for night
    /// hours. Distribute SUNMAP's slope energy using normalized RADCUR
    /// weights, before cover attenuation and snow albedo.
    pub fn day(
        ordinal: i32,
        latitude_rad: f32,
        horizontal_mj_m2: f64,
        sky: solar::SunmapResult,
    ) -> Option<Self> {
        let potential = f64::from(sky.rpoth_mj_m2);
        let energy = f64::from(sky.estrad_mj_m2);
        if !potential.is_finite() || potential <= 0. || !energy.is_finite() || energy < 0. {
            return None;
        }
        let index = horizontal_mj_m2 / potential;
        let cloud = ((CLEAR_INDEX - index) / (CLEAR_INDEX - OVERCAST_INDEX)).clamp(0., 1.);
        let weights: [f64; 24] = std::array::from_fn(|i| {
            f64::from(solar::radcur(
                ordinal as f32,
                (i + 1) as f32,
                latitude_rad,
                sky.dsunmp,
            ))
        });
        let total: f64 = weights.iter().sum();
        if total <= 0. || !total.is_finite() {
            return None;
        }
        Some(Self {
            cloud,
            shortwave_w_m2: weights.map(|w| energy * w / (total * MJ_PER_WH)),
        })
    }

    /// Incoming radiation only. WINTER's uncovered fraction approximates
    /// sky view. Obstructed sky radiates at air temperature.
    pub fn incident(&self, hour: usize, air_c: f64, dew_c: f64, cover: f64) -> (f64, f64) {
        let kelvin = air_c + FREEZING_K;
        let pressure_kpa = water_kpa(dew_c.min(air_c));
        // Dilley & O'Brien (1998), clear-sky flux from precipitable water
        // in kg/m². 273.16 K is the regression's reference temperature.
        let water = 4650. * pressure_kpa / kelvin;
        let clear = 59.38 + 113.7 * (kelvin / 273.16).powi(6) + 96.96 * (water / 25.).sqrt();
        let black = SIGMA * kelvin.powi(4);
        let open = clear + CLOUD_WEIGHT * self.cloud * (black - clear);
        (
            (1. - cover) * self.shortwave_w_m2[hour],
            (1. - cover) * open + cover * black,
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn slope_energy_is_conserved_and_dark_hours_stay_dark() {
        for (day, slope) in [(11, 0.), (80, 0.35), (176, 0.75), (355, 0.1)] {
            let geo = solar::geometry(45.3, slope, 180.);
            let sky = solar::sunmap(240., day, geo);
            let r = Radiation::day(day, geo.radlat, 240. * 0.04184, sky).unwrap();
            let sum = r.shortwave_w_m2.iter().sum::<f64>() * MJ_PER_WH;
            let energy = f64::from(sky.estrad_mj_m2);
            assert!((sum - energy).abs() <= 24. * f64::EPSILON * energy);
            assert_eq!(r.shortwave_w_m2[0], 0.);
            assert_eq!(r.shortwave_w_m2[23], 0.);
            assert!(r.shortwave_w_m2[11] > 0.);
            let mut none = sky;
            none.rpoth_mj_m2 = 0.;
            assert!(Radiation::day(day, geo.radlat, 0., none).is_none());
        }
    }

    #[test]
    fn daily_clearness_bounds_and_nighttime_emission() {
        let geo = solar::geometry(45.3, 0., 0.);
        let sky = solar::sunmap(200., 10, geo);
        let potential = f64::from(sky.rpoth_mj_m2);
        for endpoint in [0.15_f64, 0.8] {
            for ratio in [endpoint.next_down(), endpoint, endpoint.next_up()] {
                let r = Radiation::day(10, geo.radlat, ratio * potential, sky).unwrap();
                let expected: f64 = if endpoint == 0.15 { 1. } else { 0. };
                assert!((r.cloud - expected).abs() < 4. * f64::EPSILON);
                let (sw, lw) = r.incident(0, 0., 2., 0.);
                let clear = 59.38
                    + 113.7 * (273.15_f64 / 273.16).powi(6)
                    + 96.96 * (4650. * 0.611_f64 / 273.15 / 25.).sqrt();
                let black = SIGMA * 273.15_f64.powi(4);
                assert_eq!(sw, 0.);
                assert!(
                    (lw - ((1. - 0.84 * expected) * clear + 0.84 * expected * black)).abs() < 1e-12
                );
                assert_eq!(r.incident(0, 0., 0., 0.), (sw, lw));
                assert_eq!(r.incident(12, 0., 0., 1.), (0., black));
                let half = r.incident(12, 0., 0., 0.5);
                assert_eq!(half, (r.shortwave_w_m2[12] / 2., (lw + black) / 2.));
            }
        }
    }
}

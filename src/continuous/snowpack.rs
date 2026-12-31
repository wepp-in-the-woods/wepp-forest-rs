//! Single-layer hourly snow. See docs/work-packages/20261226_hourly_snowpack.
//! Port of the Blackwood enthalpy/phase.rs, load/creep.rs and coupled/run.rs
//! experiments at 07c65f88. Water stocks use the caller's precision. Heat
//! and temperature use f64 in both modes. Positive heat enters the pack.
use super::Depth;

const WATER_KG_M3: f64 = 1000.;
const ICE_KG_M3: f64 = 917.;
const INITIAL_KG_M3: Depth = 100.; // INIDAT, independent of subsequent snowfall
const FUSION_KJ_KG: f64 = 333.4;
const ICE_HEAT_OVER_FUSION: f64 = 2.1 / FUSION_KJ_KG; // K⁻¹
const SECONDS_H: f64 = 3600.;
pub(super) const W_PER_M_H: f64 = WATER_KG_M3 * (FUSION_KJ_KG * 1000.) / SECONDS_H;
const FREEZING_K: f64 = 273.15;
const SIGMA: f64 = 5.670_374_419e-8; // Stefan–Boltzmann, W m⁻² K⁻⁴

/// One hour of dry atmospheric exchange in m of melt equivalent per hour.
/// Q(T) = at_freezing - loss_per_k * T, with a positive loss coefficient.
#[derive(Clone, Copy, Debug)]
pub(super) struct Atmosphere {
    pub at_freezing: f64,
    pub loss_per_k: f64,
}

impl Atmosphere {
    /// Radiation reaching the snow after terrain and cover effects.
    /// Unit emissivity. Linearize outgoing longwave at freezing once.
    pub fn from_fluxes(
        shortwave_w_m2: f64,
        albedo: f64,
        longwave_down_w_m2: f64,
        wind_at_freezing_w_m2: f64,
        wind_loss_w_m2_k: f64,
    ) -> Self {
        let absorbed = (1. - albedo) * shortwave_w_m2;
        let net_longwave = longwave_down_w_m2 - SIGMA * FREEZING_K.powi(4);
        Self {
            at_freezing: (absorbed + net_longwave + wind_at_freezing_w_m2) / W_PER_M_H,
            loss_per_k: (4. * SIGMA * FREEZING_K.powi(3) + wind_loss_w_m2_k) / W_PER_M_H,
        }
    }
}

/// Rain and snowfall are already partitioned in metres of water.
/// The signed sensible heat of rain is also in metres of melt equivalent.
#[derive(Clone, Copy, Debug)]
pub(super) struct Hour {
    pub snow_m: Depth,
    pub rain_m: Depth,
    pub air_c: f64,
    pub rain_heat_m: f64,
    pub atmosphere: Atmosphere,
}

#[derive(Clone, Copy, Debug)]
pub(super) struct Geometry {
    pub fresh_kg_m3: Depth,
    pub compaction_rate_multiplier: f64,
}

/// Only these three quantities persist. All liquid drains at hour close.
#[derive(Clone, Copy, Debug, Default)]
pub(super) struct Column {
    ice_m: Depth,
    depth_m: Depth,
    temperature_c: f64,
}

#[derive(Debug, Default)]
pub(super) struct Release {
    pub water_m: Depth,
    /// Historical rain-first bookkeeping, not a tracer of refrozen water.
    pub rain_m: Depth,
    pub melt_m: f64,
    pub refreeze_m: f64,
    pub cold_hours: f64,
    pub atmospheric_heat_m: f64,
    pub exported_heat_m: f64,
    pub unused_potential_m: f64,
}

impl Column {
    /// Forest prescribes initial depth but no initial cold content.
    pub fn initial(depth_m: Depth) -> Self {
        Self {
            ice_m: depth_m * INITIAL_KG_M3 / WATER_KG_M3 as Depth,
            depth_m,
            temperature_c: 0.,
        }
    }

    pub fn swe_m(self) -> Depth {
        self.ice_m
    }

    pub fn depth_m(self) -> Depth {
        self.depth_m
    }

    pub fn temperature_c(self) -> f64 {
        self.temperature_c
    }

    pub fn density_kg_m3(self) -> f64 {
        if self.ice_m == 0. {
            return 0.;
        }
        WATER_KG_M3 * self.ice_m as f64 / self.depth_m as f64
    }

    pub fn cold_content_m(self) -> f64 {
        -ICE_HEAT_OVER_FUSION * self.ice_m as f64 * self.temperature_c
    }

    /// Vionnet et al. (2012), section 3.4, equations 5–8. Freeze opening
    /// load and temperature for one hour. With no retained water or grain
    /// state, exp(b * density) grows linearly under half the layer weight.
    fn settled_depth(self, multiplier: f64) -> Depth {
        if self.ice_m == 0. {
            return 0.;
        }
        const G_M_S2: f64 = 9.80665;
        const VISCOSITY_PA_S: f64 = 7.62237e6;
        const REFERENCE_KG_M3: f64 = 250.;
        const A_PER_K: f64 = 0.1;
        const B_M3_KG: f64 = 0.023;
        let stress_pa = 0.5 * G_M_S2 * (WATER_KG_M3 * self.ice_m as f64);
        let rate = REFERENCE_KG_M3 * stress_pa / VISCOSITY_PA_S * multiplier;
        let b_rho = B_M3_KG * self.density_kg_m3();
        let gain =
            (B_M3_KG * rate * SECONDS_H * (A_PER_K * self.temperature_c - b_rho).exp()).ln_1p();
        self.depth_m / (1. + gain / b_rho) as Depth
    }

    pub fn step(&mut self, hour: Hour, geometry: Geometry) -> Release {
        if self.ice_m == 0. && hour.snow_m == 0. {
            return Release {
                water_m: hour.rain_m,
                rain_m: hour.rain_m,
                exported_heat_m: hour.rain_heat_m,
                ..Release::default()
            };
        }

        let mut phase = Equilibrium {
            ice: self.ice_m as f64 + hour.snow_m as f64,
            liquid: hour.rain_m as f64,
            ..Equilibrium::default()
        };
        let mixing = ICE_HEAT_OVER_FUSION
            * (self.ice_m as f64 * self.temperature_c + hour.snow_m as f64 * hour.air_c.min(0.))
            + hour.rain_heat_m;
        phase.transfer(mixing);
        phase.release.exported_heat_m = (mixing - phase.release.melt_m).max(0.);
        let cold = (-(mixing + phase.release.refreeze_m)).max(0.);
        phase.exchange(cold, hour.atmosphere);

        let ice_m = phase.ice as Depth;
        if ice_m == 0. {
            *self = Self::default();
        } else {
            let fresh = hour.snow_m * (WATER_KG_M3 as Depth / geometry.fresh_kg_m3);
            let volume = self.settled_depth(geometry.compaction_rate_multiplier) + fresh;
            // Melt shortens the mixed layer. Refreezing fills pores before
            // expanding it to respect the specific volume of pure ice.
            let retained = (ice_m / (self.ice_m + hour.snow_m)).min(1.);
            *self = Self {
                ice_m,
                depth_m: (volume * retained).max(ice_m * (WATER_KG_M3 / ICE_KG_M3) as Depth),
                temperature_c: phase.temperature_c,
            };
        }
        phase.release.water_m = phase.liquid as Depth;
        phase.release.rain_m = hour.rain_m.min(phase.release.water_m);
        phase.release
    }
}

/// Transient mixture. Ice and liquid coexist only at freezing.
#[derive(Default)]
struct Equilibrium {
    ice: f64,
    liquid: f64,
    temperature_c: f64,
    release: Release,
}

impl Equilibrium {
    fn transfer(&mut self, heat: f64) {
        let melt = self.ice.min(heat.max(0.));
        let freeze = self.liquid.min((-heat).max(0.));
        self.ice = (self.ice - melt) + freeze;
        self.liquid = (self.liquid - freeze) + melt;
        self.release.melt_m += melt;
        self.release.refreeze_m += freeze;
    }

    fn exchange(&mut self, cold: f64, atmosphere: Atmosphere) {
        let Atmosphere {
            at_freezing: q,
            loss_per_k: k,
        } = atmosphere;
        if self.ice == 0. {
            self.release.unused_potential_m = q;
            return;
        }

        // Under cooling first freeze any remaining water at 0 °C. Under
        // warming solve the time to the first 0 °C crossing analytically.
        let hours = if q < 0. {
            let frozen = self.liquid.min(-q);
            self.transfer(-frozen);
            (1. - frozen / -q).max(0.)
        } else if cold == 0. {
            0.
        } else if q == 0. {
            1.
        } else {
            let tau = ICE_HEAT_OVER_FUSION * self.ice / k;
            (tau * (cold / (tau * q)).ln_1p()).min(1.)
        };
        self.release.cold_hours = hours;
        if hours > 0. {
            let capacity = ICE_HEAT_OVER_FUSION * self.ice;
            let response = -(-hours * k / capacity).exp_m1();
            if q <= 0. || hours == 1. {
                let initial = -cold / capacity;
                self.temperature_c = (initial + (q / k - initial) * response).min(0.);
            }
            self.release.atmospheric_heat_m = (cold + q * capacity / k) * response;
        }
        let latent = q * (1. - hours);
        if q > 0. {
            self.release.unused_potential_m = (latent - self.ice).max(0.);
            self.transfer(latent);
        }
        self.release.atmospheric_heat_m += latent;
        self.release.atmospheric_heat_m -= self.release.unused_potential_m;
    }
}

#[cfg(test)]
#[path = "snowpack_tests.rs"]
mod tests;

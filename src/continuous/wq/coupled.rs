//! Experimental daily layer reaction. Masses in kg/ha, water in mm.
//! See docs/work-packages/20261212_coupled_n for assumptions and assays.
pub const RESIDUE_C: f64 = 0.44;
pub const CN: f64 = 8.;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Parameters {
    pub decay_multiplier: f64,
    pub efficiency: f64,
    pub microbial_cn: f64,
    pub turnover_rate: f64,
    pub turnover_return: f64,
    pub fresh_retained: f64,
    pub ammonium_share: f64,
    pub gas_rate: f64,
}

impl Default for Parameters {
    fn default() -> Self {
        Self {
            decay_multiplier: 1.,
            efficiency: 0.4,
            microbial_cn: CN,
            turnover_rate: 0.05,
            turnover_return: 0.5,
            fresh_retained: 0.2,
            ammonium_share: 0.,
            gas_rate: 0.08,
        }
    }
}

impl Parameters {
    // Return the nitrate and ammonium credits before microbial uptake.
    pub fn supply(self, released: f64, turnover: f64) -> [f64; 2] {
        let mineral = (1. - self.fresh_retained) * released;
        let ammonia = self.ammonium_share * mineral;
        [mineral - ammonia, ammonia + self.turnover_return * turnover]
    }
}

pub struct LayerDay {
    pub temp: f64,
    pub water: f64,
    pub saturation: f64,
    pub carbon_pct: f64,
    pub soil_mass: f64,
    pub decay: f64,
    pub residue: f64,
    pub fresh: f64,
    pub live: f64,
    pub ammonium: f64,
    pub nitrate: f64,
}

#[derive(Default, Debug)]
pub struct Transfers {
    pub fraction: f64,
    pub turnover: f64,
    pub released: f64,
    /// Nitrate and ammonium supplied before uptake, in that order.
    pub mineral: [f64; 2],
    pub active_n: f64,
    pub from_nh4: f64,
    pub from_no3: f64,
    pub gas: f64,
    pub processed_c: f64,
    pub respired_c: f64,
}

impl LayerDay {
    pub(super) fn gas_loss(
        &self,
        wet: f64,
        activity: f64,
        nitrate: f64,
        respiration: f64,
        gas_rate: f64,
    ) -> f64 {
        // Compare daily respiratory demand with one pore-air inventory
        // in C equivalents. At saturation the two wetness bounds coincide.
        let air = 1.05 * (self.saturation - self.water).max(0.);
        let pressure = if respiration > 0. {
            respiration / (respiration + air)
        } else {
            0.
        };
        let reduction = wet.powi(6) + (wet.powi(3) - wet.powi(6)) * pressure;
        let thermal = 0.1 + 0.9 * self.temp / (self.temp + (9.93 - 0.312 * self.temp).exp());
        let basal = 0.0003 * self.soil_mass * self.carbon_pct / 100. * activity;
        let potential = nitrate * -(-gas_rate * thermal * self.carbon_pct * reduction).exp_m1();
        // Five CH2O per four nitrate N.
        potential.min((14. / 15.) * (basal + respiration) * reduction)
    }

    pub(super) fn conditions(&self) -> Option<(f64, f64)> {
        conditions(self.temp, self.water, self.saturation)
    }

    #[cfg(test)]
    pub fn transfers(&self) -> Transfers {
        self.configured(Parameters::default())
    }

    pub fn configured(&self, p: Parameters) -> Transfers {
        let Some((wet, activity)) = self.conditions() else {
            return Transfers::default();
        };
        let fraction = (self.decay * p.decay_multiplier * activity).clamp(0., 1.);
        let turnover = p.turnover_rate * activity * self.live;
        let released = fraction * self.fresh;
        let carbon = RESIDUE_C * fraction * self.residue;
        let (mut t, remaining) =
            immobilize(p, carbon, released, turnover, self.ammonium, self.nitrate);
        t.fraction = fraction;
        t.gas = self.gas_loss(wet, activity, remaining, t.respired_c, p.gas_rate);
        t
    }
}

pub(super) fn conditions(temp: f64, water: f64, saturation: f64) -> Option<(f64, f64)> {
    if temp <= 0. || water <= 0. || saturation <= 0. {
        return None;
    }
    let wet = (water / saturation).min(1.);
    let activity = ((temp - 20.) / 10.).min(0.).exp2() * (wet / 0.6).min(1.);
    Some((wet, activity))
}

// Both placements fund microbial growth from ammonium first, then nitrate.
// Gas production is calculated once by the soil layer after this transfer.
pub(super) fn immobilize(
    p: Parameters,
    carbon: f64,
    released: f64,
    turnover: f64,
    ammonium: f64,
    nitrate: f64,
) -> (Transfers, f64) {
    let [no3, nh4] = p.supply(released, turnover);
    let nitrate = nitrate + no3;

    // Only opening biomass turns over. Demand is limited by both mineral donors.
    let demand = p.efficiency * carbon / p.microbial_cn;
    let from_nh4 = demand.min(ammonium + nh4);
    let from_no3 = (demand - from_nh4).min(nitrate);
    // At unit efficiency the C:N round trip can exceed processed
    // carbon by one ulp. The carbon ledger still checks the identity.
    let respiration = (carbon - p.microbial_cn * (from_nh4 + from_no3)).max(0.);

    (
        Transfers {
            turnover,
            released,
            mineral: [no3, nh4],
            active_n: p.fresh_retained * released + (1. - p.turnover_return) * turnover,
            from_nh4,
            from_no3,
            processed_c: carbon,
            respired_c: respiration,
            ..Default::default()
        },
        nitrate - from_no3,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    fn layer() -> LayerDay {
        LayerDay {
            temp: 20.,
            water: 30.,
            saturation: 50.,
            carbon_pct: 1.8,
            soil_mass: 1e6,
            decay: 0.05,
            residue: 1000.,
            fresh: 10.,
            live: 4.,
            ammonium: 0.2,
            nitrate: 50.,
        }
    }
    #[test]
    fn calibrated_donors_and_carbon_close() {
        let mut d = layer();
        d.ammonium = 0.;
        let p = Parameters {
            decay_multiplier: 2.,
            efficiency: 0.5,
            microbial_cn: 10.,
            turnover_rate: 0.25,
            turnover_return: 0.25,
            fresh_retained: 0.5,
            ammonium_share: 0.5,
            gas_rate: 0.,
        };
        let x = d.configured(p);
        let supply = x.mineral;
        assert_eq!(x.active_n, 1.25);
        assert_eq!((x.released, x.turnover, supply), (1., 1., [0.25, 0.5]));
        assert_eq!(x.from_nh4, 0.5);
        assert!((x.from_no3 - 1.7).abs() < 1e-12);
        assert!((x.processed_c - 44.).abs() < 1e-12);
        assert!((x.respired_c - 22.).abs() < 1e-12);
        assert_eq!(x.gas, 0.);
        let full = d.configured(Parameters {
            efficiency: 1.,
            microbial_cn: 7.7,
            ..p
        });
        assert!((0.0..1e-12).contains(&full.respired_c));
        d.nitrate = 0.;
        let x = d.configured(p);
        assert_eq!(x.from_no3, 0.25);
        assert!((x.respired_c - 36.5).abs() < 1e-12);
    }
    #[test]
    fn donor_order_and_starvation() {
        let mut d = layer();
        let x = d.transfers();
        assert!((x.from_nh4 - 0.3).abs() < 1e-12);
        assert!((x.from_no3 - 0.8).abs() < 1e-12);
        d.nitrate = 0.;
        let x = d.transfers();
        assert_eq!(x.from_no3, 0.4);
        assert_eq!(x.gas, 0.);
        d.residue = 0.;
        let x = d.transfers();
        assert_eq!(x.turnover, 0.2);
        assert_eq!(x.from_nh4 + x.from_no3, 0.);
    }
    #[test]
    fn moisture_and_carbon_limits() {
        let mut d = layer();
        for (temp, water) in [(0., 30.), (20., 0.)] {
            d.temp = temp;
            d.water = water;
            let x = d.transfers();
            assert_eq!(x.fraction + x.turnover + x.gas, 0.);
        }
        d.residue = 0.;
        d.water = 30.;
        let dry = d.transfers().gas;
        d.water = 50.;
        assert!(d.transfers().gas > dry && dry > 0.);
        d.carbon_pct = 0.;
        assert_eq!(d.transfers().gas, 0.);
    }
}

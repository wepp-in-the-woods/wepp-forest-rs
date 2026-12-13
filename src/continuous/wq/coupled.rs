//! Experimental daily layer reaction. Masses in kg/ha, water in mm.
//! See docs/work-packages/20261212_coupled_n for assumptions and assays.
pub const RESIDUE_C: f64 = 0.44;
pub const CN: f64 = 8.;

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
    pub from_nh4: f64,
    pub from_no3: f64,
    pub gas: f64,
    pub processed_c: f64,
    pub respired_c: f64,
}

impl LayerDay {
    pub(super) fn gas_loss(&self, wet: f64, activity: f64, nitrate: f64, respiration: f64) -> f64 {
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
        let potential = nitrate * -(-0.08 * thermal * self.carbon_pct * reduction).exp_m1();
        // Five CH2O per four nitrate N.
        potential.min((14. / 15.) * (basal + respiration) * reduction)
    }

    pub(super) fn conditions(&self) -> Option<(f64, f64)> {
        if self.temp <= 0. || self.water <= 0. || self.saturation <= 0. {
            return None;
        }
        let wet = (self.water / self.saturation).min(1.);
        let activity = ((self.temp - 20.) / 10.).min(0.).exp2() * (wet / 0.6).min(1.);
        Some((wet, activity))
    }

    pub fn transfers(&self) -> Transfers {
        let Some((wet, activity)) = self.conditions() else {
            return Transfers::default();
        };
        let fraction = (self.decay * activity).clamp(0., 1.);
        let turnover = 0.05 * activity * self.live;
        let released = fraction * self.fresh;
        let nitrate = self.nitrate + 0.8 * released;

        // Assimilate up to 40% of decayed C at C:N 8. Only opening
        // biomass turns over. Half returns to NH4, half to active humus.
        let carbon = RESIDUE_C * fraction * self.residue;
        let demand = 0.4 * carbon / CN;
        let from_nh4 = demand.min(self.ammonium + 0.5 * turnover);
        let from_no3 = (demand - from_nh4).min(nitrate);
        let respiration = carbon - CN * (from_nh4 + from_no3);

        let gas = self.gas_loss(wet, activity, nitrate - from_no3, respiration);
        Transfers {
            fraction,
            turnover,
            released,
            from_nh4,
            from_no3,
            gas,
            processed_c: carbon,
            respired_c: respiration,
        }
    }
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

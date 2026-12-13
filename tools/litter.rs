//! Research module for the isolated incubation and scratch hillslope builds.
//! See docs/work-packages/20261212_litter_supply for parameter sources.
use super::coupled::{LayerDay, RESIDUE_C, Transfers};

#[derive(Default, Clone)]
pub struct Litter {
    remaining_c: f64,
    remaining_n: f64,
    structural_c: f64,
    structural_n: f64,
    lignin_c: f64,
    pub live_c: f64,
}

pub struct Trial {
    pub split: bool,
    pub limit: bool,
    pub net: bool,
    pub flexible: bool,
    pub lignin: f64,
}

#[derive(Default)]
pub struct Flow {
    pub transfer: Transfers,
    pub direct: f64,
    pub excess: f64,
    pub active: f64,
    pub mineral: f64,
    pub turnover_c: f64,
    pub limited: bool,
}

// Only new additions acquire a new partition. Carry structural lignin
// as a subset of structural C, removing both at the same fractional rate.
impl Litter {
    fn add(&mut self, c: f64, n: f64, lignin: f64) {
        assert!(c >= -1e-9 && n >= -1e-9);
        if c <= 0. {
            return;
        }
        let nitrogen = n / (2.5 * c);
        let metabolic = if nitrogen > 0.0001 {
            (0.85 - 0.013 * lignin / nitrogen).clamp(0.2, 1. - lignin)
        } else {
            0.2
        };
        let structural = c * (1. - metabolic);
        self.structural_c += structural;
        self.structural_n += (structural / 150.).min(n.max(0.));
        self.lignin_c += lignin * c;
    }

    pub fn step(&mut self, d: &LayerDay, trial: &Trial) -> Flow {
        self.step_with_turnover(d, trial, 0.05, 0.5, 0.)
    }

    // Only the part returned immediately can support today's growth.
    // The caller accounts for retained and delayed N separately.
    pub fn step_with_turnover(
        &mut self,
        d: &LayerDay,
        trial: &Trial,
        rate: f64,
        immediate: f64,
        ammonium_share: f64,
    ) -> Flow {
        assert!((0.0..=1.).contains(&rate) && (0.0..=1.).contains(&immediate));
        let Some((wet, activity)) = d.conditions() else {
            return Flow::default();
        };
        let c = d.residue * RESIDUE_C;
        if trial.split {
            self.add(
                c - self.remaining_c,
                d.fresh - self.remaining_n,
                trial.lignin,
            );
        }
        assert!(self.lignin_c <= self.structural_c + 1e-9);
        assert!(self.structural_c <= c + 1e-9 && self.structural_n <= d.fresh + 1e-9);
        let sc = self.structural_c.min(c);
        let sn = self.structural_n.min(d.fresh);
        let fast = (activity * d.decay).clamp(0., 1.);
        let slow = if sc > 0. {
            (fast * (0.01342 / 0.05068) * (-3. * self.lignin_c / sc).exp()).min(1.)
        } else {
            0.
        };
        let potential = [(c - sc) * fast, sc * slow];
        let release = [(d.fresh - sn) * fast, sn * slow];
        let turnover = rate * activity * d.live;
        let turnover_c = rate * activity * self.live_c;
        let nh4 = d.ammonium + immediate * turnover;
        let supply = nh4 + d.nitrate;
        // DSSAT soil SOM1 response, applied only to today's growth.
        // The incubation geometry is 1.25 g/cm3.
        let cn = if trial.flexible {
            let depth_cm = d.soil_mass / 125000.;
            14. - 8. * (supply / (2.5 * depth_cm)).clamp(0., 1.)
        } else {
            8.
        };
        let available = if trial.net { 1. } else { 0.8 };
        let deficit: [f64; 2] =
            std::array::from_fn(|i| 0.4 * potential[i] / cn - available * release[i]);
        let need: f64 = deficit.iter().map(|v| v.max(0.)).sum();
        let surplus: f64 = deficit.iter().map(|v| (-v).max(0.)).sum();
        let factor = if trial.limit && need > supply + surplus {
            (supply + surplus) / need
        } else {
            1.
        };
        let scale = deficit.map(|v| if v > 0. { factor } else { 1. });
        let processed_c = potential[0] * scale[0] + potential[1] * scale[1];
        let released = (release[0] * scale[0] + release[1] * scale[1]).min(d.fresh);
        let demand = 0.4 * processed_c / cn;
        let direct = if trial.net { released.min(demand) } else { 0. };
        assert!((0.0..=1.).contains(&ammonium_share));
        let active = if trial.net { 0. } else { 0.2 * released };
        let (mineral, excess) = if trial.net {
            (0., released - direct)
        } else {
            let available = 0.8 * released;
            let ammonium = ammonium_share * available;
            (available - ammonium, ammonium)
        };
        let nitrate = d.nitrate + mineral;
        let from_nh4 = (demand - direct).min(nh4 + excess);
        let from_no3 = (demand - direct - from_nh4).min(nitrate);
        let growth = cn * (direct + from_nh4 + from_no3);
        if trial.limit {
            assert!((growth - 0.4 * processed_c).abs() < 1e-9);
        }
        let respired_c = processed_c - growth;
        let gas = d.gas_loss(wet, activity, nitrate - from_no3, respired_c, 0.08);
        let fraction = if c > 0. {
            (processed_c / c).min(1.)
        } else {
            0.
        };
        self.live_c += growth - turnover_c;
        self.remaining_c = c * (1. - fraction);
        self.remaining_n = d.fresh - released;
        self.structural_c = sc * (1. - slow * scale[1]);
        self.structural_n = sn * (1. - slow * scale[1]);
        self.lignin_c *= 1. - slow * scale[1];
        Flow {
            direct,
            excess,
            active,
            mineral,
            turnover_c,
            limited: factor < 1.,
            transfer: Transfers {
                fraction,
                turnover,
                released,
                from_nh4,
                from_no3,
                gas,
                processed_c,
                respired_c,
            },
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn day() -> LayerDay {
        LayerDay {
            temp: 20.,
            water: 30.,
            saturation: 50.,
            carbon_pct: 1.8,
            soil_mass: 1e6,
            decay: 1.,
            residue: 100. / RESIDUE_C,
            fresh: 1.,
            live: 0.,
            ammonium: 0.5,
            nitrate: 1.5,
        }
    }
    fn trial() -> Trial {
        Trial {
            split: false,
            limit: true,
            net: true,
            flexible: false,
            lignin: 0.12,
        }
    }
    #[test]
    fn limited_source_and_recipient() {
        let mut litter = Litter::default();
        let f = litter.step(&day(), &trial());
        assert!(f.limited);
        assert_eq!(
            (f.transfer.processed_c, f.transfer.respired_c, litter.live_c),
            (50., 30., 20.)
        );
        assert_eq!(
            (f.direct, f.transfer.from_nh4, f.transfer.from_no3),
            (0.5, 0.5, 1.5)
        );
    }
    #[test]
    fn nitrogen_rich_source_and_no_supply() {
        let mut d = day();
        d.nitrate = 0.;
        d.ammonium = 0.;
        let mut litter = Litter::default();
        assert_eq!(litter.step(&d, &trial()).transfer.processed_c, 0.);
        d.fresh = 8.;
        let f = litter.step(&d, &trial());
        assert_eq!((f.direct, f.excess, f.transfer.from_no3), (5., 3., 0.));
    }
    #[test]
    fn partition_matches_native_without_direct_absorption() {
        let mut litter = Litter::default();
        litter.add(1430.77051, 25.3348686, 0.12);
        assert!((litter.structural_c - 529.742737).abs() < 0.001);
        assert!((litter.structural_n - 3.53161836).abs() < 1e-5);
        assert!((litter.lignin_c - 171.692459).abs() < 0.001);
    }
    #[test]
    fn no_repartition_or_turnover_on_frozen_day() {
        let mut d = day();
        let mut litter = Litter::default();
        let mut t = trial();
        t.split = true;
        d.temp = 0.;
        assert_eq!(litter.step(&d, &t).transfer.processed_c, 0.);
        d.temp = 20.;
        let f = litter.step(&d, &t);
        d.residue *= 1. - f.transfer.fraction;
        d.fresh -= f.transfer.released;
        d.decay = 0.;
        let old = litter.structural_c;
        litter.step(&d, &t);
        assert!((old - litter.structural_c).abs() < 1e-10);
    }
}

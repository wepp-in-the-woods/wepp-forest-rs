//! Established perennial branch of Forest INIT1/INITGR/GROW, EVAPPM and SWU.
use super::soil::Layer;
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;
use openwepp_input_contract::parsers::management::{InitialCroplandData, PlantCroplandData};
pub struct Plant {
    pub mass: f32,
    pub cover: f32,
    pub height: f32,
    pub lai: f32,
    pub root: f32,
    pub residue: f32,
    pub standing: f32,
}
// INFILE bounds the initial canopy fraction before INITGR inverts the cover curve.
fn initial_biomass(cover: f32, coefficient: f32) -> f32 {
    if coefficient > 0. {
        (-(1. - cover.min(0.999)).ln() / coefficient).max(0.)
    } else {
        0.
    }
}

impl Plant {
    pub fn new(crop: &PlantCroplandData, cover: f32, residue: f32, depth: f32) -> Self {
        let mass = initial_biomass(cover, crop.canopy_line[0] as f32);
        let mut p = Self {
            mass,
            cover,
            height: 0.,
            lai: 0.,
            root: depth.min(crop.residue_line[5] as f32),
            residue,
            standing: 0.,
        };
        p.update(crop);
        p
    }
    pub fn update(&mut self, crop: &PlantCroplandData) {
        self.cover = 1. - (-crop.canopy_line[0] as f32 * self.mass).exp();
        self.height =
            (1. - (-crop.canopy_line[1] as f32 * self.mass).exp()) * crop.growth_line[7] as f32;
        self.lai = crop.terminal_line[1] as f32 * self.mass
            / (self.mass + 0.2756 * (-13.6 * self.mass).exp());
    }
    pub fn evaporation(
        &self,
        day: &Day,
        elev: f32,
        potential_rad: f32,
        kcb: f32,
        rawp: f32,
        resint: f32,
        layers: &mut [Layer],
    ) -> (f32, f32) {
        let (hi, lo) = (day.tmax as f32, day.tmin as f32);
        let t = (hi + lo) / 2.;
        let vapor = |v: f32| 0.6108 * (17.27 * v / (v + 237.3)).exp();
        let ed = vapor(day.tdpt as f32);
        let ee = (vapor(hi) + vapor(lo)) / 2.;
        let ra = day.rad as f32 / 23.9;
        let rso = potential_rad / 0.04184 / 23.9;
        let rbo =
            (0.34 - 0.14 * ed.sqrt()) * 4.9e-9 * ((hi + 273.2).powi(4) + (lo + 273.2).powi(4)) / 2.
                * (1.35 * ra / rso - 0.35);
        let wind = day.vwind as f32 * 4.87 / (67.8f32 * 10. - 5.42).ln();
        let dlt = 4098. / (t + 237.3).powi(2) * vapor(t);
        let gma = 0.000665 * 101.3 * (1. - 0.0065 * elev / 293.).powf(5.26);
        let eto = (0.408 * dlt * (ra * 0.77 - rbo) + gma * 900. / (t + 273.) * (ee - ed) * wind)
            / (dlt + gma * (1. + 0.34 * wind));
        let adjust = (0.04 * (wind - 2.) - 0.004 * (ed / vapor(hi) * 100. - 45.))
            * (self.height / 3.).powf(0.3);
        let kcbadj = if self.lai > 0. && self.root > 0. {
            kcb + adjust
        } else {
            0.
        };
        let shade = (-0.45 * self.lai).exp();
        let etke = if kcbadj > 0. { kcbadj * shade } else { 1.2 };
        let l = &layers[0];
        let tew = 1000. * (l.theta_fc - 0.3 * l.wp) * l.dz;
        let rew = 57.856 * (l.theta_fc - l.wp) + 0.280;
        let wfevp = 1000. * (l.st + 0.7 * l.wp * l.dz);
        let kr = if tew - wfevp <= rew {
            1.
        } else {
            (wfevp / (tew - rew)).powi(2)
        };
        let mut taw = 0.;
        let mut wf = 0.;
        let mut top = 0.;
        for l in layers.iter() {
            let dz = (self.root - top).min(l.dz);
            taw += 1000. * (l.theta_fc - l.wp) * dz;
            if top + l.dz >= self.root {
                // Complete the root-zone sum with a partial terminal layer.
                wf += l.st * 1000. * dz / l.dz;
                break;
            }
            wf += 1000. * l.st;
            top += l.dz;
        }
        let deficit = taw * (1. - rawp - 0.04 * (5. - kcbadj * eto));
        let ks = if deficit <= 0. {
            1.
        } else {
            (wf / deficit).min(1.)
        };
        let ep = eto * ks * kcbadj * (1. - shade) * 0.001;
        let pot = eto * etke * 0.001;
        let es = if pot > resint {
            let ke = (etke * kr)
                .min((-0.5 * ((self.standing + self.residue) + 0.1)).exp() * (1.2 + adjust));
            ke * (pot - resint) / etke + resint
        } else {
            pot
        };
        let draw = (es - resint).min(layers[0].st);
        layers[0].st -= draw;
        (ep, draw + resint)
    }
    pub fn uptake(&self, layers: &mut [Layer], ep: f32, tolerance: f32) -> f32 {
        let mut used = 0.;
        let mut z = 0.;
        for l in layers {
            z += l.dz;
            let target = (1. - (-3.065 * z.min(self.root) / self.root).exp()) * ep / 0.953346;
            let draw = ((target - used) * (l.st / (tolerance * l.ul)).min(1.)).clamp(0., l.st);
            l.st -= draw;
            used += draw;
            if z >= self.root {
                break;
            }
        }
        used
    }
}

// INFILE sets the starting geometry before FRCFAC blends the rill and
// interrill portions of each metre of surface.
pub(super) fn rill_geometry(ini: &InitialCroplandData) -> (f32, f32) {
    let spacing = if ini.residue_line[4] > 0. {
        ini.residue_line[4] as f32
    } else {
        1.
    };
    let width = if ini.thaw_line[4] > 0. {
        ini.thaw_line[4] as f32
    } else if ini.rtyp == 1 {
        0.15
    } else {
        spacing
    };
    (spacing, width.min(spacing))
}

// DECOMP and COVCAL on the zero-production cropland paths.
pub(super) struct ResidueCover {
    ridge_mass: f32,
    rill_mass: f32,
    standing: f32,
    cf: f32,
    standing_fraction: f32,
    basal: f32,
    harvest_mass: f32,
}
impl ResidueCover {
    pub(super) fn new(ini: &InitialCroplandData, res: &PlantCroplandData) -> Self {
        let cf = res.canopy_line[4] as f32;
        let mass = |fraction: f64| -(1. - (fraction as f32).min(0.999)).ln() / cf;
        let space = res.residue_line[4] as f32;
        #[allow(clippy::approx_constant)] // INIT1 uses 3.14 for the stem area.
        let basal = 3.14 * (res.canopy_line[9] as f32).powi(2) / (4. * space * space);
        let harvest_mass = -(1f32 - 0.95).ln() / res.canopy_line[0] as f32
            * (res.canopy_line[7] / res.growth_line[7]) as f32;
        Self {
            ridge_mass: mass(ini.base_line[5]),
            rill_mass: mass(ini.residue_line[2]),
            standing: 0.,
            cf,
            standing_fraction: res.growth_line[3] as f32,
            basal,
            harvest_mass,
        }
    }
    pub(super) fn mass(&self, ridge_fraction: f32) -> f32 {
        ridge_fraction * self.ridge_mass + (1. - ridge_fraction) * self.rill_mass
    }
    pub(super) fn advance(&mut self, plant: &mut Plant, ridge_fraction: f32) -> (f32, f32) {
        let prior = self.standing.max(0.00001);
        self.standing = prior * self.standing_fraction;
        self.ridge_mass = self.ridge_mass.max(0.00001) + (prior - self.standing);
        self.rill_mass = self.rill_mass.max(0.00001) + (prior - self.standing);
        plant.residue = self.mass(ridge_fraction);
        plant.standing = self.standing;
        let standing_cover = (self.standing / self.harvest_mass).min(1.) * self.basal;
        let cover = |mass: f32| (1. - (-self.cf * mass).exp() + standing_cover).min(0.999);
        (cover(self.ridge_mass), cover(self.rill_mass))
    }
}

#[cfg(test)]
mod tests {
    use super::initial_biomass;

    #[test]
    fn refuge_initial_canopy_uses_forest_input_bound() {
        // P1 original input and dated Forest INITGR biomass in kg/m².
        assert!((initial_biomass(89., 14.) - 0.493412018).abs() < 1e-7);
        assert_eq!(initial_biomass(0.5, 0.), 0.);
    }
}

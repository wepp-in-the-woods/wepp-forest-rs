//! Established perennial branch of Forest INIT1/INITGR/GROW, EVAPPM and SWU.
use super::portable::{exp, pow};
use super::soil::Layer;
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;
use openwepp_input_contract::parsers::management::{InitialCroplandData, PlantCroplandData};

// GROW uses this rounded angle in the heat and temperature stress curves.
#[allow(clippy::approx_constant)]
pub(super) const GROW_HALF_PI: f32 = 1.5708;

// Forest GROW updates HIA and its prior heat response for both
// management classes, before the senescence and nutrient checks.
#[derive(Clone, Copy, Default)]
pub(super) struct HarvestIndex {
    pub(super) value: f32,
    pub(super) heat_fraction: f32,
}

impl HarvestIndex {
    pub(super) fn advance(&mut self, fraction: f32, potential: f32, water_stress: f32) {
        let previous = if self.value > 0. {
            self.heat_fraction
        } else {
            0.
        };
        self.heat_fraction = fraction / (fraction + (6.5 - 10. * fraction).exp());
        self.value += potential * (self.heat_fraction - previous);
        let phase = if fraction > 0.3 && fraction < 0.9 {
            (GROW_HALF_PI * (fraction - 0.3) / 0.3).sin()
        } else {
            0.
        };
        self.value = (self.value
            - potential * (1. - 1. / (1. + 0.01 * phase * (0.9 - water_stress))))
            .clamp(0., potential);
    }
}

/// Post-growth balance. ET and remaining canopy storage are in metres.
pub(super) struct PlantWaterUse {
    pub et: f32,
    pub carry: f32,
    pub stress: f32,
}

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
pub(super) fn initial_biomass(cover: f32, coefficient: f32) -> f32 {
    if coefficient > 0. {
        (-(1. - cover.min(0.999)).ln() / coefficient).max(0.)
    } else {
        0.
    }
}

impl Plant {
    pub(super) fn shed_shoots(
        &mut self,
        loss: f32,
        live_mass: &mut f32,
        residue: &mut ResidueCover,
    ) {
        let previous = self.mass;
        self.mass = (self.mass - loss).max(0.);
        let shed = previous - self.mass;
        if shed > 0. {
            *live_mass = (*live_mass - shed).clamp(0., self.mass);
        }
        residue.add_flat(shed);
    }

    pub(super) fn unplanted(residue: f32) -> Self {
        Self {
            mass: 0.,
            cover: 0.,
            height: 0.,
            lai: 0.,
            root: 0.,
            residue,
            standing: 0.,
        }
    }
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
        radpot_ly: f32,
        kcb: f32,
        rawp: f32,
        resint: f32,
        layers: &mut [Layer],
    ) -> (f32, f32) {
        let (hi, lo) = (day.tmax as f32, day.tmin as f32);
        let t = (hi + lo) / 2.;
        let saturation = |v: f32| exp(17.27 * v / (v + 237.3));
        let vapor = |v: f32| 0.6108 * saturation(v);
        let ed = vapor(day.tdpt as f32);
        let ee = (vapor(hi) + vapor(lo)) / 2.;
        let ra = day.rad as f32 / 23.9;
        let rso = radpot_ly / 23.9;
        let rbo =
            (0.34 - 0.14 * ed.sqrt()) * 4.9e-9 * ((hi + 273.2).powi(4) + (lo + 273.2).powi(4)) / 2.
                * (1.35 * ra / rso - 0.35);
        let wind = day.vwind as f32 * 4.87 / (67.8f32 * 10. - 5.42).ln();
        let dlt = 4098. / (t + 237.3).powi(2) * 0.6108 * saturation(t);
        let gma = 0.000665 * (101.3 * pow(1. - 0.0065 * elev / 293., 5.26));
        let eto = (0.408 * dlt * (ra * 0.77 - rbo) + gma * (900. / (t + 273.)) * (ee - ed) * wind)
            / (dlt + gma * (1. + 0.34 * wind));
        let adjust = (0.04 * (wind - 2.) - 0.004 * (ed / vapor(hi) * 100. - 45.))
            * pow(self.height / 3., 0.3);
        let kcbadj = if self.lai > 0. && self.root > 0. {
            kcb + adjust
        } else {
            0.
        };
        let shade = exp(-0.45 * self.lai);
        let etke = if kcbadj > 0. { kcbadj * shade } else { 1.2 };
        let l = &layers[0];
        // EVAPPM integrates the top 100 mm. Keep the thickness factors
        // separate even when the first layer spans exactly this depth.
        const EPDP: f32 = 0.1;
        let tew = 1000. * (l.theta_fc - 0.3 * l.wp) * EPDP;
        let rew = (57.856 * (l.theta_fc - l.wp) + 0.280) * EPDP / EPDP;
        let wfevp = 1000. * (l.st * EPDP / l.dz + 0.7 * l.wp * EPDP);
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
        let raw = (rawp + 0.04 * (5. - kcbadj * eto)) * taw;
        let deficit = taw - raw;
        let ks = if deficit <= 0. || taw - wf <= raw {
            1.
        } else {
            wf / deficit
        };
        let ep = eto * ks * (kcbadj * (1. - shade)) * 0.001;
        let pot = eto * etke * 0.001;
        let es = if pot > resint {
            let ke = (etke * kr)
                .min(exp(-0.5 * ((self.standing + self.residue) + 0.1)) * (1.2 + adjust));
            ke * (pot - resint) / etke + resint
        } else {
            pot
        };
        let draw = (es - resint).min(layers[0].st);
        layers[0].st -= draw;
        (ep, draw + resint)
    }
    // Forest WATBAL and WATBAL_HOURLY after growth. SWU defines
    // stress as uptake / root demand, or 1 when there is no demand.
    pub(super) fn water_use(
        &self,
        layers: &mut [Layer],
        ep: f32,
        intercepted: f32,
        crop_tolerance: f64,
    ) -> PlantWaterUse {
        if ep <= 0. || self.root <= 0. {
            // WATBAL clears PINTLV before dispatch. Only a wet canopy
            // enters the interception balance when SWU is bypassed.
            let (et, carry) = if intercepted > 0. {
                (ep.min(intercepted), (intercepted - ep).max(0.))
            } else {
                (0., 0.)
            };
            return PlantWaterUse {
                et,
                carry,
                stress: 1.,
            };
        }

        let carry = (intercepted - ep).max(0.);
        let demand = (ep - intercepted).max(0.);
        let (uptake, stress) = if demand > 0. {
            let tolerance = if crop_tolerance <= 0. {
                0.25
            } else {
                (crop_tolerance as f32).clamp(0.1, 0.4)
            };
            let actual = self.uptake(layers, demand, tolerance);
            (actual, actual / demand)
        } else {
            (0., 1.)
        };
        PlantWaterUse {
            et: uptake + intercepted - carry,
            carry,
            stress,
        }
    }

    pub fn uptake(&self, layers: &mut [Layer], ep: f32, tolerance: f32) -> f32 {
        if ep <= 0. {
            return 0.;
        }
        let mut used = 0.;
        let mut z = 0.;
        for l in layers {
            z += l.dz;
            let target = (1. - exp(-3.065 * z.min(self.root) / self.root)) * ep / 0.953346;
            // SWU scales the unmet demand before dividing by the stress threshold.
            let limit = tolerance * l.ul;
            let mut draw = target - used;
            if l.st < limit {
                draw = draw * l.st / limit;
            }
            draw = draw.min(l.st);
            if draw < 1e-10 {
                draw = 0.;
            }
            l.st -= draw;
            if l.st < 1e-10 {
                l.st = 0.;
            }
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

// Forest COVCAL, after DECOMP and before SOIL can reset the rill width.
pub(super) fn composite_cover(spacing: f32, width: f32, interrill: f32, rill: f32) -> f32 {
    let w = (spacing - width) / spacing;
    // COVCAL divides width by spacing directly. Subtracting the rounded
    // interrill weight from one can change the water intercepted by IDAT.
    w * interrill + (width / spacing) * rill
}

// Forest INIT1 and RTPART. The unassigned mass is below 60 cm.
pub(super) fn root_bands(
    [top, middle, bottom]: [f32; 3],
    depth: f32,
    previous_mass: f32,
    mass: f32,
) -> [f32; 3] {
    let gain = mass - previous_mass;
    if depth <= 0.15 {
        [mass, 0., 0.]
    } else if depth <= 0.30 {
        [top + 0.6 * gain, middle + 0.4 * gain, 0.]
    } else if depth <= 0.60 {
        [
            top + 0.45 * gain,
            middle + 0.30 * gain,
            bottom + 0.25 * gain,
        ]
    } else {
        [
            top + 0.42 * gain,
            middle + 0.28 * gain,
            bottom + 0.20 * gain,
        ]
    }
}

// Forest INIT1, DECOMP, COVCAL and RESUP. Slot zero is the most recent
// harvest. RESUP merges older residue into the third slot.
#[derive(Clone, Copy, Default)]
struct Cohort {
    ridge: f32,
    rill: f32,
    buried: f32,
    cf: f32,
    mfocod: usize,
    diameter: f32,
    surface_rate: f32,
}
#[derive(Clone, Copy, Default)]
struct DeadRoots {
    shallow: f32,
    deep: f32,
    rate: f32,
}
pub(super) struct ResidueCover {
    cohorts: Vec<Cohort>,
    roots: Vec<DeadRoots>,
    pub(super) transferred_roots: bool,
    pub(super) standing: f32,
    standing_slot: usize,
    standing_fraction: f32,
    basal: f32,
    harvest_mass: f32,
}
impl ResidueCover {
    pub(super) fn new(ini: &InitialCroplandData, res: &PlantCroplandData) -> Self {
        let cf = res.canopy_line[4] as f32;
        let mass = |fraction: f64| -(1. - (fraction as f32).min(0.999)).ln() / cf;
        let space = res.residue_line[4] as f32;
        let basal =
            std::f32::consts::PI * (res.canopy_line[9] as f32).powi(2) / (4. * space * space);
        let harvest_mass = -(1f32 - 0.95).ln() / res.canopy_line[0] as f32
            * (res.canopy_line[7] / res.growth_line[7]) as f32;
        Self {
            cohorts: vec![Cohort {
                ridge: mass(ini.base_line[5]),
                rill: mass(ini.residue_line[2]),
                buried: ini.terminal_line[1] as f32,
                cf,
                mfocod: res.mfocod,
                surface_rate: res.residue_line[0] as f32,
                diameter: res.canopy_line[9] as f32,
            }],
            transferred_roots: false,
            roots: vec![DeadRoots {
                shallow: ini.terminal_line[0] as f32,
                deep: 0.,
                rate: res.residue_line[1] as f32,
            }],
            standing: 0.,
            standing_slot: 0,
            standing_fraction: res.growth_line[3] as f32,
            basal,
            harvest_mass,
        }
    }

    pub(super) fn set_row_width(&mut self, res: &PlantCroplandData, row_width: f32) {
        let space = res.residue_line[4] as f32;
        let stem_area = std::f32::consts::PI * (res.canopy_line[9] as f32).powi(2) / 4.;
        self.basal = stem_area / (space * row_width);
    }

    pub(super) fn decay(
        &mut self,
        temp: f32,
        rain: f32,
        layers: &[Layer],
        frozen_depths: [f32; 2],
    ) {
        let top = &layers[..2];
        let depth: f32 = top.iter().map(|l| l.dz).sum();
        // DECOMP reads SOILW from WATBAL: dry-point water is liquid only over unfrozen thickness.
        let water = top
            .iter()
            .zip(frozen_depths)
            .map(|(layer, frozen)| layer.st + layer.wp * (layer.dz - frozen))
            .sum::<f32>()
            / depth;
        let por = Layer::tillage_porosity(&top[0], &top[1]);
        let (stand_idx, flat_idx) = decay_indices(temp, rain, water, por);
        self.decay_stocks(stand_idx, flat_idx);
    }

    fn decay_stocks(&mut self, stand_idx: f32, flat_idx: f32) {
        self.standing *= exp(-stand_idx * self.cohorts[self.standing_slot].surface_rate);
        for c in &mut self.cohorts {
            let flat = exp(-flat_idx * c.surface_rate);
            c.buried = (c.buried * flat).max(1e-5);
            c.ridge = (c.ridge * flat).max(1e-5);
            c.rill = (c.rill * flat).max(1e-5);
        }
        for r in &mut self.roots {
            let factor = exp(-flat_idx * r.rate);
            r.shallow = (r.shallow * factor).max(1e-5);
            r.deep *= factor;
        }
    }
    pub(super) fn buried(&self) -> f32 {
        self.cohorts.iter().map(|c| c.buried).sum()
    }
    pub(super) fn dead_root(&self) -> f32 {
        self.roots.iter().map(|r| r.shallow).sum()
    }
    pub(super) fn mass(&self, w: f32) -> f32 {
        self.cohorts
            .iter()
            .map(|c| w * c.ridge + (1. - w) * c.rill)
            .sum()
    }
    pub(super) fn add_standing(&mut self, mass: f32) {
        self.standing += mass;
    }
    pub(super) fn add_flat(&mut self, mass: f32) {
        self.cohorts[self.standing_slot].ridge += mass;
        self.cohorts[self.standing_slot].rill += mass;
    }
    pub(super) fn thermal_depth(&self, w: f32) -> f32 {
        self.cohorts
            .iter()
            .map(|c| {
                let factor = if (0.03..=0.06).contains(&c.diameter) {
                    0.174
                } else if (0.001..0.007).contains(&c.diameter) {
                    0.3
                } else {
                    0.6
                };
                (w * c.ridge + (1. - w) * c.rill) / (100. * factor)
            })
            .sum()
    }

    fn start_cohort(&mut self, crop: &PlantCroplandData, mass: f32) {
        if self.cohorts.len() == 3 {
            let oldest = self.cohorts.pop().unwrap();
            self.cohorts[1].ridge += oldest.ridge;
            self.cohorts[1].rill += oldest.rill;
            self.cohorts[1].buried += oldest.buried;
        }
        self.cohorts.insert(
            0,
            Cohort {
                ridge: mass,
                rill: mass,
                cf: crop.canopy_line[4] as f32,
                mfocod: crop.mfocod,
                diameter: crop.canopy_line[9] as f32,
                surface_rate: crop.residue_line[0] as f32,
                buried: 1e-5,
            },
        );
    }

    pub(super) fn add_residue(&mut self, added: &PlantCroplandData, mass: f32) {
        if self.standing_slot == 2 {
            // The pooled oldest cohort must keep the standing crop's parameters.
            self.cohorts.swap(1, 2);
        }
        self.start_cohort(added, mass);
        self.standing_slot = (self.standing_slot + 1).min(2);
    }

    pub(super) fn partition(&mut self, crop: &PlantCroplandData, row_width: f32, peak_mass: f32) {
        self.standing_slot = 0;
        self.start_cohort(crop, 0.);
        self.standing_fraction = crop.growth_line[3] as f32;
        #[allow(clippy::approx_constant)]
        let stem_area = 3.14159 * (crop.canopy_line[9] as f32 / 2.).powi(2);
        self.basal = stem_area / (crop.residue_line[4] as f32 * row_width);
        self.harvest_mass =
            (peak_mass * (crop.canopy_line[7] as f32 / crop.growth_line[7] as f32)).max(0.1);
    }
    pub(super) fn harvest(
        &mut self,
        crop: &PlantCroplandData,
        mass: f32,
        part: f32,
        shallow_roots: f32,
        total_roots: f32,
    ) {
        self.add_flat(mass * (1. - part));
        self.standing += mass * part;
        self.transfer_roots(crop, shallow_roots, total_roots);
    }

    pub(super) fn terminate_perennial(
        &mut self,
        crop: &PlantCroplandData,
        row_width: f32,
        peak_mass: f32,
        above_ground: f32,
        shallow_roots: f32,
        total_roots: f32,
    ) {
        self.partition(crop, row_width, peak_mass);
        // Termination leaves new dry matter standing, with no transfer to the buried pool.
        self.cohorts[0].buried = 0.;
        self.retain_stubble_and_roots(crop, above_ground, shallow_roots, total_roots);
    }

    pub(super) fn retain_stubble_and_roots(
        &mut self,
        crop: &PlantCroplandData,
        mass: f32,
        shallow_roots: f32,
        total_roots: f32,
    ) {
        self.standing += mass;
        self.transfer_roots(crop, shallow_roots, total_roots);
    }

    fn transfer_roots(&mut self, crop: &PlantCroplandData, shallow_roots: f32, total_roots: f32) {
        self.transferred_roots = true;
        if self.roots.len() == 3 {
            let oldest = self.roots.pop().unwrap();
            self.roots[1].shallow += oldest.shallow;
            self.roots[1].deep += oldest.deep;
        }
        self.roots.insert(
            0,
            DeadRoots {
                shallow: shallow_roots,
                deep: (total_roots - shallow_roots).max(0.),
                rate: crop.residue_line[1] as f32,
            },
        );
    }

    #[cfg(test)]
    pub(super) fn deep_dead_roots(&self) -> f32 {
        self.roots.iter().map(|r| r.deep).sum()
    }

    pub(super) fn flatten(&mut self) {
        let prior = self.standing.max(1e-5);
        self.standing = prior * self.standing_fraction;
        let c = &mut self.cohorts[self.standing_slot];
        c.ridge = c.ridge.max(1e-5) + (prior - self.standing);
        c.rill = c.rill.max(1e-5) + (prior - self.standing);
    }
    // DECOMP applies the scheduled cut after natural flattening and before tillage.
    pub(super) fn cut_standing(&mut self, fraction: f32) {
        let prior = self.standing;
        self.standing *= 1. - fraction;
        self.add_flat(prior - self.standing);
    }
    pub(super) fn burn(&mut self, standing_fraction: f32, flat_fraction: f32) {
        self.standing *= 1. - standing_fraction;
        self.remove_flat(flat_fraction);
    }
    pub(super) fn remove_flat(&mut self, fraction: f32) {
        for cohort in &mut self.cohorts {
            cohort.ridge *= 1. - fraction;
            cohort.rill *= 1. - fraction;
        }
    }

    pub(super) fn till(
        &mut self,
        op: &openwepp_input_contract::parsers::management::OperationCroplandData,
        w: f32,
    ) {
        let (mfo, _) = super::tillage::intensities(op, self.cohorts[self.standing_slot].mfocod);
        let moved = super::tillage::flatten(&mut self.standing, mfo);
        self.add_flat(moved);
        for c in &mut self.cohorts {
            let (mfo, rmfo) = super::tillage::intensities(op, c.mfocod);
            super::tillage::mix(&mut c.ridge, &mut c.rill, &mut c.buried, c.cf, mfo, rmfo, w);
        }
    }
    pub(super) fn cover(&self, plant: &mut Plant, w: f32) -> (f32, f32) {
        plant.residue = self.mass(w);
        plant.standing = self.standing;
        let stand = if self.harvest_mass > 0. {
            (self.standing / self.harvest_mass).min(1.) * self.basal
        } else {
            0.
        };
        let ridge: f32 = self.cohorts.iter().map(|c| c.cf * c.ridge).sum();
        let rill: f32 = self.cohorts.iter().map(|c| c.cf * c.rill).sum();
        let cover = |area: f32| (1. - (-area).exp() + stand).clamp(0., 0.999);
        (cover(ridge), cover(rill))
    }
    pub(super) fn advance(&mut self, plant: &mut Plant, w: f32) -> (f32, f32) {
        self.flatten();
        self.cover(plant, w)
    }
}
fn decay_indices(temp: f32, rain: f32, water: f32, porosity: f32) -> (f32, f32) {
    let optimum = 0.60 * porosity;
    let soil_factor = if water <= optimum {
        water / optimum
    } else {
        optimum / water
    };
    let rain_factor = if temp > 0. {
        (rain / 0.004).min(1.)
    } else {
        0.
    };
    let thermal = if temp > -6.1 && temp < 49.2 {
        let t = (temp + 6.1).powi(2);
        t * (2. * 1528.81 - t) / 1528.81_f32.powi(2)
    } else {
        0.
    };
    (thermal.min(rain_factor), thermal.min(soil_factor))
}

#[cfg(test)]
mod annual_tests {
    use super::*;

    fn flat_amendment() -> PlantCroplandData {
        PlantCroplandData {
            crunit: String::new(),
            canopy_line: [1.; 10],
            growth_line: [1.; 8],
            mfocod: 1,
            residue_line: [0.015, 0., 1., 1., 1., 1., 1., 1., 1., 1.],
            terminal_line: [0.; 3],
            rcc: None,
            routing: None,
        }
    }

    #[test]
    fn flat_additions_preserve_the_standing_crop_through_the_oldest_slot() {
        let mut cover = ResidueCover {
            cohorts: vec![Cohort {
                surface_rate: 0.0065,
                ..Default::default()
            }],
            transferred_roots: false,
            roots: vec![],
            standing: 0.158700317,
            standing_slot: 0,
            standing_fraction: 0.99,
            basal: 0.,
            harvest_mass: 1.,
        };
        let added = flat_amendment();
        for _ in 0..3 {
            cover.add_residue(&added, 0.1);
        }
        cover.decay_stocks(0.0613139085, 0.);
        assert!((cover.standing - 0.158637077).abs() < 1e-7);
        let ridge = cover.cohorts[2].ridge;
        cover.flatten();
        assert!((cover.standing - 0.157050714).abs() < 1e-7);
        cover.cut_standing(0.5);
        assert!((cover.cohorts[2].ridge - ridge - (0.158637077 - cover.standing)).abs() < 1e-7);
        assert_eq!(cover.cohorts[0].ridge, 0.1);
        cover.partition(&added, 1., 1.);
        assert_eq!(cover.standing_slot, 0);
    }

    #[test]
    fn hoytville_flat_residue_decay_matches_decomp() {
        // 2018/239, first residue cohort. Hold the entering stock
        // and environmental index fixed to isolate the decay factor.
        let mut cover = ResidueCover {
            cohorts: vec![Cohort {
                ridge: 0.108936824,
                surface_rate: 0.0130000003,
                ..Default::default()
            }],
            transferred_roots: false,
            roots: vec![],
            standing: 0.,
            standing_slot: 0,
            standing_fraction: 0.,
            basal: 0.,
            harvest_mass: 0.,
        };
        cover.decay_stocks(0., 0.831077397);
        assert_eq!(cover.cohorts[0].ridge, 0.107766211);
    }

    #[test]
    fn day_106_mixed_residue_keeps_crop_rates() {
        let input = 0.00570892636;
        let index = 0.401634723;
        let mut cover = ResidueCover {
            cohorts: vec![Cohort {
                ridge: input,
                rill: input,
                buried: input,
                surface_rate: 0.009,
                ..Default::default()
            }],
            transferred_roots: false,
            roots: vec![DeadRoots {
                shallow: 0.1,
                deep: 0.2,
                rate: 0.03,
            }],
            standing: 0.,
            standing_slot: 0,
            standing_fraction: 0.,
            basal: 0.,
            harvest_mass: 0.,
        };
        let added = flat_amendment();
        cover.add_residue(&added, input);
        cover.decay_stocks(0., index);
        let older = cover.cohorts[1];
        for stock in [older.rill, older.ridge, older.buried] {
            assert!((stock - 0.00568832736).abs() < 1e-9);
        }
        assert!((cover.cohorts[0].rill - 0.00567463599).abs() < 1e-9);
        assert_eq!(cover.roots.len(), 1);
        assert!((cover.dead_root() - 0.1 * (-index * 0.03).exp()).abs() < 1e-8);
        let previous = cover.deep_dead_roots();
        cover.transfer_roots(&added, 0.4, 0.5);
        cover.decay_stocks(0., index);
        assert_eq!(cover.roots[0].shallow, 0.4);
        assert!((cover.roots[1].deep - previous * (-index * 0.03).exp()).abs() < 1e-8);
    }

    #[test]
    fn disturbed_removal_exports_flat_mass_before_incorporation() {
        use openwepp_input_contract::parsers::management::OperationCroplandData;
        let stand = 0.158700317;
        let ridge = [1.41992223, 0.0656119138, 0.2];
        let soil = [0.00001, 0.628492236, 0.25];
        for slots in 1..=3 {
            for fraction in [0., 0.5, 1.] {
                for strength in [0., 1.] {
                    let op = OperationCroplandData {
                        mfo1: 0.25 * strength,
                        mfo2: 0.,
                        numof: 0,
                        pcode: 13,
                        cltpos: None,
                        effect_line: vec![0., 0., 0., 0.75 * strength, 0., 0., 0.],
                        extension_lines: vec![],
                    };
                    let mut cover = ResidueCover {
                        cohorts: (0..slots)
                            .map(|i| Cohort {
                                ridge: ridge[i],
                                rill: 0.5 * ridge[i],
                                buried: soil[i],
                                cf: (i + 1) as f32,
                                mfocod: if i == 0 { 1 } else { 2 },
                                ..Default::default()
                            })
                            .collect(),
                        transferred_roots: false,
                        roots: vec![],
                        standing: stand,
                        standing_slot: 0,
                        standing_fraction: 1.,
                        basal: 0.,
                        harvest_mass: 0.,
                    };
                    cover.remove_flat(fraction);
                    cover.till(&op, 0.75);
                    let kept = stand * (-8.535 * (op.mfo1 as f32).powi(2)).exp();
                    assert_eq!(cover.standing, kept);
                    for (i, c) in cover.cohorts.iter().enumerate() {
                        let moved = if i == 0 { stand - kept } else { 0. };
                        let er = ridge[i] * (1. - fraction) + moved;
                        let el = 0.5 * ridge[i] * (1. - fraction) + moved;
                        let remaining = |mass: f32, intensity: f64| {
                            if intensity == 0. {
                                return mass;
                            }
                            let bare =
                                intensity + (1. - intensity) * (-f64::from(c.cf * mass)).exp();
                            (-bare.ln() / f64::from(c.cf)) as f32
                        };
                        let expected_r = remaining(er, if i == 0 { op.mfo1 } else { 0. });
                        let expected_l = remaining(el, if i == 0 { 0. } else { op.effect_line[3] });
                        let buried = soil[i] + 0.75 * (er - expected_r) + 0.25 * (el - expected_l);
                        assert!((c.ridge - expected_r).abs() < 2e-7);
                        assert!((c.rill - expected_l).abs() < 2e-7);
                        assert!((c.buried - buried).abs() < 3e-7);
                        if strength == 0. {
                            assert_eq!(c.buried, soil[i]);
                        }
                    }
                }
            }
        }
    }

    #[test]
    fn standing_cut_transfers_only_to_the_newest_surface_cohort() {
        let standing = 0.00521116005;
        let inputs = [0.281298608, 0.00277537061, 0.000393048715];
        for slots in 1..=3 {
            for fraction in [0., 0.5, 1.] {
                let mut cover = ResidueCover {
                    cohorts: inputs[..slots]
                        .iter()
                        .map(|&mass| Cohort {
                            ridge: mass,
                            rill: mass * 0.5,
                            buried: 0.1,
                            ..Default::default()
                        })
                        .collect(),
                    transferred_roots: false,
                    roots: vec![],
                    standing,
                    standing_slot: 0,
                    standing_fraction: 1.,
                    basal: 0.,
                    harvest_mass: 0.,
                };
                let initial = cover.mass(0.8) + standing;
                cover.cut_standing(fraction);
                assert_eq!(cover.standing, standing * (1. - fraction));
                for (i, cohort) in cover.cohorts.iter().enumerate() {
                    let moved = if i == 0 { standing * fraction } else { 0. };
                    assert_eq!(cohort.ridge, inputs[i] + moved);
                    assert_eq!(cohort.rill, inputs[i] * 0.5 + moved);
                    assert_eq!(cohort.buried, 0.1);
                }
                assert!((cover.mass(0.8) + cover.standing - initial).abs() < 1e-7);
            }
        }
    }

    #[test]
    fn day_258_chisels_transfer_residue_in_order() {
        use openwepp_input_contract::parsers::management::OperationCroplandData;

        // Forest DECOMP entry, SprWht,WntrWht,Grbz_AS, OFE 1, year 1.
        // Only the newest cohort is traced. Its ridge and rill intensities
        // coincide. Supply a known buried stock for the mass-balance check.
        let mut cover = ResidueCover {
            cohorts: vec![Cohort {
                ridge: 0.50797,
                rill: 0.50797,
                buried: 0.2,
                cf: 5.22794,
                mfocod: 2,
                ..Default::default()
            }],
            transferred_roots: false,
            roots: vec![],
            standing: 0.13424,
            standing_slot: 0,
            standing_fraction: 0.99,
            basal: 0.,
            harvest_mass: 0.,
        };
        let w = 0.9;
        let total = cover.standing + cover.mass(w) + cover.buried();
        for (mfo1, mfo2, standing, flat) in [
            (0.60, 0.40, 0.034262, 0.16367),
            (0.57, 0.37, 0.010650, 0.095601),
        ] {
            let op = OperationCroplandData {
                mfo1,
                mfo2,
                numof: 0,
                pcode: 4,
                cltpos: None,
                effect_line: vec![0., 0., mfo1, mfo2, 0., 1., 0.],
                extension_lines: vec![],
            };
            cover.till(&op, w);
            assert!((cover.standing - standing).abs() < 1e-6);
            assert!((cover.mass(w) - flat).abs() < 6e-6);
            assert!((cover.standing + cover.mass(w) + cover.buried() - total).abs() < 2e-7);
        }
    }

    #[test]
    fn frozen_soil_limits_flat_residue_decay() {
        use super::super::soil::Column;
        use openwepp_input_contract::parsers::soil;

        let profile = soil::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            soil::SoilParserOptions {
                mode: soil::ParserMode::Compatibility,
                ..Default::default()
            },
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        // P143 on 1998/360. Each top layer is 100 mm thick.
        for (layer, stored) in column.layers.iter_mut().zip([0.000579161, 0.000895521]) {
            layer.dz = 0.1;
            layer.wp = 0.129873;
            layer.por = 0.49713;
            layer.st = stored;
        }
        for (frozen, expected_index) in [([0.1, 0.1], 0.02472_f32), ([0., 0.], 0.06576)] {
            let mut cover = ResidueCover {
                cohorts: vec![Cohort {
                    ridge: 1.,
                    surface_rate: 0.03,
                    ..Default::default()
                }],
                transferred_roots: false,
                roots: vec![DeadRoots {
                    shallow: 0.,
                    deep: 0.25,
                    rate: 0.03,
                }],
                standing: 0.,
                standing_slot: 0,
                standing_fraction: 0.,
                basal: 0.,
                harvest_mass: 0.,
            };
            cover.decay(1.05, 0., &column.layers, frozen);
            assert!((cover.deep_dead_roots() - 0.25 * (-0.03 * expected_index).exp()).abs() < 1e-6);
            assert!((cover.cohorts[0].ridge - (-0.03 * expected_index).exp()).abs() < 1e-6);
        }
    }

    #[test]
    fn p181_wheat_residue_keeps_decaying_under_grass() {
        // Forest 81637c686 DECOMP, OFE 15, 2021 day 1. Rates come
        // from the three residue cohorts (wheat, weeds, weeds).
        let cohort = |mass, surface_rate| Cohort {
            ridge: mass,
            rill: mass,
            surface_rate,
            ..Default::default()
        };
        let mut cover = ResidueCover {
            cohorts: vec![
                cohort(1.8737793, 0.0085),
                cohort(0.0025736317, 0.03),
                cohort(0.04346222, 0.03),
            ],
            transferred_roots: false,
            roots: vec![DeadRoots {
                shallow: 0.35331768,
                deep: 0.,
                rate: 0.0085,
            }],
            standing: 0.292327,
            standing_slot: 0,
            standing_fraction: 0.992,
            basal: 0.,
            harvest_mass: 1.,
        };
        let (standing, flat) = decay_indices(1.95, 0.0018, 0.33814162, 0.5225659);
        cover.decay_stocks(standing, flat);
        let remaining = cover.standing + cover.mass(0.5);
        cover.flatten();
        assert!((cover.standing - 0.2897839).abs() < 1e-7);
        assert!((cover.cohorts[0].ridge - 1.8747952).abs() < 2e-7);
        assert!((cover.roots[0].shallow - 0.35306856).abs() < 1e-7);
        assert!((cover.standing + cover.mass(0.5) - remaining).abs() < 3e-7);
        assert!((remaining - 2.2105007).abs() < 3e-7);
    }

    #[test]
    fn p962_first_day_decay() {
        // DECOMP entry and COVCAL entry, 2008/1, pinned Forest 261207.
        let (standing, flat) = decay_indices(-4.75, 0., 0.389473945, 0.519298613);
        assert_eq!(standing, 0.);
        assert!((flat - 0.00238278578).abs() < 1e-9);
        let previous = 1.00112391_f32;
        let flattened = 0.00001_f32 * (1. - 0.99);
        assert!((previous * (-flat * 0.0065).exp() + flattened - 1.00110853).abs() < 2e-7);
    }
}

#[cfg(test)]
mod tests {
    use super::{Plant, initial_biomass};
    use crate::continuous::soil::Column;
    use openwepp_input_contract::parsers::soil as input;

    #[test]
    fn p126_daily_residue_cover_uses_both_geometry_ratios() {
        // COVCAL and IDAT on 2020/032. Even equal component covers
        // retain the two separately rounded contributions in Forest.
        let cover = super::composite_cover(1., 0.0672533289, 0.995943248, 0.995943248);
        assert_eq!(cover, 0.995943189);
        assert_eq!(crate::event::interception(1.049315, cover), 0.00261591072);
        assert_eq!(super::composite_cover(2., 0., 0.25, 0.75), 0.25);
        assert_eq!(super::composite_cover(2., 2., 0.25, 0.75), 0.75);
        assert_eq!(super::composite_cover(2., 0.5, 0.25, 0.75), 0.375);
    }

    fn uptake_column() -> Column {
        let profile = input::parse_soil(
            "2006.2\nprobe\n1 1\n'Soil' 'sandy loam' 1 .1 .75 400000 .00014 2 15\n400 65 10 5 15 25\n1 3 .01\n",
            Default::default()).unwrap();
        Column::new(&profile, 0, false).unwrap()
    }

    #[test]
    fn p33_interception_and_harvest_publish_neutral_stress_without_root_demand() {
        // The Forest uptake_stress probe uses the same metres and root depths.
        let intercepted = 4.25020698e-6_f32;
        let mut plant = Plant::unplanted(0.);
        let mut column = uptake_column();
        for (ep, canopy, root, stock) in [
            (0., intercepted, 0.0683464259, 0.),
            (4.1961436e-14, intercepted, 0.0683464259, 0.),
            (0., 0., 0.05, 0.02),
            (0.001, 0.002, 0.05, 0.02),
            (0.002, 0.002, 0.05, 0.02),
            (0.003, 0.002, 0., 0.02),
            (0.001, 0.002, 0., 0.02),
            (0.003, 0., 0., 0.02),
        ] {
            plant.root = root;
            column.layers[0].st = stock;
            let water = plant.water_use(&mut column.layers, ep, canopy, 0.25);
            assert_eq!(water.stress, 1.);
            assert_eq!(water.carry, (canopy - ep).max(0.));
            assert_eq!(water.et + water.carry, canopy);
            assert_eq!(column.layers[0].st, stock);
        }
    }

    #[test]
    fn harvest_preserves_potential_et_below_canopy_storage_precision() {
        // With roots gone, WATBAL retains EP directly on a wet canopy.
        // Reconstructing ET from the difference of two stores loses it.
        let plant = Plant::unplanted(0.);
        let mut column = uptake_column();
        let ep = 4.1961436e-14;
        let intercepted = 4.25020698e-6;
        let water = plant.water_use(&mut column.layers, ep, intercepted, 0.25);
        assert_eq!(water.et, ep);
        assert_eq!(water.carry, intercepted - ep);
        assert_eq!(water.stress, 1.);
    }

    #[test]
    fn barred_p28_negative_potential_does_not_fill_a_dry_canopy() {
        // 1986/046 after EVAPPM, before WATBAL_HOURLY dispatch (m).
        let mut column = uptake_column();
        let mut plant = Plant::unplanted(0.);
        plant.root = 0.5;
        let stock = 4.05588398e-5;
        column.layers[0].st = stock;
        let water = plant.water_use(&mut column.layers, -8.47193733e-5, 0., 0.25);
        assert_eq!(water.et, 0.);
        assert_eq!(water.carry, 0.);
        assert_eq!(water.stress, 1.);
        assert_eq!(column.layers[0].st, stock);
    }

    #[test]
    fn positive_root_demand_uses_actual_uptake_after_interception() {
        let mut plant = Plant::unplanted(0.);
        plant.root = 0.05;
        let mut column = uptake_column();
        let top = &mut column.layers[..1];
        top[0].dz = 0.1;
        top[0].ul = 0.04;
        // Native SWU with half the stress-limit stock, then none.
        for (stock, stress, et, left) in [
            (0.005, 0.50000006, 0.00200000009, 0.00399999972),
            (0., 0., 0.001, 0.),
        ] {
            top[0].st = stock;
            let water = plant.water_use(top, 0.003, 0.001, 0.25);
            assert_eq!(water.stress, stress);
            assert_eq!(water.carry, 0.);
            assert_eq!(water.et, et);
            assert_eq!(top[0].st, left);
            assert!((stock + 0.001 - left - et).abs() <= f32::EPSILON * (stock + 0.001));
        }
    }

    #[test]
    fn stressed_uptake_matches_swu_and_conserves_water() {
        // Same isolated inputs as the work package's swu_matched.for.
        let mut column = uptake_column();
        let layers = &mut column.layers[..3];
        let initial = [0., 0.0036918577, 0.022400696];
        for ((layer, st), ul) in
            layers
                .iter_mut()
                .zip(initial)
                .zip([0.042684175, 0.042684175, 0.08542695])
        {
            layer.st = st;
            layer.ul = ul;
        }
        let mut plant = Plant::unplanted(0.);
        plant.root = 0.2867849;
        let used = plant.uptake(layers, 0.0026131729, 0.25);
        assert_eq!(used, 0.0026131733);
        assert_eq!(layers[0].st, 0.);
        assert_eq!(layers[1].st, 0.002855391);
        assert_eq!(layers[2].st, 0.02062399);
        let drawn = layers
            .iter()
            .zip(initial)
            .map(|(l, before)| before - l.st)
            .sum::<f32>();
        assert!((drawn - used).abs() < 2e-9);

        // A sub-threshold request must not deplete the surface.
        layers[0].st = 0.02;
        assert_eq!(plant.uptake(layers, 1e-11, 0.25), 0.);
        assert_eq!(layers[0].st, 0.02);
    }

    #[test]
    fn refuge_initial_canopy_uses_forest_input_bound() {
        // P1 original input and dated Forest INITGR biomass in kg/m².
        assert!((initial_biomass(89., 14.) - 0.493412018).abs() < 1e-7);
        assert_eq!(initial_biomass(0.5, 0.), 0.);
    }
}

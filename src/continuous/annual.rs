//! Cropland PTGRA, GROW, RTPART and RESUP in Forest b96bfced.
use super::plant::{GROW_HALF_PI, HarvestIndex, Plant, ResidueCover};
use super::portable::sin;
use openwepp_input_contract::parsers::management::{
    PlantCroplandData, SurfaceScenario, YearlyAnnualExtension, YearlyAnnualFallowData,
};

// TILAGE uses the living crop's plant spacing for an unspecified row width.
pub(super) fn row_width(dates: &YearlyAnnualFallowData, crop: &PlantCroplandData) -> f32 {
    if dates.rw > 0. {
        dates.rw as f32
    } else {
        crop.residue_line[4] as f32
    }
}

// NOWUP changes the active yearly scenario after this day's outputs.
pub(super) fn switch_day(
    current_end: usize,
    next_planting: usize,
    next_harvest: usize,
    surface: Option<&SurfaceScenario>,
) -> usize {
    let mut switch = next_planting.saturating_sub(1);
    if let Some(surface) = surface {
        for event in &surface.operations {
            let before = event.mdate.saturating_sub(1);
            if before < switch && before >= current_end {
                switch = before;
            }
        }
    }
    if next_harvest < next_planting {
        switch = switch.max(next_harvest);
    }
    switch.max(current_end)
}
#[derive(Default)]
pub(super) struct Annual {
    stand_ended: bool,
    pub(super) heat: f32,
    pub(super) index: HarvestIndex,
    pub(super) max_mass: f32,
    pub(super) max_cover: f32,
    pub(super) root_mass: f32,
    pub root_15: f32,
    pub root_30: f32,
    pub root_60: f32,
    pub live_mass: f32,
    senescence_days: usize,
    daily_mass_loss: f32,
    daily_cover_loss: f32,
    pub water_stress: f32,
    pub nutrient_limit: Option<f32>,
    pub carry: f64,
}

impl Annual {
    // TILAGE changes the schedule. Only a management operation ends the
    // stand. CONTIN resets NCOUNT when the calendar year rolls over.
    pub(super) fn resume(&mut self, prior: super::perennial::Perennial) {
        *self = Self {
            heat: prior.heat,
            index: prior.index,
            live_mass: prior.live_mass,
            max_mass: prior.peak_mass,
            max_cover: prior.peak_cover,
            root_mass: prior.root_mass,
            root_15: prior.root_15,
            root_30: prior.root_30,
            root_60: prior.root_60,
            carry: self.carry,
            water_stress: self.water_stress,
            ..Self::default()
        };
    }

    // INIT1 retains cover for an annual already growing across 1 January.
    pub(super) fn establish(
        &mut self,
        plant: &mut Plant,
        crop: &PlantCroplandData,
        dates: &YearlyAnnualFallowData,
        cover: f32,
        heat_units: f32,
        depth: f32,
    ) {
        if dates.jdplt < dates.jdharv {
            return;
        }
        plant.cover = cover.min(0.999);
        plant.mass = super::plant::initial_biomass(plant.cover, crop.canopy_line[0] as f32);
        self.live_mass = plant.mass;
        plant.height =
            (1. - (-crop.canopy_line[1] as f32 * plant.mass).exp()) * crop.growth_line[7] as f32;
        let max_lai = crop.terminal_line[1] as f32;
        plant.lai = max_lai * plant.mass / (plant.mass + 0.5512 * (-6.8 * plant.mass).exp());
        self.heat = heat_units * plant.lai / max_lai;
        let critical = crop.canopy_line[5] as f32;
        // INITGR only forces emergence for a strictly overwintering crop.
        if dates.jdharv < dates.jdplt && self.heat < critical {
            self.heat = critical + 0.1;
        }
        let ratio = crop.residue_line[6] as f32;
        plant.root = (ratio * plant.height)
            .min(crop.residue_line[5] as f32)
            .min(depth);
        self.root_mass = ratio * plant.mass;
        [self.root_15, self.root_30, self.root_60] =
            super::plant::root_bands([0.; 3], plant.root, 0., self.root_mass);
        self.water_stress = 1.;
    }

    // PTGRA retires HIA and VDMX only after RESUP takes the outgoing
    // grain. Reset the paired heat response too. Interception carry
    // stays with the water balance across a change of stand.
    fn reset_stand(&mut self, stand_ended: bool) {
        *self = Self {
            stand_ended,
            water_stress: 1.,
            carry: self.carry,
            ..Self::default()
        };
    }

    pub fn step(
        &mut self,
        plant: &mut Plant,
        residue: &mut ResidueCover,
        crop: &PlantCroplandData,
        dates: &YearlyAnnualFallowData,
        day: usize,
        temp: f32,
        radiation: f32,
        depth: f32,
        required_heat: f32,
    ) -> Option<(&'static str, f32)> {
        let planting = day == dates.jdplt;
        if self.stand_ended && !planting {
            return None;
        }
        let silage = matches!(dates.extension,
            Some(YearlyAnnualExtension::Silage { jdslge }) if jdslge != 0 && day == jdslge);
        let treatment = matches!(dates.extension,
            Some(YearlyAnnualExtension::Herbicide { jdherb }) if jdherb != 0 && day == jdherb);
        let burn = matches!(dates.extension,
            Some(YearlyAnnualExtension::Burn { jdburn, .. }) if day == jdburn);
        if planting || silage || treatment || day == dates.jdharv || burn {
            let mut harvest = None;
            if silage {
                if planting {
                    plant.mass = 0.;
                }
                if plant.height > 0. && plant.mass > 0. {
                    let cutter = crop.canopy_line[7] as f32;
                    let cut = if plant.height <= cutter {
                        plant.height * 0.05
                    } else {
                        cutter
                    };
                    let removed = ((plant.height - cut) / plant.height) * plant.mass;
                    residue.retain_stubble_and_roots(
                        crop,
                        plant.mass - removed,
                        self.root_15,
                        self.root_mass,
                    );
                    harvest = Some(("silage", removed));
                    plant.mass = 0.;
                }
            } else if treatment {
                // PTGRA clears vegetative dry matter at planting, before treatment.
                residue.retain_stubble_and_roots(
                    crop,
                    if planting { 0. } else { plant.mass },
                    self.root_15,
                    self.root_mass,
                );
            } else if day == dates.jdharv {
                if self.senescence_days == 0 {
                    residue.partition(crop, row_width(dates, crop), self.max_mass);
                }
                // The harvest index uses peak biomass. Only dry matter still
                // in the stand can leave as grain after senescence.
                let harvested = (self.index.value * self.max_mass).min(plant.mass.max(0.));
                harvest = Some(("grain", harvested));
                let part = crop.canopy_line[7] as f32 / crop.growth_line[7] as f32;
                residue.harvest(
                    crop,
                    plant.mass - harvested,
                    part,
                    self.root_15,
                    self.root_mass,
                );
            } else if burn {
                // DECOMP has already consumed the scheduled residue fractions.
                residue.retain_stubble_and_roots(
                    crop,
                    if planting { 0. } else { plant.mass },
                    self.root_15,
                    self.root_mass,
                );
            } else if self.root_mass > 0. || self.root_15 > 0. {
                // Planting alone terminates the old stand after tillage.
                residue.retain_stubble_and_roots(crop, plant.mass, self.root_15, self.root_mass);
            } else {
                // Keep the previous root cohorts in place on a bare seedbed.
                residue.add_standing(plant.mass);
            }
            let ended = silage || ((treatment || burn) && (!planting || day == dates.jdharv));
            self.reset_stand(ended);
            if !silage {
                plant.mass = 0.;
            }
            plant.cover = 0.;
            plant.height = 0.;
            plant.root = 0.;
            plant.lai = 0.;
            return harvest;
        }
        let growing = if dates.jdplt < dates.jdharv {
            day >= dates.jdplt && day <= dates.jdharv
        } else {
            day >= dates.jdplt || day <= dates.jdharv
        };
        if !growing {
            return None;
        }
        let canopy = crop.canopy_line.map(|v| v as f32);
        let growth = crop.growth_line.map(|v| v as f32);
        let root = crop.residue_line.map(|v| v as f32);
        let degree_day = (temp - canopy[3]).max(0.);
        self.heat += degree_day;
        if self.heat < canopy[5] {
            return None;
        }
        let fraction = (self.heat / required_heat).min(1.);
        self.index.advance(fraction, growth[6], self.water_stress);
        if fraction < growth[0] {
            let stress = (GROW_HALF_PI * degree_day / (root[2] - canopy[3]))
                .sin()
                .max(0.)
                .min(self.water_stress)
                .min(self.nutrient_limit.unwrap_or(1.));
            let ext = if growth[2] > 0. { growth[2] } else { 0.65 };
            let radiation = 0.02092 * radiation * (1. - (-ext * (plant.lai + 0.05)).exp());
            let growth_mass = 0.0001 * canopy[2] * radiation;
            let old = plant.mass;
            plant.mass += growth_mass * stress;
            self.live_mass += growth_mass * stress;
            self.max_mass = plant.mass;
            let leaf_mass = plant.mass * (1. - self.index.value);
            plant.cover = (1. - (-canopy[0] * leaf_mass).exp()).max(0.);
            if plant.cover >= 1. {
                plant.cover = 0.999;
            }
            plant.height = (1. - (-canopy[1] * plant.mass).exp()) * growth[7];
            let previous_root = self.root_mass;
            self.root_mass += (plant.mass - old) * root[6];
            plant.root =
                (root[5] * 0.5 * (1. + sin(3.03 * fraction / growth[0] - 1.47))).min(depth);
            if self.root_mass > previous_root {
                [self.root_15, self.root_30, self.root_60] = super::plant::root_bands(
                    [self.root_15, self.root_30, self.root_60],
                    plant.root,
                    previous_root,
                    self.root_mass,
                );
            }
            plant.lai = (crop.terminal_line[1] as f32 * leaf_mass)
                / (leaf_mass + 0.5512 * (-6.8 * leaf_mass).exp());
            self.max_cover = plant.cover;
        } else {
            let duration = if root[8] == 0. { 14. } else { root[8] };
            if self.senescence_days == 0 {
                residue.partition(crop, row_width(dates, crop), self.max_mass);
                self.daily_cover_loss = self.max_cover * (1. - canopy[8]) / duration;
                self.daily_mass_loss =
                    self.max_mass * (1. - growth[6]) * (1. - growth[1]) / duration;
            }
            self.senescence_days += 1;
            if self.senescence_days <= duration as usize {
                plant.cover -= self.daily_cover_loss;
                plant.shed_shoots(self.daily_mass_loss, &mut self.live_mass, residue);
            }
        }
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use openwepp_input_contract::parsers::management::InitialCroplandData;

    #[test]
    fn phase_change_preserves_termination_and_next_phases_first_tillage() {
        use openwepp_input_contract::parsers::management::{ScenarioMeta, SurfaceOperation};
        let sequence = SurfaceScenario {
            meta: ScenarioMeta {
                name: "spring tillage".into(),
                description: Default::default(),
                landuse: 1,
            },
            ntill: 3,
            operations: [105, 106, 130]
                .map(|mdate| SurfaceOperation {
                    mdate,
                    op_ref: 1,
                    tildep: 0.1,
                    typtil: 1,
                })
                .to_vec(),
        };
        // The old alfalfa must live through day 105, its scheduled kill.
        // The new phase owns the implement on 106 even though planting is on 130.
        assert_eq!(switch_day(105, 130, 288, Some(&sequence)), 105);
        // No-till: retain the old scenario through the day before planting.
        assert_eq!(switch_day(105, 130, 288, None), 129);
        // A spring implement from the next winter wheat schedule must not
        // cause an unplanted winter crop to be harvested in summer.
        assert_eq!(switch_day(100, 293, 183, Some(&sequence)), 183);
    }

    fn corn_fixture() -> (
        PlantCroplandData,
        InitialCroplandData,
        YearlyAnnualFallowData,
    ) {
        let crop = PlantCroplandData {
            crunit: String::new(),
            canopy_line: [3.6, 3., 35.00196, 10., 2.3, 55., 0., 0.30404, 0.65, 0.051],
            growth_line: [0.85, 0.98, 0.65, 0.99, 0., 1700., 0.5, 2.60099],
            mfocod: 2,
            residue_line: [0.0065, 0.0065, 25., 0.25, 0.219, 1.51995, 0.25, 0., 30., 0.],
            terminal_line: [0., 3.5, 0.],
            rcc: None,
            routing: None,
        };
        let ini = InitialCroplandData {
            base_line: [1.2, 0., 200., 92., 0., 0.9],
            iresd: 1,
            imngmt: 1,
            residue_line: [500.12601, 0.02, 0.9, 0.02, 0.],
            rtyp: 1,
            thaw_line: [0., 0., 0.1, 0.2, 0.0254],
            terminal_line: [0.50003, 0.19997],
            understory_line: None,
        };
        let dates = YearlyAnnualFallowData {
            jdplt: 130,
            jdharv: 288,
            rw: 0.762,
            resmgt: 6,
            extension: None,
        };
        (crop, ini, dates)
    }

    #[test]
    fn winter_wheat_uses_prior_nutrient_limit_after_autumn_emergence() {
        // Forest wepp_wq_annual_harvest, OFE 1, day 298. Day 297 closes
        // with a live crop and N below half of demand, so N permits no gain.
        let (mut crop, ini, mut dates) = corn_fixture();
        dates.jdplt = 288;
        dates.jdharv = 227;
        crop.canopy_line = [15.6, 3., 35., 2., 5.22794, 60., 0., 0.3, 0.9, 0.005];
        crop.growth_line = [0.8, 0.8, 0.65, 0.992, 3., 0., 0.41, 1.];
        crop.residue_line = [0.0085, 0.0085, 25., 0.25, 0.075, 1.5, 0.2, 0., 14., 0.];
        crop.terminal_line[1] = 5.;
        for (limit, expected_root) in [(0., 0.00011652469), (1., 0.00018138360)] {
            let mut plant = Plant::unplanted(0.);
            plant.mass = 0.0005826234;
            plant.lai = 0.005300024;
            plant.root = 0.0417628;
            let mut state = Annual {
                heat: 64.1,
                water_stress: 1.,
                nutrient_limit: Some(limit),
                live_mass: plant.mass,
                root_mass: 0.00011652469,
                root_15: 0.00011652469,
                ..Default::default()
            };
            let mut residue = ResidueCover::new(&ini, &crop);
            let harvest = state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                298,
                8.75,
                282.,
                0.4,
                1035.35,
            );
            assert!(harvest.is_none());
            assert!((state.root_mass - expected_root).abs() < 1e-9);
            assert!(plant.root > 0.0417628); // heat units advance even when dry mass cannot
        }
    }

    #[test]
    fn established_wheat_partitions_roots_after_limiting_depth() {
        let (mut crop, _, mut dates) = corn_fixture();
        dates.jdplt = 300;
        crop.canopy_line[0] = 5.2;
        crop.canopy_line[1] = 3.;
        crop.growth_line[7] = 1.00001;
        crop.residue_line[6] = 0.25;
        for (crop_limit, soil_depth, expected_depth, shallow_fraction) in [
            (0.15, 1.8, 0.15, 1.),
            (1.49989, 0.12, 0.12, 1.),
            (1.49989, 1.8, 0.151217192, 0.6),
        ] {
            crop.residue_line[5] = crop_limit;
            let mut plant = Plant::unplanted(0.);
            let mut state = Annual::default();
            state.establish(&mut plant, &crop, &dates, 0.8, 1700., soil_depth);
            assert!((plant.root - expected_depth).abs() < 1e-7);
            assert!((state.root_mass - 0.0773768276).abs() < 1e-7);
            assert!((state.root_15 - shallow_fraction * state.root_mass).abs() < 1e-7);
        }
    }

    #[test]
    fn established_wheat_shoots_intercept_the_first_melt_event() {
        let (mut crop, _, mut dates) = corn_fixture();
        dates.jdplt = 300;
        crop.canopy_line[0] = 5.2;
        let mut plant = Plant::unplanted(0.);
        let mut state = Annual::default();
        for (cover, event_cover, expected_mm) in [(0.2, 0.199973941, 0.05243008), (0., 0., 0.)] {
            state.establish(&mut plant, &crop, &dates, cover, 1700., 1.8);
            assert_eq!(state.live_mass, plant.mass);
            let mm = 1000. * crate::event::interception(state.live_mass, event_cover);
            assert!((mm - expected_mm).abs() < 1e-6);
        }
    }

    #[test]
    fn soybean_day_251_shedding_debits_interception_mass() {
        let (mut crop, ini, dates) = corn_fixture();
        crop.growth_line[1] = 0.10;
        crop.growth_line[6] = 0.31;
        crop.residue_line[8] = 14.;
        let peak = 0.886479974;
        for (shoots, live, expected_shoots, expected_live) in [
            (peak, peak, 0.847158253, 0.847158253),
            (peak, 0.01, 0.847158253, 0.),
            (peak, 1., 0.847158253, 0.847158253),
            (0.02, 0.02, 0., 0.),
        ] {
            let mut state = Annual {
                heat: 100.,
                max_mass: peak,
                live_mass: live,
                ..Default::default()
            };
            let mut plant = Plant::unplanted(0.);
            plant.mass = shoots;
            let mut residue = ResidueCover::new(&ini, &crop);
            let before = residue.mass(0.8);
            state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                251,
                10.,
                0.,
                1.,
                100.,
            );
            assert!((plant.mass - expected_shoots).abs() < 1e-7);
            assert!((residue.mass(0.8) - before - (shoots - expected_shoots)).abs() < 1e-7);
            assert!((state.live_mass - expected_live).abs() < 1e-7);
        }
    }

    #[test]
    fn soybean_silage_exports_shoots_and_retains_stubble_and_roots() {
        let (mut crop, ini, mut dates) = corn_fixture();
        dates.resmgt = 3;
        dates.extension = Some(YearlyAnnualExtension::Silage { jdslge: 236 });
        for (height, cutter, shoots, expected) in [
            (0.803597808, 0.152, 0.529293001, Some(0.429177579)),
            (0.803597808, 0.252, 0.529293001, Some(0.363312162)),
            (0.20, 0.152, 0.529293001, Some(0.127030320)),
            (0.15, 0.252, 0.529293001, Some(0.502828351)),
            (0.252, 0.252, 0.529293001, Some(0.502828351)),
            (0.8, 0.152, 0., None),
            (0., 0.152, 0.1, None),
        ] {
            crop.canopy_line[7] = cutter;
            let mut plant = Plant::unplanted(0.);
            plant.mass = shoots;
            plant.height = height;
            let mut state = Annual {
                root_mass: 0.16,
                root_15: 0.08,
                ..Annual::default()
            };
            let mut residue = ResidueCover::new(&ini, &crop);
            residue.cover(&mut plant, 0.5);
            let standing = plant.standing;
            let roots = residue.dead_root();
            let event = state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                236,
                20.,
                500.,
                1.8,
                1700.,
            );
            residue.cover(&mut plant, 0.5);
            if let Some(expected) = expected {
                let (kind, removed) = event.unwrap();
                assert_eq!(kind, "silage");
                assert!((removed - expected).abs() < 1e-6);
                assert!((plant.standing - standing + removed - shoots).abs() < 1e-6);
                assert!((residue.dead_root() - roots - 0.08).abs() < 1e-6);
                assert_eq!(plant.mass, 0.);
            } else {
                assert_eq!(event, None);
                assert_eq!(plant.standing, standing);
                assert_eq!(plant.mass, shoots);
                assert_eq!(residue.dead_root(), roots);
            }
            assert_eq!(plant.height, 0.);
            for day in [237, dates.jdharv] {
                assert_eq!(
                    state.step(
                        &mut plant,
                        &mut residue,
                        &crop,
                        &dates,
                        day,
                        20.,
                        500.,
                        1.8,
                        1700.
                    ),
                    None
                );
            }
        }
    }

    #[test]
    fn winter_silage_termination_lasts_until_replanting() {
        let (crop, ini, mut dates) = corn_fixture();
        dates.jdplt = 274;
        dates.jdharv = 250;
        dates.resmgt = 3;
        dates.extension = Some(YearlyAnnualExtension::Silage { jdslge: 227 });
        let mut plant = Plant::unplanted(0.);
        plant.height = 1.;
        plant.mass = 0.5;
        let mut state = Annual::default();
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut step =
            |day, dates: &YearlyAnnualFallowData, state: &mut Annual, plant: &mut Plant| {
                state.step(
                    plant,
                    &mut residue,
                    &crop,
                    dates,
                    day,
                    25.,
                    643.,
                    1.8,
                    1700.,
                )
            };
        assert_eq!(
            step(227, &dates, &mut state, &mut plant).unwrap().0,
            "silage"
        );
        for day in [228, 250, 274] {
            assert_eq!(step(day, &dates, &mut state, &mut plant), None);
            assert_eq!(state.heat, 0.);
        }
        step(275, &dates, &mut state, &mut plant);
        assert_eq!(state.heat, 15.);
        dates.extension = Some(YearlyAnnualExtension::Silage { jdslge: 276 });
        plant.height = 1.;
        plant.mass = 0.5;
        assert_eq!(
            step(276, &dates, &mut state, &mut plant).unwrap().0,
            "silage"
        );
        step(1, &dates, &mut state, &mut plant);
        assert_eq!(state.heat, 0.);
    }

    #[test]
    fn planting_returns_the_previous_stand_without_grain_or_extra_tillage() {
        // Forest PTGRA e5c5790ce, planting_residue probe. The first
        // case enters the spring drill on P181, OFE 1 in 2010.
        let (crop, ini, mut dates) = corn_fixture();
        dates.jdplt = 115;
        dates.jdharv = 227;
        for (shoot, shallow, deep) in [
            (0.002_377_054, 0.000_475_410_78, 0.),
            (0.4, 0., 0.),
            (0., 0.15, 0.),
            (0.25, 0.125, 0.375),
            (0., 0., 0.),
        ] {
            let mut plant = Plant::unplanted(0.);
            plant.mass = shoot;
            let mut residue = ResidueCover::new(&ini, &crop);
            residue.standing = 0.000_353_653_5;
            let standing = residue.standing;
            let flat = residue.mass(0.5);
            let buried = residue.buried();
            let roots = residue.dead_root();
            let mut state = Annual {
                live_mass: shoot,
                root_mass: shallow + deep,
                root_15: shallow,
                heat: 141.3,
                max_mass: shoot,
                ..Annual::default()
            };
            let result = state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                115,
                20.,
                500.,
                1.8,
                1700.,
            );
            assert_eq!(result, None);
            assert!((residue.standing - standing - shoot).abs() < 1e-7);
            assert!((residue.dead_root() - roots - shallow).abs() < 1e-7);
            assert_eq!(residue.deep_dead_roots(), deep);
            assert_eq!(residue.transferred_roots, shallow + deep > 0.);
            assert_eq!((residue.mass(0.5), residue.buried()), (flat, buried));
            assert_eq!(
                (plant.mass, state.live_mass, state.root_mass, state.heat),
                (0., 0., 0., 0.)
            );
            state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                116,
                25.,
                500.,
                1.8,
                1700.,
            );
            assert_eq!(state.heat, 15.);
        }
    }

    #[test]
    fn coincident_dates_retain_input_canopy_without_forcing_emergence() {
        let (crop, _, mut dates) = corn_fixture();
        // INIT1 excludes summer crops. INITGR only advances a strictly
        // overwintering annual to the emergence threshold.
        for planting in [100, 288, 300] {
            dates.jdplt = planting;
            let mut state = Annual::default();
            let mut plant = Plant::unplanted(0.);
            state.establish(&mut plant, &crop, &dates, 0.01, 1700., 1.8);
            match planting {
                100 => assert_eq!(plant.mass, 0.),
                288 => {
                    assert_eq!(plant.cover, 0.01);
                    assert!(plant.mass > 0. && state.root_mass > 0.);
                    assert_eq!(state.heat, 1700. * plant.lai / 3.5);
                    assert!(state.heat < 55.);
                }
                _ => assert_eq!(state.heat, 55.1),
            }
        }
    }

    #[test]
    fn coincident_grain_harvest_closes_shoot_and_root_transfers_then_replants() {
        // Matched PTGRA and RESUP inputs in Forest fd365afd4, cases 1–4.
        let (mut crop, ini, mut dates) = corn_fixture();
        crop.canopy_line[7] = 0.3;
        crop.growth_line[7] = 1.;
        dates.jdplt = dates.jdharv;
        dates.rw = 0.254;
        for (shoot, peak, index, senesced, grain) in [
            (3.527_083_4, 3.998_96, 0.392_837_76, true, 1.570_942_5),
            (0.8, 1., 0.5, false, 0.5),
            (0.3, 1., 0.5, true, 0.3),
            (0., 1., 0.5, false, 0.),
        ] {
            let mut plant = Plant::unplanted(0.);
            plant.mass = shoot;
            let mut residue = ResidueCover::new(&ini, &crop);
            if senesced {
                residue.partition(&crop, dates.rw as f32, peak);
                residue.add_residue(&crop, 0.1);
            }
            let buried = residue.buried();
            let flat = residue.mass(0.5);
            let standing = residue.standing;
            let roots = residue.dead_root();
            let mut state = Annual {
                live_mass: shoot,
                root_mass: if shoot > 0. { 0.5 } else { 0. },
                root_15: if shoot > 0. { 0.125 } else { 0. },
                max_mass: peak,
                index: HarvestIndex {
                    value: index,
                    ..Default::default()
                },
                senescence_days: if senesced { 5 } else { 0 },
                heat: 1200.,
                ..Annual::default()
            };
            let harvest = state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                288,
                20.,
                500.,
                1.8,
                1700.,
            );
            assert_eq!(harvest, Some(("grain", grain)));
            assert!((residue.mass(0.5) - flat - 0.7 * (shoot - grain)).abs() < 1e-6);
            assert!((residue.standing - standing - 0.3 * (shoot - grain)).abs() < 1e-6);
            if senesced {
                assert_eq!(residue.buried(), buried);
            }
            let shallow = if shoot > 0. { 0.125 } else { 0. };
            assert!((residue.dead_root() - roots - shallow).abs() < 1e-6);
            assert_eq!(residue.deep_dead_roots(), 3. * shallow);
            assert_eq!((plant.mass, state.live_mass, state.root_mass), (0., 0., 0.));
            assert_eq!(
                (state.heat, state.max_mass, state.index.value),
                (0., 0., 0.)
            );
            assert_eq!(state.senescence_days, 0);
            assert_eq!(
                state.step(
                    &mut plant,
                    &mut residue,
                    &crop,
                    &dates,
                    289,
                    25.,
                    500.,
                    1.8,
                    1700.
                ),
                None
            );
            assert_eq!(state.heat, 15.);
        }
    }

    #[test]
    fn p21_harvest_retires_barley_index_before_post_fallow_growth() {
        // Forest PTGRA, Symptomatic Plenty OFE 2. Ordinary barley harvest
        // on 1991/227 precedes fallow and an annual with both dates at 115.
        let (mut crop, ini, mut dates) = corn_fixture();
        crop.canopy_line = [5.2, 3., 35., 3., 6.4, 60., 0., 0.152, 1., 0.0064];
        crop.growth_line = [0.8, 1., 0.65, 0.99, 3., 1700., 0.42, 1.];
        crop.residue_line = [0.0085, 0.0085, 15., 0.25, 0.02709, 1.5, 0.25, 0., 14., 0.];
        crop.terminal_line[1] = 5.;
        dates.rw = 0.1905;
        dates.jdplt = 115;
        dates.jdharv = 227;
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut plant = Plant::unplanted(0.);
        plant.mass = 2.16590381;
        let mut state = Annual {
            index: HarvestIndex {
                value: 0.397119135,
                heat_fraction: 0.910474777,
            },
            heat: 1518.49976,
            live_mass: plant.mass,
            max_mass: plant.mass,
            ..Annual::default()
        };
        assert_eq!(
            state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                227,
                0.,
                0.,
                1.8,
                1700.
            ),
            Some(("grain", 0.860121846))
        );
        assert_eq!(
            (
                state.index.value,
                state.index.heat_fraction,
                state.max_mass,
                state.heat
            ),
            (0., 0., 0., 0.)
        );
        // No PTGRA calls during fallow. First emergence in GROW on 1992/040.
        dates.jdharv = 115;
        state.heat = 59.6499977;
        assert_eq!(
            state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                40,
                4.25,
                171.,
                1.8,
                1700.
            ),
            None
        );
        assert_eq!(state.index.value, 3.23630666e-5);
        assert_eq!(plant.mass, 6.52199960e-5);
        assert_eq!(plant.cover, 3.39090824e-4);
        assert_eq!(plant.lai, 5.91791526e-4);
    }

    #[test]
    fn harvest_accounts_for_grain_and_remaining_shoot_mass() {
        let (crop, ini, dates) = corn_fixture();
        for (standing_crop, expected_grain) in [(0.8, 0.5), (0.3, 0.3)] {
            let mut plant = Plant::unplanted(0.);
            plant.mass = standing_crop;
            let mut residue = ResidueCover::new(&ini, &crop);
            residue.cover(&mut plant, 0.5);
            let initial_residue = plant.standing + plant.residue;
            let initial_roots = residue.dead_root();
            let mut state = Annual {
                root_mass: 0.5,
                root_15: 0.125,
                max_mass: 1.,
                index: HarvestIndex {
                    value: 0.5,
                    ..Default::default()
                },
                ..Annual::default()
            };
            let grain = state.step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                dates.jdharv,
                20.,
                500.,
                1.8,
                1700.,
            );
            assert_eq!(grain, Some(("grain", expected_grain)));
            assert_eq!(residue.deep_dead_roots(), 0.375);
            assert!((residue.dead_root() - initial_roots - 0.125).abs() < 1e-6);
            assert_eq!(plant.mass, 0.);
            residue.cover(&mut plant, 0.5);
            let remaining = plant.residue + plant.standing - initial_residue;
            assert!((standing_crop - expected_grain - remaining).abs() < 1e-6);
        }
    }

    #[test]
    fn in_season_burn_transfers_shoots_and_roots_after_residue_combustion() {
        let (crop, ini, mut dates) = corn_fixture();
        dates.resmgt = 2;
        dates.extension = Some(YearlyAnnualExtension::Burn {
            jdburn: 200,
            fbmag: 1.,
            fbrnog: 0.75,
        });
        let mut plant = Plant::unplanted(0.);
        plant.mass = 0.25;
        let mut residue = ResidueCover::new(&ini, &crop);
        residue.add_standing(0.5);
        let roots = residue.dead_root();
        let flat = residue.mass(0.75);
        let buried = residue.buried();
        residue.burn(1., 0.75);
        let mut state = Annual {
            root_mass: 0.5,
            root_15: 0.125,
            ..Annual::default()
        };
        for day in [200, 201, dates.jdharv] {
            assert_eq!(
                state.step(
                    &mut plant,
                    &mut residue,
                    &crop,
                    &dates,
                    day,
                    25.,
                    643.,
                    1.8,
                    1700.
                ),
                None
            );
            residue.cover(&mut plant, 0.75);
            assert_eq!(plant.mass, 0.);
            assert_eq!(plant.standing, 0.25);
            assert_eq!(plant.residue, flat * 0.25);
            assert_eq!(residue.buried(), buried);
            assert_eq!(residue.dead_root(), roots + 0.125);
            assert_eq!(residue.deep_dead_roots(), 0.375);
        }
    }

    #[test]
    fn winter_burn_ends_the_stand_until_the_next_planting() {
        let (mut crop, ini, mut dates) = corn_fixture();
        crop.canopy_line[5] = 0.;
        dates.jdplt = 274;
        dates.jdharv = 227;
        dates.resmgt = 2;
        for (burn, subsequent_days) in [(170, [171, 227]), (300, [1, 227])] {
            dates.extension = Some(YearlyAnnualExtension::Burn {
                jdburn: burn,
                fbmag: 1.,
                fbrnog: 1.,
            });
            let mut state = Annual::default();
            let mut plant = Plant::unplanted(0.);
            plant.mass = 0.5;
            let mut residue = ResidueCover::new(&ini, &crop);
            for day in [burn, subsequent_days[0], subsequent_days[1]] {
                assert_eq!(
                    state.step(
                        &mut plant,
                        &mut residue,
                        &crop,
                        &dates,
                        day,
                        25.,
                        643.,
                        1.8,
                        1700.
                    ),
                    None
                );
                assert_eq!((state.heat, plant.mass), (0., 0.));
            }
            if burn == 300 {
                // The next phase schedules its residue burn at autumn sowing.
                dates.extension = Some(YearlyAnnualExtension::Burn {
                    jdburn: 274,
                    fbmag: 1.,
                    fbrnog: 1.,
                });
            }
            for day in [274, 275] {
                state.step(
                    &mut plant,
                    &mut residue,
                    &crop,
                    &dates,
                    day,
                    25.,
                    643.,
                    1.8,
                    1700.,
                );
            }
            assert!(state.heat > 0. && plant.mass > 0.);
        }
    }

    #[test]
    fn annual_herbicide_kills_only_the_treated_stand() {
        let (mut crop, ini, mut dates) = corn_fixture();
        crop.canopy_line[5] = 0.;
        dates.jdplt = 274;
        dates.jdharv = 227;
        dates.resmgt = 1;
        dates.extension = Some(YearlyAnnualExtension::Herbicide { jdherb: 115 });
        let mut plant = Plant::unplanted(0.);
        plant.mass = 0.25;
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut state = Annual {
            root_15: 0.125,
            ..Annual::default()
        };
        let advance = |state: &mut Annual,
                       plant: &mut Plant,
                       residue: &mut ResidueCover,
                       dates: &YearlyAnnualFallowData,
                       day| {
            state.step(plant, residue, &crop, dates, day, 25., 643., 1.8, 1700.);
        };
        let roots = residue.dead_root();
        advance(&mut state, &mut plant, &mut residue, &dates, 115);
        assert_eq!(plant.mass, 0.);
        assert_eq!(residue.dead_root(), roots + 0.125);
        residue.cover(&mut plant, 0.5);
        assert_eq!(plant.standing, 0.25);
        for day in [116, 1] {
            advance(&mut state, &mut plant, &mut residue, &dates, day);
            assert_eq!(plant.mass, 0.);
        }
        for treatment in [115, 274] {
            dates.extension = Some(YearlyAnnualExtension::Herbicide { jdherb: treatment });
            advance(&mut state, &mut plant, &mut residue, &dates, 274);
            advance(&mut state, &mut plant, &mut residue, &dates, 275);
            assert!(plant.mass > 0.);
        }
    }

    #[test]
    fn herbicide_preserves_older_dead_roots_on_subtle_p1() {
        let (crop, mut ini, _) = corn_fixture();
        // Root pools just before the 1988/115 treatment (kg/m²).
        ini.terminal_line[0] = 0.0524070635;
        let mut residue = ResidueCover::new(&ini, &crop);
        residue.retain_stubble_and_roots(&crop, 0., 0.0745444447, 0.0745444447);
        residue.retain_stubble_and_roots(&crop, 0., 0.133717701, 0.133717701);
        let before = residue.dead_root();
        residue.retain_stubble_and_roots(&crop, 0., 0.0290106498, 0.0290106498);
        assert!((residue.dead_root() - (before + 0.0290106498)).abs() < 1e-7);
    }

    #[test]
    fn p962_corn_growth_at_full_water_supply() {
        // GROW entry and return, P962 2008/182, dated Forest release.
        let (crop, ini, dates) = corn_fixture();
        let mut state = Annual {
            heat: 202.949997,
            water_stress: 1.00000012,
            index: HarvestIndex {
                heat_fraction: 0.000591888558,
                value: 0.000295944279,
            },
            root_mass: 0.000286451541,
            root_15: 0.000286451541,
            live_mass: 0.00114580616,
            ..Annual::default()
        };
        let mut plant = Plant::unplanted(0.);
        plant.mass = 0.00114580616;
        plant.lai = 0.00731502101;
        let mut residue = ResidueCover::new(&ini, &crop);
        state.step(
            &mut plant,
            &mut residue,
            &crop,
            &dates,
            182,
            25.,
            643.,
            1.8,
            1700.,
        );
        assert!((plant.mass - 0.00286760461).abs() < 1e-8);
        assert!((plant.lai - 0.0184627343).abs() < 1e-7);
        assert!((plant.cover - 0.0102667212).abs() < 1e-7);
        assert!((plant.root - 0.115200803).abs() < 1e-7);
        assert!((state.root_15 - 0.000716901151).abs() < 1e-9);
    }
}

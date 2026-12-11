//! Cropland PTGRA, GROW, RTPART and RESUP in Forest b96bfced.
use super::plant::{Plant, ResidueCover};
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
    harvest: usize,
    next: &YearlyAnnualFallowData,
    surface: Option<&SurfaceScenario>,
) -> usize {
    let mut switch = next.jdplt.saturating_sub(1);
    if let Some(surface) = surface {
        for event in &surface.operations {
            let before = event.mdate.saturating_sub(1);
            if before < switch && before > harvest {
                switch = before;
            }
        }
    }
    if next.jdharv < next.jdplt {
        switch = switch.max(next.jdharv);
    }
    if switch == 0 { harvest } else { switch }
}
#[derive(Default)]
pub(super) struct Annual {
    herbicide_killed: bool,
    heat: f32,
    heat_fraction: f32,
    harvest_index: f32,
    max_mass: f32,
    max_cover: f32,
    root_mass: f32,
    pub root_15: f32,
    pub live_mass: f32,
    senescence_days: usize,
    daily_mass_loss: f32,
    daily_cover_loss: f32,
    pub water_stress: f32,
    pub carry: f32,
}

impl Annual {
    // INIT1 retains cover for an annual already growing across 1 January.
    // Its initial living dry matter is independent of the TLIVE interception pool.
    pub(super) fn establish(
        &mut self,
        plant: &mut Plant,
        crop: &PlantCroplandData,
        cover: f32,
        heat_units: f32,
        depth: f32,
    ) {
        plant.cover = cover.min(0.999);
        plant.mass = super::plant::initial_biomass(plant.cover, crop.canopy_line[0] as f32);
        plant.height =
            (1. - (-crop.canopy_line[1] as f32 * plant.mass).exp()) * crop.growth_line[7] as f32;
        let max_lai = crop.terminal_line[1] as f32;
        plant.lai = max_lai * plant.mass / (plant.mass + 0.5512 * (-6.8 * plant.mass).exp());
        self.heat = heat_units * plant.lai / max_lai;
        let critical = crop.canopy_line[5] as f32;
        if self.heat < critical {
            self.heat = critical + 0.1;
        }
        let ratio = crop.residue_line[6] as f32;
        plant.root = (ratio * plant.height).min(depth);
        self.root_mass = ratio * plant.mass;
        let top_fraction = if plant.root > 0.60 {
            0.42
        } else if plant.root > 0.30 {
            0.45
        } else if plant.root > 0.15 {
            0.6
        } else {
            1.
        };
        self.root_15 = top_fraction * self.root_mass;
        self.water_stress = 1.;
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
    ) {
        let planting = day == dates.jdplt;
        if self.herbicide_killed && !planting {
            return;
        }
        let treatment = matches!(dates.extension,
            Some(YearlyAnnualExtension::Herbicide { jdherb }) if jdherb != 0 && day == jdherb);
        if planting || treatment || day == dates.jdharv {
            if treatment {
                // PTGRA clears vegetative dry matter at planting, before treatment.
                residue.herbicide(if planting { 0. } else { plant.mass }, self.root_15);
            } else if day == dates.jdharv {
                if self.senescence_days == 0 {
                    residue.partition(crop, row_width(dates, crop), self.max_mass);
                }
                let harvested = self.harvest_index * self.max_mass;
                let part = crop.canopy_line[7] as f32 / crop.growth_line[7] as f32;
                residue.harvest(plant.mass - harvested, part, self.root_15);
            }
            let carry = self.carry;
            *self = Self {
                herbicide_killed: treatment && (!planting || day == dates.jdharv),
                water_stress: 1.,
                carry,
                ..Self::default()
            };
            plant.mass = 0.;
            plant.cover = 0.;
            plant.height = 0.;
            plant.root = 0.;
            plant.lai = 0.;
            return;
        }
        let growing = if dates.jdplt < dates.jdharv {
            day >= dates.jdplt && day <= dates.jdharv
        } else {
            day >= dates.jdplt || day <= dates.jdharv
        };
        if !growing {
            return;
        }
        let canopy = crop.canopy_line.map(|v| v as f32);
        let growth = crop.growth_line.map(|v| v as f32);
        let root = crop.residue_line.map(|v| v as f32);
        let degree_day = (temp - canopy[3]).max(0.);
        self.heat += degree_day;
        if self.heat < canopy[5] {
            return;
        }
        let fraction = (self.heat / required_heat).min(1.);
        let previous = if self.harvest_index > 0. {
            self.heat_fraction
        } else {
            0.
        };
        self.heat_fraction = fraction / (fraction + (6.5 - 10. * fraction).exp());
        self.harvest_index += growth[6] * (self.heat_fraction - previous);
        let phase = if fraction > 0.3 && fraction < 0.9 {
            (1.5708 * (fraction - 0.3) / 0.3).sin()
        } else {
            0.
        };
        self.harvest_index = (self.harvest_index
            - growth[6] * (1. - 1. / (1. + 0.01 * phase * (0.9 - self.water_stress))))
            .clamp(0., growth[6]);
        if fraction < growth[0] {
            let stress = (1.5708 * degree_day / (root[2] - canopy[3]))
                .sin()
                .max(0.)
                .min(self.water_stress);
            let ext = if growth[2] > 0. { growth[2] } else { 0.65 };
            let radiation = 0.02092 * radiation * (1. - (-ext * (plant.lai + 0.05)).exp());
            let growth_mass = 0.0001 * canopy[2] * radiation;
            let old = plant.mass;
            plant.mass += growth_mass * stress;
            self.live_mass += growth_mass * stress;
            self.max_mass = plant.mass;
            let leaf_mass = plant.mass * (1. - self.harvest_index);
            plant.cover = (1. - (-canopy[0] * leaf_mass).exp()).max(0.);
            if plant.cover >= 1. {
                plant.cover = 0.999;
            }
            plant.height = (1. - (-canopy[1] * plant.mass).exp()) * growth[7];
            let previous_root = self.root_mass;
            self.root_mass += (plant.mass - old) * root[6];
            plant.root =
                (root[5] * 0.5 * (1. + (3.03 * fraction / growth[0] - 1.47).sin())).min(depth);
            if self.root_mass > previous_root {
                if plant.root <= 0.15 {
                    self.root_15 = self.root_mass;
                } else {
                    let share = if plant.root <= 0.30 {
                        0.6
                    } else if plant.root <= 0.60 {
                        0.45
                    } else {
                        0.42
                    };
                    self.root_15 += (self.root_mass - previous_root) * share;
                }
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
                let prev = plant.mass;
                plant.mass -= self.daily_mass_loss;
                residue.add_flat(prev - plant.mass);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use openwepp_input_contract::parsers::management::InitialCroplandData;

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
        residue.herbicide(0., 0.0745444447);
        residue.herbicide(0., 0.133717701);
        let before = residue.dead_root();
        residue.herbicide(0., 0.0290106498);
        assert!((residue.dead_root() - (before + 0.0290106498)).abs() < 1e-7);
    }

    #[test]
    fn p962_corn_growth_at_full_water_supply() {
        // GROW entry and return, P962 2008/182, dated Forest release.
        let (crop, ini, dates) = corn_fixture();
        let mut state = Annual {
            heat: 202.949997,
            water_stress: 1.00000012,
            heat_fraction: 0.000591888558,
            harvest_index: 0.000295944279,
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

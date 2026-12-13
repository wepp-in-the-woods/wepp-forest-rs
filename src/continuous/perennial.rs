//! Cropland perennials in Forest STMGET, PTGRP, CUTGRZ, RESUP and GROW.
use super::plant::{GROW_HALF_PI, Plant, ResidueCover};
use openwepp_input_contract::parsers::management::{PlantCroplandData, YearlyPerennialData};

pub(super) fn valid_grazing_cycles(dates: &YearlyPerennialData) -> bool {
    !dates.grazing_cycles.is_empty()
        && dates.grazing_cycles.iter().all(|cycle| {
            [cycle.area, cycle.digest, cycle.bodywt, cycle.animal]
                .iter()
                .all(|&value| (value as f32).is_finite())
                && cycle.area as f32 > 0.
                && cycle.digest as f32 > 0.
                && cycle.bodywt >= 0.
                && cycle.animal >= 0.
        })
}

#[derive(Default)]
pub(super) struct TemperatureHistory {
    lows: [f32; 6],
    highs: [f32; 6],
    days: usize,
    means: (f32, f32),
}
impl TemperatureHistory {
    pub(super) fn observe(&mut self, low: f32, high: f32) -> (f32, f32) {
        // STMGET starts IDTOT at zero. Day six belongs to the initial average.
        if self.days < 6 {
            self.lows[self.days] = low;
            self.highs[self.days] = high;
            let n = self.days as f32;
            self.days += 1;
            self.means = (
                (self.means.0 * n + low) / self.days as f32,
                (self.means.1 * n + high) / self.days as f32,
            );
        } else {
            self.lows[5] = low;
            self.highs[5] = high;
            self.lows.copy_within(1..6, 0);
            self.highs.copy_within(1..6, 0);
            self.means = (
                self.lows[..5].iter().sum::<f32>() / 5.,
                self.highs[..5].iter().sum::<f32>() / 5.,
            );
        }
        self.means
    }
}

#[derive(Default)]
pub(super) struct Perennial {
    pub(super) heat: f32,
    pub(super) grazed: f32,
    pub(super) canopy_fraction: f32,
    frozen: bool,
    burned: bool,
    recovery: usize,
    grazing_cycle: Option<usize>,
    pub live_mass: f32,
    pub(super) root_mass: f32,
    pub root_15: f32,
    pub root_30: f32,
    pub root_60: f32,
    pub(super) peak_mass: f32,
    pub(super) peak_cover: f32,
    pub(super) index: super::plant::HarvestIndex,
    pub(super) nutrient_limit: Option<f32>,
    senescence_days: usize,
    partition_on_freeze: bool,
}

impl Perennial {
    pub fn new(plant: &Plant, crop: &PlantCroplandData, season: f32) -> Self {
        let root_mass = if plant.root > 0. {
            crop.residue_line[7] as f32
        } else {
            0.
        };
        let [root_15, root_30, root_60] =
            super::plant::root_bands([0.; 3], plant.root, 0., root_mass);
        Self {
            live_mass: plant.mass,
            root_mass,
            root_15,
            root_30,
            root_60,
            heat: season * plant.lai / crop.terminal_line[1] as f32,
            ..Self::default()
        }
    }

    // INIT1 seeds mature roots only at simulation startup. A later
    // change of schedule uses the stocks already present on the OFE.
    pub(super) fn from_annual(prior: &super::annual::Annual) -> Self {
        Self {
            heat: prior.heat,
            index: prior.index,
            peak_mass: prior.max_mass,
            peak_cover: prior.max_cover,
            live_mass: prior.live_mass,
            root_mass: prior.root_mass,
            root_15: prior.root_15,
            root_30: prior.root_30,
            root_60: prior.root_60,
            ..Self::default()
        }
    }

    // INFPAR scales conductivity during perennial establishment until half
    // the mature root mass is present.
    pub(super) fn conductivity_factor(&self, crop: &PlantCroplandData) -> f32 {
        let mature = crop.residue_line[7] as f32;
        if self.root_mass > 0.5 * mature {
            1.81
        } else if mature > 0. {
            1. + 1.62 * self.root_mass / mature
        } else {
            1.
        }
    }

    // PTGRP inverts its canopy height equation to obtain the dry mass below the cutter.
    // A cut precedes the daily growth step and leaves the live roots in place.
    fn cut(&mut self, plant: &mut Plant, crop: &PlantCroplandData, season: f32) -> f32 {
        let cutting_height = (crop.canopy_line[7] as f32).max(0.);
        if plant.height <= cutting_height {
            return 0.;
        }
        let height_fraction = cutting_height / crop.growth_line[7] as f32;
        let retained =
            (-(-height_fraction).ln_1p() / crop.canopy_line[1] as f32).clamp(0., plant.mass);
        let exported = plant.mass - retained;
        self.live_mass = (self.live_mass - exported).max(0.);
        plant.mass = retained;
        plant.update(crop);
        plant.cover = plant.cover.min(0.999);
        self.heat = season * plant.lai / crop.terminal_line[1] as f32;
        self.peak_mass = retained;
        self.peak_cover = plant.cover;
        self.senescence_days = 0;
        exported
    }

    // PTGRP initializes the cycle cursor on the first eligible day and advances
    // it on the exclusive end date. Growth can continue after the withdrawal.
    fn graze(&mut self, plant: &mut Plant, dates: &YearlyPerennialData, day: usize, minimum: f32) {
        let Some(index) = self.grazing_cycle else {
            self.grazing_cycle = Some(0);
            return;
        };
        let Some(cycle) = dates.grazing_cycles.get(index) else {
            self.grazing_cycle = Some(0);
            return;
        };
        if day == cycle.gend {
            self.grazing_cycle = (index + 1 < dates.grazing_cycles.len()).then_some(index + 1);
        } else if (cycle.gday..cycle.gend).contains(&day) && plant.mass > minimum {
            let demand = (0.1 * ((cycle.bodywt as f32).powf(0.75) / cycle.digest as f32))
                * cycle.animal as f32
                / cycle.area as f32;
            self.live_mass = (self.live_mass - demand).max(0.);
            plant.mass = (plant.mass - demand).max(0.);
        }
    }

    pub fn step(
        &mut self,
        plant: &mut Plant,
        residue: &mut ResidueCover,
        crop: &PlantCroplandData,
        dates: &YearlyPerennialData,
        day: usize,
        season: f32,
        depth: f32,
        means: (f32, f32),
        low: f32,
        high: f32,
        radiation: f32,
        water_stress: f32,
        rap: Option<super::rap::Day<'_>>,
    ) -> Result<Option<f32>, &'static str> {
        self.grazed = 0.;
        // CONTIN clears NCOUNT for every plane at the year boundary.
        if day == 1 {
            self.senescence_days = 0;
        }
        let (mean_low, mean_high) = means;
        if day < dates.jdplt {
            return Ok(None);
        }
        if day == dates.jdplt {
            self.canopy_fraction = 0.;
            self.frozen = false;
            self.partition_on_freeze = true;
            self.burned = false;
            self.recovery = 0;
            self.peak_mass = 0.;
            self.peak_cover = 0.;
            self.heat = 0.;
            self.root_mass = 0.;
            [self.root_15, self.root_30, self.root_60] = [0.; 3];
            self.senescence_days = 0;
            plant.mass = 0.;
            plant.root = 0.;
            plant.update(crop);
            return Ok(None);
        }
        let row_width = if dates.rw > 0. {
            dates.rw as f32
        } else {
            crop.residue_line[4] as f32
        };
        if dates.jdstop != 0 && day >= dates.jdstop {
            if day == dates.jdstop {
                self.canopy_fraction = 0.;
                residue.terminate_perennial(
                    crop,
                    row_width,
                    self.peak_mass,
                    plant.mass,
                    self.root_15,
                    self.root_mass,
                );
                self.live_mass = 0.;
                self.heat = 0.;
                self.root_mass = 0.;
                [self.root_15, self.root_30, self.root_60] = [0.; 3];
                self.peak_mass = 0.;
                self.peak_cover = 0.;
                self.senescence_days = 0;
                plant.root = 0.;
                plant.mass = 0.;
                plant.update(crop);
            }
            return Ok(None);
        }
        if dates.mgtopt == 1 && dates.cut_days.contains(&day) {
            let old_cover = plant.cover;
            let exported = self.cut(plant, crop, season);
            if rap.is_some() && dates.jdharv != 0 && exported > 0. {
                plant.lai = crop.terminal_line[1] as f32 * old_cover;
                self.heat = season * plant.lai / crop.terminal_line[1] as f32;
            }
            return Ok(Some(exported));
        }
        if dates.mgtopt == 2 {
            let before = plant.mass;
            self.graze(plant, dates, day, crop.canopy_line[6] as f32);
            self.grazed = before - plant.mass;
        }
        if self.burned {
            if mean_high > crop.residue_line[9] as f32 {
                self.recovery = 0;
                return Ok(None);
            }
            if self.recovery < 5 {
                self.recovery += 1;
                return Ok(None);
            }
            self.burned = false;
        } else if mean_high > crop.residue_line[9] as f32 {
            // PTGRP allows growth today. Count recovery from this exceedance.
            self.recovery = 0;
            self.burned = true;
        }
        if mean_low <= crop.terminal_line[0] as f32 {
            if !self.frozen {
                if self.partition_on_freeze && plant.mass > 0. {
                    residue.partition(crop, row_width, self.peak_mass);
                    self.partition_on_freeze = false;
                }
                self.senescence_days = 0;
                residue.add_standing(plant.mass);
                self.frozen = true;
                self.heat = 0.;
                self.live_mass = 0.;
                plant.mass = 0.;
                plant.update(crop);
            }
            return Ok(None);
        }
        if self.frozen {
            // PTGRP calls INITGR on thaw. An established overwintering
            // stand has already emerged, even when its shoots died back.
            let harvest = match dates.mgtopt {
                1 => dates
                    .cut_days
                    .iter()
                    .find(|&&d| d >= day)
                    .or(dates.cut_days.last())
                    .copied()
                    .unwrap_or(0),
                2 => dates
                    .grazing_cycles
                    .iter()
                    .find(|c| c.gend > day)
                    .map_or(0, |c| c.gend),
                _ => dates.jdharv,
            };
            let threshold = crop.canopy_line[5] as f32;
            if harvest < dates.jdplt && self.heat < threshold {
                self.heat = threshold + 0.1;
            }
            self.frozen = false;
            self.canopy_fraction = 0.;
        }
        let base = crop.canopy_line[3] as f32;
        let degree = ((low + high) / 2. - base).max(0.);
        self.heat += degree;
        if rap.is_some() && day == 1 {
            self.heat = 0.;
        }
        if self.heat < crop.canopy_line[5] as f32
            || (rap.is_some() && dates.jdharv == 0 && plant.height >= crop.growth_line[7] as f32)
        {
            self.canopy_fraction = 0.;
            return Ok(None);
        }
        let fraction = (self.heat / season).min(1.);
        self.index
            .advance(fraction, crop.growth_line[6] as f32, water_stress);
        if dates.jdharv > 0
            && day >= dates.jdharv
            && (rap.is_some() || fraction >= crop.growth_line[0] as f32)
        {
            if self.senescence_days == 0 {
                residue.partition(crop, row_width, self.peak_mass);
            }
            self.senescence_days += 1;
            let period = match crop.residue_line[8] as usize {
                0 if rap.is_none() => 14,
                days => days,
            };
            if self.senescence_days <= period {
                plant.cover -= self.peak_cover * (1. - crop.canopy_line[8] as f32) / period as f32;
                let loss = self.peak_mass * (1. - crop.growth_line[1] as f32) / period as f32;
                if rap.is_some() {
                    // GROW_RAP retains TLIVE during scheduled senescence.
                    let before = plant.mass;
                    plant.mass -= loss;
                    residue.add_flat(before - plant.mass);
                    plant.lai = crop.terminal_line[1] as f32 * plant.cover;
                } else {
                    plant.shed_shoots(loss, &mut self.live_mass, residue);
                    plant.lai = crop.terminal_line[1] as f32 * plant.mass
                        / (plant.mass + 0.2756 * (-13.6 * plant.mass).exp());
                }
            }
            return Ok(None);
        }
        let angle = GROW_HALF_PI * degree / (crop.residue_line[2] as f32 - base);
        let temperature = if rap.is_some() {
            super::portable::sin(angle)
        } else {
            angle.sin()
        };
        let stress = temperature.max(0.).min(water_stress);
        if let Some(day) = rap {
            day.grow(
                self,
                plant,
                crop,
                dates.jdharv != 0,
                fraction,
                stress,
                depth,
            )?;
            return Ok(None);
        }
        let stress = stress.min(self.nutrient_limit.unwrap_or(1.));
        let ext = if crop.growth_line[2] > 0. {
            crop.growth_line[2] as f32
        } else {
            0.65
        };
        let par = 0.02092 * radiation * (1. - (-ext * (plant.lai + 0.05)).exp());
        let gain = 0.0001 * crop.canopy_line[2] as f32 * par * stress;
        let previous = plant.mass;
        plant.mass += gain;
        self.live_mass += gain;
        plant.update(crop);
        if plant.cover >= 1. {
            plant.cover = 0.999;
        }
        self.peak_mass = plant.mass;
        self.peak_cover = plant.cover;
        let max_mass = crop.residue_line[7] as f32;
        let max_depth = crop.residue_line[5] as f32;
        if self.root_mass >= max_mass {
            plant.root = max_depth.min(depth);
        } else {
            let previous_root = self.root_mass;
            self.root_mass = (previous_root
                + (plant.mass - previous) * crop.residue_line[6] as f32)
                .min(max_mass);
            let increment = self.root_mass - previous_root;
            let min_depth = max_depth
                * 0.5
                * (1. + (3.03 * fraction / crop.growth_line[0] as f32 - 1.47).sin());
            plant.root = (plant.root + increment / max_mass * max_depth)
                .max(min_depth)
                .min(max_depth.min(depth));
            if increment > 0. {
                [self.root_15, self.root_30, self.root_60] = super::plant::root_bands(
                    [self.root_15, self.root_30, self.root_60],
                    plant.root,
                    previous_root,
                    self.root_mass,
                );
            }
        }
        Ok(None)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use openwepp_input_contract::parsers::management::InitialCroplandData;

    fn bromegrass_fixture() -> (PlantCroplandData, InitialCroplandData) {
        let crop = PlantCroplandData {
            crunit: String::new(),
            canopy_line: [14., 23., 35., 10., 5., 30., 0.1, 0.152, 0.7, 0.0022],
            growth_line: [0.85, 0.9, 0.65, 0.99, 12., 0., 0.9, 0.51],
            residue_line: [0.009, 0.009, 25., 0., 0.006, 0.3, 0.33, 0.34, 14., 32.],
            mfocod: 2,
            terminal_line: [1.1, 9., 0.],
            rcc: None,
            routing: None,
        };
        let ini = InitialCroplandData {
            base_line: [1.2, 0.5, 200., 92., 0., 0.5],
            iresd: 1,
            imngmt: 2,
            residue_line: [500., 0.02, 0.5, 0.02, 0.],
            rtyp: 1,
            thaw_line: [0., 0., 0.1, 0.2, 0.],
            terminal_line: [0.2, 0.],
            understory_line: None,
        };
        (crop, ini)
    }

    #[test]
    fn p181_calendar_switch_uses_live_grass_stocks_on_the_first_wheat_day() {
        // Forest 1203c4075, OFE 1. GROW on 2008/366 followed by
        // PTGRA on 2009/1, without a kill or planting in between.
        use super::super::annual::Annual;
        use openwepp_input_contract::parsers::management::YearlyAnnualFallowData;
        let (mut crop, ini) = bromegrass_fixture();
        crop.canopy_line = [14., 3., 0., 2., 5., 5., 0., 4., 1., 0.01];
        crop.growth_line = [0.5, 1., 0.65, 0.99, 17., 0., 0.42, 1.];
        crop.residue_line = [0., 0., 20., 0.1, 0.25, 0.4, 0.33, 0.2, 90., 40.];
        crop.terminal_line = [-40., 9., 0.];
        let grass = YearlyPerennialData {
            jdplt: 0,
            jdstop: 0,
            jdharv: 0,
            rw: 0.,
            mgtopt: 3,
            cut_days: vec![],
            grazing_cycles: vec![],
        };
        let mut plant = Plant::new(&crop, 0.6, 0., 1.8);
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut prior = Perennial::new(&plant, &crop, 2634.85);
        prior.heat = 3467.089;
        // HIA includes the prior season’s stress history on entry to GROW.
        prior.index.value = 0.407675;
        prior.index.heat_fraction = 0.97068775;
        prior
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &grass,
                366,
                2634.85,
                1.8,
                (-5., 0.),
                -5.,
                0.,
                100.,
                1.,
                None,
            )
            .unwrap();
        assert!((prior.index.value - 0.407675).abs() < 1e-6);
        let mut annual = Annual::default();
        annual.carry = 0.0001;
        annual.water_stress = 1.;
        annual.resume(prior);
        assert_eq!(annual.carry, 0.0001);
        assert_eq!(annual.heat, 3467.089);
        assert_eq!(annual.root_mass, 0.2);
        assert!((annual.root_15 - 0.09).abs() < 1e-7);
        assert!((annual.root_30 - 0.06).abs() < 1e-7);
        assert!((annual.root_60 - 0.05).abs() < 1e-7);
        assert_eq!(annual.live_mass, plant.mass);
        let wheat = YearlyAnnualFallowData {
            jdplt: 288,
            jdharv: 288,
            rw: 0.254,
            resmgt: 6,
            extension: None,
        };
        crop.canopy_line = [15.6, 3., 35., 2., 5.22794, 60., 0., 0.3, 0.9, 0.005];
        crop.growth_line = [0.8, 0.8, 0.65, 0.992, 3., 0., 0.41, 1.];
        crop.residue_line = [0.0085, 0.0085, 25., 0.25, 0.075, 1.5, 0.2, 0., 14., 0.];
        crop.terminal_line = [0., 5., 0.];
        let before = residue.mass(0.5) + plant.mass;
        assert_eq!(
            annual.step(
                &mut plant,
                &mut residue,
                &crop,
                &wheat,
                1,
                -0.55,
                100.,
                1.8,
                2640.85
            ),
            None
        );
        assert!((annual.index.value - 0.407675).abs() < 1e-6);
        assert!((plant.mass - 0.0648977).abs() < 1e-7);
        assert!((plant.cover - 0.59571433).abs() < 1e-7);
        assert!((residue.mass(0.5) + plant.mass - before).abs() < 1e-7);
        let next = Perennial::from_annual(&annual);
        assert_eq!(next.root_mass, 0.2);
        assert_eq!(next.live_mass, plant.mass);
        assert_eq!(next.heat, annual.heat);
    }

    #[test]
    fn p181_mixed_rotation_advances_root_depth_even_without_shoot_growth() {
        use super::super::{
            CropPhase, YearlyAnnualFallowData, YearlyCroplandBranch, YearlyPerennialData,
        };
        let (mut grass, ini) = bromegrass_fixture();
        grass.canopy_line = [1., 3., 0., 2., 5., 5., 0., 1., 1., 0.005];
        grass.growth_line = [1., 1., 0.65, 0.99, 17., 0., 0.42, 0.6];
        grass.residue_line = [0., 0., 20., 0.1, 0.1, 0.6, 0.33, 0.2, 90., 40.];
        grass.terminal_line = [-40., 6., 0.];
        let perennial = YearlyCroplandBranch::Perennial(YearlyPerennialData {
            jdplt: 0,
            jdstop: 0,
            jdharv: 0,
            rw: 0.,
            mgtopt: 3,
            cut_days: vec![],
            grazing_cycles: vec![],
        });
        let phase = CropPhase {
            pipe: None,
            contour: None,
            crop_type: 7,
            crop: &grass,
            coefficients: None,
            branch: &perennial,
            surface: None,
            fallow: false,
            ridge_sequence: false,
            heat_units: 2634.85,
            last_day: 365,
        };
        assert!(!phase.needs_daily_updates());
        let annual = YearlyCroplandBranch::AnnualOrFallow(YearlyAnnualFallowData {
            jdplt: 288,
            jdharv: 288,
            rw: 0.254,
            resmgt: 6,
            extension: None,
        });
        let mut wheat = grass.clone();
        wheat.canopy_line[2] = 35.;
        wheat.residue_line[0] = 0.0085;
        let prior = CropPhase {
            crop_type: 2,
            crop: &wheat,
            branch: &annual,
            ..phase
        };
        assert!([prior, phase].iter().any(CropPhase::needs_daily_updates));

        // P181 OFE 15, 2021 day 150. Forest 81637c686 GROW raises
        // the heat-based minimum depth without producing any dry matter.
        let mut plant = Plant::unplanted(0.);
        plant.mass = 0.0015075228;
        plant.root = 0.112659596;
        plant.update(&grass);
        let mut residue = ResidueCover::new(&ini, &grass);
        let mut state = Perennial {
            heat: 691.8001,
            root_mass: 0.0003015045,
            live_mass: plant.mass,
            ..Default::default()
        };
        let before = (plant.mass, state.root_mass);
        state
            .step(
                &mut plant,
                &mut residue,
                &grass,
                phase.dates().1.unwrap(),
                150,
                phase.heat_units,
                1.8,
                (5., 25.6),
                5.,
                25.6,
                679.,
                1.,
                None,
            )
            .unwrap();
        assert_eq!(before, (plant.mass, state.root_mass));
        assert_eq!(state.heat, 705.1001);
        assert!((plant.root - 0.11626511).abs() < 1e-7);
    }

    #[test]
    fn wheat_to_alfalfa_keeps_the_running_temperature_window() {
        let mut history = TemperatureHistory::default();
        for _ in 0..184 {
            history.observe(10., 20.);
        }
        // On the tenth day of a new stand the window must still include
        // day six. Only the first six days of the simulation use startup.
        for _ in 185..189 {
            history.observe(10., 20.);
        }
        for high in [33.1, 28.2, 36.3, 33.7, 34.2] {
            history.observe(10., high);
        }
        assert!((history.means.1 - 33.1).abs() < 1e-5);
    }

    #[test]
    fn grazing_debits_the_active_cycles_forage_before_growth() {
        use openwepp_input_contract::parsers::management::YearlyPerennialGrazingCycle;

        let cycle = |area, digest, gday, gend| YearlyPerennialGrazingCycle {
            area,
            digest,
            gday,
            gend,
            animal: 1.,
            bodywt: 500.,
        };
        let mut dates = YearlyPerennialData {
            jdplt: 0,
            jdstop: 0,
            jdharv: 0,
            rw: 0.,
            mgtopt: 2,
            cut_days: vec![],
            grazing_cycles: vec![cycle(10000., 0.6, 190, 191), cycle(20000., 0.8, 230, 231)],
        };
        assert!(valid_grazing_cycles(&dates));
        let mut state = Perennial::default();
        let mut plant = Plant::unplanted(0.);
        plant.mass = 0.483176649;
        state.live_mass = plant.mass;
        for (day, expected) in [
            (189, 0.),
            (190, 0.00176228548),
            (191, 0.),
            (230, 0.00066085705),
            (231, 0.),
        ] {
            let entering = plant.mass;
            state.graze(&mut plant, &dates, day, 0.1);
            assert!((entering - plant.mass - expected).abs() < 1e-7);
            assert_eq!(state.live_mass, plant.mass);
        }

        // The critical standing mass is a threshold for starting a debit.
        state.graze(&mut plant, &dates, 189, 0.1);
        plant.mass = 0.1;
        state.live_mass = 0.05;
        state.graze(&mut plant, &dates, 190, 0.1);
        assert_eq!(plant.mass, 0.1);
        assert_eq!(state.live_mass, 0.05);
        plant.mass = 0.001;
        state.live_mass = 0.001;
        state.graze(&mut plant, &dates, 190, 0.);
        assert_eq!(plant.mass, 0.);
        assert_eq!(state.live_mass, 0.);
        for (live, herd, total_after, live_after) in [
            (0.1, 1., 0.481414378, 0.098237716),
            (0.001, 1., 0.481414378, 0.),
            (0.1, 0., 0.483176649, 0.1),
            (0.1, 500., 0., 0.),
        ] {
            plant.mass = 0.483176649;
            state.live_mass = live;
            dates.grazing_cycles[0].animal = herd;
            state.graze(&mut plant, &dates, 190, 0.1);
            assert!((plant.mass - total_after).abs() < 1e-7);
            assert!((state.live_mass - live_after).abs() < 1e-7);
        }
        dates.grazing_cycles[0].area = 0.;
        assert!(!valid_grazing_cycles(&dates));
    }

    #[test]
    fn established_alfalfa_resumes_growth_on_the_first_thaw() {
        let (mut crop, ini) = bromegrass_fixture();
        crop.canopy_line[2] = 13.00159;
        crop.canopy_line[3] = 4.;
        crop.residue_line[2] = 20.;
        crop.terminal_line[0] = 0.5;
        for (jdplt, expected_heat, expected_cover) in [(187, 41.65, 0.00221520662), (0, 11.55, 0.)]
        {
            let dates = YearlyPerennialData {
                jdplt,
                jdharv: 0,
                jdstop: 0,
                rw: 0.,
                mgtopt: 3,
                cut_days: vec![],
                grazing_cycles: vec![],
            };
            let mut plant = Plant::new(&crop, 0., 0., 1.8);
            let mut state = Perennial {
                frozen: true,
                ..Default::default()
            };
            let mut residue = ResidueCover::new(&ini, &crop);
            state
                .step(
                    &mut plant,
                    &mut residue,
                    &crop,
                    &dates,
                    278,
                    1000.,
                    1.8,
                    (2., 20.),
                    8.,
                    23.1,
                    201.,
                    1.,
                    None,
                )
                .unwrap();
            assert!((state.heat - expected_heat).abs() < 1e-5);
            assert!((plant.cover - expected_cover).abs() < 1e-7);
        }
    }

    #[test]
    fn alfalfa_root_increment_respects_crop_and_soil_limits_before_partitioning() {
        let (mut crop, ini) = bromegrass_fixture();
        crop.canopy_line[2] = 13.00159;
        crop.canopy_line[3] = 4.;
        crop.canopy_line[5] = 0.;
        crop.residue_line[2] = 20.;
        crop.residue_line[7] = 0.60002;
        let dates = YearlyPerennialData {
            jdplt: 0,
            jdharv: 0,
            jdstop: 0,
            rw: 0.,
            mgtopt: 3,
            cut_days: vec![],
            grazing_cycles: vec![],
        };
        // Match Forest GROW's day 288 shoot gain and entering root stocks.
        let radiation =
            0.00245859474 / (0.0001 * 13.00159 * 0.02092 * (1. - (-0.65_f32 * 1.05).exp()));
        for (crop_max, soil, expected_depth, shallow_fraction) in [
            (0.6, 1.8, 0.6, 0.45),
            (0.8, 0.6, 0.6, 0.45),
            (0.8, 1.8, 0.600742936, 0.42),
        ] {
            crop.residue_line[5] = crop_max;
            let mut plant = Plant::new(&crop, 0., 0., soil);
            plant.mass = 0.125;
            plant.lai = 1.;
            plant.root = 0.599661171;
            let mut state = Perennial {
                root_mass: 0.539068639,
                root_15: 0.25,
                ..Default::default()
            };
            let mut residue = ResidueCover::new(&ini, &crop);
            state
                .step(
                    &mut plant,
                    &mut residue,
                    &crop,
                    &dates,
                    288,
                    1000.,
                    soil,
                    (20., 20.),
                    20.,
                    20.,
                    radiation,
                    1.,
                    None,
                )
                .unwrap();
            assert!((state.root_mass - 0.539879978).abs() < 1e-7);
            assert!((plant.root - expected_depth).abs() < 1e-7);
            let increment = state.root_mass - 0.539068639;
            assert!((state.root_15 - (0.25 + increment * shallow_fraction)).abs() < 1e-7);
        }
    }

    #[test]
    fn palouse_bromegrass_freezes_and_resumes_growth_after_emergence() {
        let (crop, ini) = bromegrass_fixture();
        let mut plant = Plant::new(&crop, 0.5, 0., 1.8);
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut state = Perennial::new(&plant, &crop, 913.599976);
        assert!(plant.mass > 0.);
        assert_eq!(state.live_mass, plant.mass);
        let live_roots = (plant.root, state.root_mass, state.root_15);
        assert!((state.heat - 237.983826).abs() < 0.0001);
        let dates = YearlyPerennialData {
            jdplt: 0,
            jdharv: 0,
            jdstop: 0,
            rw: 0.,
            mgtopt: 3,
            cut_days: vec![],
            grazing_cycles: vec![],
        };
        state
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                1,
                913.6,
                1.8,
                (-10.6, 1.1),
                -10.6,
                1.1,
                104.,
                1.,
                None,
            )
            .unwrap();
        residue.cover(&mut plant, 1.);
        assert_eq!(plant.mass, 0.);
        assert_eq!((plant.root, state.root_mass, state.root_15), live_roots);
        assert!((plant.standing - 0.0495105125).abs() < 1e-7);
        // PTGRP and GROW operands on 2008/139 before crossing the heat threshold.
        state.heat = 25.8;

        state.frozen = false;
        state
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                139,
                913.6,
                1.8,
                (14.4, 26.7),
                14.4,
                26.7,
                610.,
                1.,
                None,
            )
            .unwrap();
        assert!((plant.mass - 0.00127596).abs() < 1e-8);
        assert!((plant.cover - 0.0177048).abs() < 1e-7);
        assert!((plant.lai - 0.0421984).abs() < 1e-7);
        assert_eq!(plant.root, 0.3);
    }
    #[test]
    fn alfalfa_first_cut_debits_the_mass_used_for_interception() {
        // Native PTGRP operands, OFE 1, year 1/day 152, alfalfa with cuttings.
        let (mut crop, _) = bromegrass_fixture();
        crop.canopy_line[7] = 0.14999;
        crop.growth_line[7] = 0.80011;
        crop.terminal_line[1] = 6.;
        for (live_before, expected_live) in [
            (0.0601725802, 0.00902575068),
            (0.055, 0.0038531724),
            (0.004, 0.),
        ] {
            let mut plant = Plant::new(&crop, 0., 0., 1.8);
            plant.mass = 0.0601725802;
            plant.height = 0.599616826;
            let mut state = Perennial::new(&plant, &crop, 1000.);
            state.live_mass = live_before;
            let exported = state.cut(&mut plant, &crop, 1000.);
            assert!((exported - 0.0511468276).abs() < 1e-7);
            assert!((plant.mass - 0.00902575068).abs() < 1e-7);
            assert!((state.live_mass - expected_live).abs() < 1e-7);
        }
    }

    #[test]
    fn cutting_exports_only_available_shoot_mass_and_preserves_regrowth() {
        let (crop, ini) = bromegrass_fixture();
        let mut dates = YearlyPerennialData {
            jdplt: 0,
            jdharv: 0,
            jdstop: 155,
            rw: 0.,
            mgtopt: 1,
            cut_days: vec![152, 153],
            grazing_cycles: vec![],
        };
        let mut plant = Plant::new(&crop, 0.5, 0., 1.8);
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut state = Perennial::new(&plant, &crop, 1000.);
        let root_mass = state.root_mass;
        let root_15 = state.root_15;
        let depth_before_cut = plant.root;
        let initial_mass = plant.mass;
        state.live_mass = plant.mass;
        let flat_before = residue.mass(0.5);
        let buried_before = residue.buried();
        let dead_roots_before = residue.dead_root();
        let advance = |state: &mut Perennial,
                       plant: &mut Plant,
                       residue: &mut ResidueCover,
                       dates: &YearlyPerennialData,
                       day| {
            state
                .step(
                    plant,
                    residue,
                    &crop,
                    dates,
                    day,
                    1000.,
                    1.8,
                    (15., 25.),
                    15.,
                    25.,
                    550.,
                    1.,
                    None,
                )
                .unwrap()
        };
        let exported = advance(&mut state, &mut plant, &mut residue, &dates, 152).unwrap();
        assert!(exported > 0.);
        assert!((exported + plant.mass - initial_mass).abs() < 1e-7);
        assert!((plant.height - crop.canopy_line[7] as f32).abs() < 1e-7);
        assert!((state.live_mass - plant.mass).abs() < 1e-7);
        assert_eq!(
            (plant.root, state.root_mass, state.root_15),
            (depth_before_cut, root_mass, root_15)
        );
        assert_eq!(residue.mass(0.5), flat_before);
        assert_eq!(residue.dead_root(), dead_roots_before);

        // A second pass with the cutter above the residual canopy removes nothing.
        let mut short_crop = crop.clone();
        short_crop.canopy_line[7] += 0.01;
        let retained = plant.mass;
        let retained_live = state.live_mass;
        assert_eq!(
            state
                .step(
                    &mut plant,
                    &mut residue,
                    &short_crop,
                    &dates,
                    153,
                    1000.,
                    1.8,
                    (15., 25.),
                    15.,
                    25.,
                    550.,
                    1.,
                    None,
                )
                .unwrap(),
            Some(0.)
        );
        assert_eq!(plant.mass, retained);
        assert_eq!(state.live_mass, retained_live);
        assert_eq!(
            advance(&mut state, &mut plant, &mut residue, &dates, 154),
            None
        );
        assert!(plant.mass > retained);

        let last_mass = plant.mass;
        assert_eq!(
            advance(&mut state, &mut plant, &mut residue, &dates, 155),
            None
        );
        residue.cover(&mut plant, 0.5);
        assert_eq!(plant.standing, last_mass);
        assert_eq!(residue.mass(0.5), flat_before);
        assert_eq!(residue.buried(), buried_before);
        assert!((residue.dead_root() - dead_roots_before - root_15).abs() < 1e-7);
        assert!((residue.deep_dead_roots() + root_15 - root_mass).abs() < 1e-7);
        assert_eq!(
            (state.root_mass, state.root_15, plant.root, plant.mass),
            (0., 0., 0., 0.)
        );
        assert_eq!(
            advance(&mut state, &mut plant, &mut residue, &dates, 156),
            None
        );
        assert_eq!((plant.root, plant.mass), (0., 0.));

        dates.jdplt = 160;
        dates.jdstop = 0;
        advance(&mut state, &mut plant, &mut residue, &dates, 160);
        assert_eq!((state.live_mass, plant.mass, plant.root), (0., 0., 0.));
        residue.cover(&mut plant, 0.5);
        assert_eq!(plant.standing, last_mass);
        assert_eq!(residue.mass(0.5), flat_before);
        assert!((residue.dead_root() - dead_roots_before - root_15).abs() < 1e-7);
        assert!((residue.deep_dead_roots() + root_15 - root_mass).abs() < 1e-7);
    }

    fn charleston_fixture() -> (PlantCroplandData, InitialCroplandData, YearlyPerennialData) {
        let crop = PlantCroplandData {
            crunit: String::new(),
            canopy_line: [14., 23., 15., 2., 5., 10., 0., 0.15, 0.5, 0.006],
            growth_line: [0.85, 0.25, 0.5, 0.99, 5., 0., 0.42, 0.6],
            mfocod: 2,
            residue_line: [0.0074, 0.0074, 12., 0.1, 0.3, 0.2, 0.33, 0.15, 14., 32.],
            terminal_line: [-40., 2., 0.],
            rcc: None,
            routing: None,
        };
        let ini = InitialCroplandData {
            base_line: [1.4, 0.2, 500., 500., 0., 0.5],
            iresd: 2,
            imngmt: 2,
            residue_line: [1000., 0.1, 0.5, 0.05, 0.],
            rtyp: 1,
            thaw_line: [0., 0., 0.1, 0.2, 0.],
            terminal_line: [0.001, 0.003],
            understory_line: None,
        };
        let dates = YearlyPerennialData {
            jdplt: 121,
            jdharv: 258,
            jdstop: 0,
            rw: 0.,
            mgtopt: 3,
            cut_days: vec![],
            grazing_cycles: vec![],
        };
        (crop, ini, dates)
    }

    #[test]
    fn charleston_repeated_heat_needs_five_new_recovery_days() {
        // Matched PTGRP/GROW probe. Isolate the heat update before emergence.
        let (mut crop, ini, dates) = charleston_fixture();
        crop.canopy_line[5] = 1e6;
        let mut plant = Plant::unplanted(0.);
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut state = Perennial::new(&plant, &crop, 4018.6499);
        let mut advance = |state: &mut Perennial, day, high, average| {
            state
                .step(
                    &mut plant,
                    &mut residue,
                    &crop,
                    &dates,
                    day,
                    4018.6499,
                    0.6,
                    (16., high),
                    average,
                    average,
                    0.,
                    1.,
                    None,
                )
                .unwrap();
        };
        advance(&mut state, 199, 32.50, 20.);
        advance(&mut state, 200, 32.02, 20.);
        for day in 201..=205 {
            advance(&mut state, day, 30., 20.);
            assert_eq!(state.heat, 18.);
        }
        advance(&mut state, 206, 28.72, 21.1);
        assert_eq!(state.heat, 37.1);

        state.heat = 1986.35;
        advance(&mut state, 231, 32.08, 23.75);
        assert_eq!(state.heat, 2008.1);
        for day in 232..=236 {
            let high = if day == 232 { 31.7 } else { 32. };
            advance(&mut state, day, high, 22.75);
            assert_eq!(state.heat, 2008.1, "day {day}");
            assert_eq!(state.recovery, day - 231);
        }
        advance(&mut state, 237, 31., 20.);
        assert_eq!(state.heat, 2026.1);
        advance(&mut state, 238, 33., 20.);
        advance(&mut state, 239, 31., 20.);
        advance(&mut state, 240, 33., 20.);
        assert_eq!((state.recovery, state.heat), (0, 2044.1));
        advance(&mut state, 241, 32., 20.);
        assert_eq!(state.recovery, 1);
        advance(&mut state, 121, 30., 20.);
        assert_eq!((state.burned, state.recovery, state.heat), (false, 0, 0.));
        advance(&mut state, 122, 30., 20.);
        assert_eq!(state.heat, 18.);
    }

    #[test]
    fn charleston_fill_establishment_and_senescence() {
        let (crop, ini, dates) = charleston_fixture();
        let mut plant = Plant::unplanted(0.);
        let mut residue = ResidueCover::new(&ini, &crop);
        let mut state = Perennial::new(&plant, &crop, 4018.6499);
        state
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                121,
                4018.6499,
                0.6,
                (5., 22.),
                5.,
                22.,
                500.,
                1.,
                None,
            )
            .unwrap();
        state
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                122,
                4018.6499,
                0.6,
                (10.8, 28.8),
                10.8,
                28.8,
                548.,
                1.,
                None,
            )
            .unwrap();
        // Dated Forest GROW exit on 1/122, including new roots in the top 15 cm.
        assert!((plant.mass - 0.000143817699).abs() < 1e-9);
        assert!((plant.root - 0.000678843295).abs() < 1e-9);
        assert!((state.root_15 - 4.74598419e-5).abs() < 1e-10);
        // Exercise the senescence threshold with a fixed entering heat stock.
        state.heat = 3412.69946;
        state.peak_mass = 0.264976174;
        state.live_mass = 0.2;
        state.peak_cover = 0.975514293;
        plant.mass = state.peak_mass;
        plant.cover = state.peak_cover;
        state
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                342,
                4018.6499,
                0.6,
                (4.133333, 22.3),
                -3.4,
                16.1,
                124.,
                1.,
                None,
            )
            .unwrap();
        assert!((state.live_mass - (0.2 - (0.264976174 - plant.mass))).abs() < 1e-7);
        assert!((plant.mass - 0.250781029).abs() < 1e-7);
        assert!((plant.cover - 0.940674484).abs() < 1e-7);
        assert!((plant.lai - 1.9299643).abs() < 1e-6);
        // Planting resets structural biomass while IDAT's TLIVE carries over.
        let interception_mass = state.live_mass;
        state
            .step(
                &mut plant,
                &mut residue,
                &crop,
                &dates,
                121,
                4018.6499,
                0.6,
                (5., 22.),
                5.,
                22.,
                500.,
                1.,
                None,
            )
            .unwrap();
        assert_eq!((plant.mass, plant.root, state.root_15), (0., 0., 0.));
        assert_eq!(state.live_mass, interception_mass);
    }
}

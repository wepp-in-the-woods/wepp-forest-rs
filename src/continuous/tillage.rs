//! Forest b96bfced INPUT, DECOMP and SOIL on scheduled cropland operations.
use super::soil::Layer;
use openwepp_input_contract::parsers::management::{
    InitialCroplandData, OperationCroplandData, OperationScenario, OperationScenarioData,
    SurfaceOperation, SurfaceScenario,
};

pub(super) fn ridge_sequence(
    seq: &SurfaceScenario,
    operations: &[OperationScenario],
    management_version: &str,
) -> Result<bool, String> {
    let mut ridge = false;
    for event in &seq.operations {
        let index = event
            .op_ref
            .checked_sub(1)
            .and_then(|i| operations.get(i))
            .ok_or_else(|| {
                format!(
                    "unknown tillage operation {} on day {}",
                    event.op_ref, event.mdate
                )
            })?;
        let OperationScenarioData::Cropland(op) = &index.data;
        let residue_management = matches!(op.pcode, 11..=13)
            && management_version
                .parse::<f64>()
                .is_ok_and(|version| version >= 98.3);
        if !matches!(op.pcode, 1..=4 | 10) && !residue_management {
            return Err(format!(
                "unsupported residue management code {} on day {}",
                op.pcode, event.mdate
            ));
        }
        // INPUT flags the whole sequence. Still validate later implements.
        ridge |= establishes_ridge(op.effect_line[0] as f32, op.effect_line[1] as f32);
    }
    Ok(ridge)
}

fn establishes_ridge(height: f32, spacing: f32) -> bool {
    height >= 0.10 && spacing > 0.6 && spacing < 1.4
}

control_only! {
pub(super) fn intensities(op: &OperationCroplandData, mfocod: usize) -> (f32, f32) {
    if mfocod == 1 {
        (op.mfo1 as f32, op.effect_line[2] as f32)
    } else {
        (op.mfo2 as f32, op.effect_line[3] as f32)
    }
}
}

control_only! {
/// Flatten standing residue into the youngest cohort before burial.
pub(super) fn flatten(standing: &mut f32, mfo: f32) -> f32 {
    let previous = *standing;
    *standing *= (-8.535 * mfo.powi(2)).exp();
    previous - *standing
}
}

control_only! {
/// Mix one residue cohort, conserving mass across ridge, rill and buried pools.
pub(super) fn mix(
    ridge: &mut f32,
    rill: &mut f32,
    buried: &mut f32,
    cf: f32,
    mfo: f32,
    rmfo: f32,
    w: f32,
) {
    let remaining = |mass: f32, intensity: f32| {
        let i = f64::from(intensity);
        let x = f64::from(cf) * f64::from(mass);
        if intensity <= 0. {
            mass
        } else if intensity >= 1. {
            0.
        } else if x < 1e-8 {
            (f64::from(mass) * (1. - i)) as f32
        } else {
            mass.min((-(i + (1. - i) * (-x).exp()).ln() / f64::from(cf)) as f32)
        }
    };
    let ridge_after = remaining(*ridge, mfo);
    let rill_after = remaining(*rill, rmfo);
    *buried += w * (*ridge - ridge_after) + (1. - w) * (*rill - rill_after);
    *ridge = ridge_after;
    *rill = rill_after;
}
}

#[derive(Default)]
struct TilledLayer {
    consolidated: f32,
    tilled: f32,
    age: f32,
    rainfall_gain: f32,
}

impl TilledLayer {
    fn new(layer: &Layer, tilled: f32, age: f32) -> Self {
        let mut state = Self {
            consolidated: layer.density,
            tilled,
            age,
            rainfall_gain: 0.,
        };
        state.set_tilled(tilled, layer.clay);
        state
    }

    fn set_tilled(&mut self, tilled: f32, clay: f32) {
        self.tilled = tilled;
        self.rainfall_gain = (1650. - 2900. * clay + 3000. * clay.powi(2) - 0.92 * tilled).max(0.);
    }

    fn density(&self, rain: f32) -> f32 {
        let rain_change = self.rainfall_gain * (rain / (0.01 + rain));
        let gap = self.consolidated - (self.tilled + self.rainfall_gain);
        let time_change = gap * (1. - (-0.005 * self.age).exp());
        (self.tilled + rain_change + time_change).min(self.consolidated)
    }
}

pub(super) struct SoilState {
    layers: [TilledLayer; 2],
    rainfall: f32,
    decay: f32,
    pub disturbance_days: f32,
    initial_ridge: f32,
    pub ridge_height: f32,
    pub initial_roughness: f32,
    pub roughness: f32,
}

impl SoilState {
    pub(super) fn new(layers: &mut [Layer], ini: &InitialCroplandData) -> Self {
        let empty = Layer::default();
        let top = layers.first().unwrap_or(&empty);
        let tilled = if ini.base_line[0] > 0. {
            ini.base_line[0] as f32 * 1000.
        } else {
            top.density
        };
        let age = ini.base_line[2] as f32;
        let rainfall = ini.residue_line[0] as f32 / 1000.;
        let rough = (ini.residue_line[3] as f32).max(0.006);
        let decay = (63. + 62.7 * (top.organic * 50.).ln() + 1570. * top.clay
            - 0.25 * (top.clay * 100.).powi(2))
        .max(30.);
        let state = Self {
            layers: std::array::from_fn(|i| {
                layers
                    .get(i)
                    .map_or_else(Default::default, |l| TilledLayer::new(l, tilled, age))
            }),
            rainfall,
            decay: -(1. / decay).powf(0.6),
            disturbance_days: age,
            initial_ridge: (ini.residue_line[1] as f32).max(0.006),
            ridge_height: (ini.residue_line[1] as f32).max(0.006),
            initial_roughness: rough,
            roughness: rough,
        };
        for (layer, till) in layers.iter_mut().zip(&state.layers) {
            layer.density = till.density(rainfall);
        }
        state
    }

    pub(super) fn advance<'a>(
        &mut self,
        layers: &mut [Layer],
        operations: impl Iterator<Item = (&'a SurfaceOperation, &'a OperationCroplandData)> + Clone,
        buried_total: f32,
        ridge_sequence: bool,
    ) {
        let operations = operations.filter(|(event, _)| event.tildep > 0.);
        if self.rainfall > 0.01 && !operations.clone().any(|(_, op)| op.effect_line[6] > 0.) {
            self.disturbance_days += 1.;
        }
        for till in &mut self.layers {
            till.age += 1.;
        }
        // Multiple implements can run on the same day. Apply them in file
        // order and advance consolidation time just once for that day.
        for (event, op) in operations {
            let disturbed = op.effect_line[5] as f32;
            if op.effect_line[6] > 0. {
                self.disturbance_days *= 1. - disturbed;
            }
            self.initial_ridge = self.initial_ridge.max(op.effect_line[0] as f32).max(0.006);
            let n = if event.typtil == 2 || op.effect_line[6] <= 0. {
                1
            } else {
                2
            };
            self.initial_roughness = (op.effect_line[4] as f32 * disturbed
                + self.roughness * (1. - disturbed))
                .max(0.006);
            self.roughness = self.initial_roughness;
            for (layer, till) in layers.iter_mut().zip(&mut self.layers).take(n) {
                if op.effect_line[6] > 0. {
                    till.age = 0.;
                }
                let loosened =
                    layer.density - (layer.density - 0.667 * till.consolidated) * disturbed;
                layer.density = loosened.max(500.).min(till.consolidated);
                till.set_tilled(layer.density, layer.clay);
            }
            self.rainfall = 0.;
        }
        for (layer, till) in layers.iter_mut().zip(&self.layers) {
            if layer.density < till.consolidated {
                layer.consolidate(till.density(self.rainfall));
                let cbr = (1. - 0.5 * buried_total).max(0.3);
                let exponent = self.decay * cbr * (self.rainfall * 1000.).powf(0.6);
                let factor = if exponent > -10. { exponent.exp() } else { 0. };
                // Forest SOIL floors the decayed height only. The initial
                // height and random roughness retain their own histories.
                let floor = if ridge_sequence { 0.10 } else { 0.006 };
                self.ridge_height = (self.initial_ridge * factor).max(floor);
                self.roughness = (self.initial_roughness * factor).max(0.006);
            }
        }
    }

    pub(super) fn end_day(&mut self, precipitation_m: f32, mean_temp: f32, sprinkler_m: f32) {
        if mean_temp > 0. {
            self.rainfall += precipitation_m;
        }
        self.rainfall += sprinkler_m;
    }
}

control_tests! {
mod tests {
    use super::*;

    #[test]
    fn residue_incorporation_preserves_zero_and_resolves_small_intensities() {
        let cf = 5.2_f32;
        for (ridge0, rill0) in [(1.4_f32, 0.23_f32), (0.23, 1.4)] {
            for mfo in [0., 0.0001, 0.25, 1.] {
                for rmfo in [0., 0.0001, 0.25, 1.] {
                    let (mut ridge, mut rill, mut buried) = (ridge0, rill0, 1e-5);
                    mix(&mut ridge, &mut rill, &mut buried, cf, mfo, rmfo, 0.75);
                    let oracle = |mass: f32, intensity: f32| {
                        let initial_cover = -(-f64::from(cf) * f64::from(mass)).exp_m1();
                        let cover = initial_cover * (1. - f64::from(intensity));
                        (-(-cover).ln_1p() / f64::from(cf)) as f32
                    };
                    let er = oracle(ridge0, mfo);
                    let el = oracle(rill0, rmfo);
                    assert!((ridge - er).abs() < 2e-7 && (rill - el).abs() < 2e-7);
                    assert!(
                        (buried - (1e-5 + 0.75 * (ridge0 - er) + 0.25 * (rill0 - el))).abs() < 2e-7
                    );
                    if mfo == 0. && rmfo == 0. {
                        assert_eq!((ridge, rill, buried), (ridge0, rill0, 1e-5));
                    }
                }
            }
        }
    }

    #[test]
    fn ridge_height_and_spacing_thresholds_follow_input() {
        assert!(establishes_ridge(0.10, 0.90));
        assert!(!establishes_ridge(0.099, 0.90));
        assert!(!establishes_ridge(0.12, 0.6));
        assert!(!establishes_ridge(0.12, 1.4));
    }

    fn corn_initial_conditions(density: f64) -> InitialCroplandData {
        InitialCroplandData {
            base_line: [density, 0., 200., 92., 0., 0.9],
            iresd: 1,
            imngmt: 1,
            residue_line: [500.12601, 0.02, 0.9, 0.02, 0.],
            rtyp: 1,
            thaw_line: [0., 0., 0.1, 0.2, 0.0254],
            terminal_line: [0.50003, 0.19997],
            understory_line: None,
        }
    }

    #[test]
    fn hoytville_consolidation_keeps_the_stored_air_correction() {
        use crate::continuous::soil::Column;
        use openwepp_input_contract::parsers::soil::parse_soil;

        // Archive 1605, first SOIL and INFPAR updates on 2014/001.
        let input = parse_soil(
            "2006.2
Hoytville
1 1
'HOYTVILLE' 'CL' 3 .23 .75 4814249.00 .005238 4.17 4.45
228.6 31.7 32.7 4.50 21.0 4.0
1320.8 21.1 47.5 1.50 19.0 5.7
1350 22.8 42.5 .50 17.0 6.2
1 1 0.01
",
            Default::default(),
        )
        .unwrap();
        let mut column = Column::new(&input, 0, false).unwrap();
        let layers = &mut column.layers;
        let mut state = SoilState::new(layers, &corn_initial_conditions(1.1));
        state.advance(layers, std::iter::empty(), 0., false);
        for layer in &layers[..2] {
            assert_eq!(layer.density, 1200.53894);
            assert_eq!(layer.por, 0.520744979);
        }
    }

    fn cultivation_fixture() -> (
        super::super::soil::Column,
        SoilState,
        SurfaceOperation,
        OperationCroplandData,
    ) {
        use crate::continuous::soil::Column;
        use openwepp_input_contract::parsers::soil::{SoilParserOptions, parse_soil};
        // P962 surface horizon and management operands. SOIL and INFPAR
        // trace targets come from the full 2008/115-116 hillslope run.
        let profile = parse_soil(
            "9002
P962 surface
1 0
0 'agriculture crops' 'silt loam' 0 0
'Naff' 'SIL' 1 0.16 0.75 4951400 0.0094 3.5
200 1.2 9.72 10 0.282 0.129 11 20 3 17.3 0 0.09081 0.4667 0.003284 1.529 38.26 0.1386 0.2417
1 10000 0.01
",
            SoilParserOptions::default(),
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, false).unwrap();
        let ini = corn_initial_conditions(1.2);
        let state = SoilState::new(&mut column.layers, &ini);
        let op = OperationCroplandData {
            mfo1: 0.6,
            mfo2: 0.35,
            numof: 0,
            pcode: 4,
            cltpos: None,
            effect_line: vec![0.025, 0.3, 0.6, 0.35, 0.015, 1., 0.05],
            extension_lines: vec![],
        };
        let event = SurfaceOperation {
            mdate: 115,
            op_ref: 1,
            tildep: 0.102,
            typtil: 2,
        };
        (column, state, event, op)
    }

    #[test]
    fn ridge_floor_survives_rain_and_later_implements_but_not_a_new_sequence() {
        let (mut column, mut state, event, ordinary) = cultivation_fixture();
        let mut ridge = ordinary.clone();
        ridge.effect_line[0] = 0.12;
        ridge.effect_line[1] = 0.90;
        state.advance(
            &mut column.layers,
            std::iter::once((&event, &ridge)),
            0.,
            true,
        );
        assert_eq!(state.ridge_height, 0.12);
        state.end_day(0.05, 10., 0.);
        state.advance(&mut column.layers, std::iter::empty(), 0., true);
        assert_eq!(state.ridge_height, 0.10);
        assert!(state.roughness < 0.015);
        state.advance(
            &mut column.layers,
            std::iter::once((&event, &ordinary)),
            0.,
            true,
        );
        assert_eq!(state.ridge_height, 0.12);
        state.end_day(0.05, 10., 0.);
        state.advance(&mut column.layers, std::iter::empty(), 0., true);
        assert_eq!(state.ridge_height, 0.10);
        state.advance(&mut column.layers, std::iter::empty(), 0., false);
        assert!(state.ridge_height < 0.10);
    }

    #[test]
    fn p962_first_cultivation_changes_only_the_secondary_tillage_layer() {
        let (mut column, mut state, event, op) = cultivation_fixture();
        state.advance(
            &mut column.layers,
            std::iter::once((&event, &op)),
            0.758150,
            false,
        );
        assert!((column.layers[0].density - 800.4).abs() < 1e-4);
        assert!((column.layers[0].por - 0.662410).abs() < 1e-6);
        assert_eq!(column.layers[1].density, 1200.);
        assert_eq!(state.ridge_height, 0.025);
        assert_eq!(state.roughness, 0.015);
        assert_eq!(state.disturbance_days, 0.);
        state.advance(&mut column.layers, std::iter::empty(), 0.758150, false);
        assert!((column.layers[0].density - 800.131).abs() < 0.001);
        assert_eq!(state.ridge_height, 0.025);

        // Two implements on one date: the second mixes its roughness with
        // the surface left by the first. Undisturbed subsoil ages one day.
        let mut second = op.clone();
        second.effect_line[4] = 0.025;
        second.effect_line[5] = 0.5;
        let age = state.layers[1].age;
        state.advance(
            &mut column.layers,
            [(&event, &op), (&event, &second)].into_iter(),
            0.758150,
            false,
        );
        assert_eq!(state.initial_roughness, state.roughness);
        assert!((state.roughness - 0.020).abs() < 1e-7);
        assert_eq!(state.layers[1].age, age + 1.);
    }

    #[test]
    fn pullman_burial_weights_ridge_and_rill_losses_once() {
        // Forest DECOMP, Pullman soiln year 3 day 100, first cohort, kg/m².
        let flat = 0.25322142;
        let initial = 0.19343303;
        let (mut ridge, mut rill, mut buried) = (flat, flat, initial);
        let weight = 0.85;
        mix(
            &mut ridge,
            &mut rill,
            &mut buried,
            5.22794,
            0.35,
            0.55,
            weight,
        );

        assert!((ridge - 0.123991854).abs() < 1e-7);
        assert!((rill - 0.07667419).abs() < 1e-7);
        assert!((buried - 0.32976025).abs() < 1e-7);
        let remaining = weight * ridge + (1. - weight) * rill;
        assert!((flat + initial - remaining - buried).abs() < 1e-7);
    }

    #[test]
    fn p962_cultivator_and_postharvest_chisel() {
        // DECOMP at the pre-operation and subsequent COVCAL entry, 2008.
        for (flat, sub, stand, intensity, expected) in [
            (
                0.942547,
                0.188267,
                9.9e-6,
                0.35,
                (0.372670, 0.758150, 3.47988e-6),
            ),
            (
                0.944454,
                1e-5,
                0.105751,
                0.30,
                (0.432288, 0.568872, 0.0490549),
            ),
        ] {
            let mut standing = stand;
            let mut buried = sub;
            let flattened = flatten(&mut standing, intensity);
            let mut ridge = flat + flattened;
            let mut rill = ridge;
            mix(
                &mut ridge,
                &mut rill,
                &mut buried,
                2.3,
                intensity,
                intensity,
                0.9746,
            );
            assert!((standing - expected.2).abs() < 1e-6);
            assert!((ridge - expected.0).abs() < 1e-6);
            assert!((buried - expected.1).abs() < 1e-6);
            assert!((flat + sub + stand - (ridge + buried + standing)).abs() < 1e-6);
        }
    }
}
}

//! Forest b96bfced INPUT, SCON, INFPAR, PURK/PERC and WATBAL and WATBAL_HOURLY.
use super::portable::{atan, log, log10, pow, sin};
use openwepp_input_contract::parsers::soil::{DisturbedPolicy, SoilDatver, SoilProfile};
use std::error::Error;

fn percolation_exponent(fc: f32, ul: f32) -> f32 {
    -2.655 / log10(fc / ul)
}

#[derive(Clone, Default)]
pub struct Layer {
    pub dz: f32,
    pub wp: f32,
    pub theta_fc: f32,
    pub por: f32,
    pub cpm: f32,
    pub ul: f32,
    pub fc: f32,
    pub st: Depth,
    pub ice: Depth,
    pub sand: f32,
    pub organic: f32,
    pub rock: f32,
    pub density: f32,
    pub dry_density: f32,
    pub clay: f32,
    pub ks: f32,
    pub frost_k: f32,
    pub frost_mean_k: f32,
    pub(super) lateral_k: f32,
    pub(super) coca: f32,
    pub(super) threshold: f32,
    pub(super) hk: f32,
    pub(super) rock_porosity: bool,
}

impl Layer {
    // Only for non-water consumers of the published layer.
    pub(super) fn report(&self) -> crate::continuous::soil::Layer {
        crate::continuous::soil::Layer {
            dz: self.dz,
            wp: self.wp,
            theta_fc: self.theta_fc,
            por: self.por,
            cpm: self.cpm,
            ul: self.ul,
            fc: self.fc,
            st: self.st as f32,
            ice: self.ice as f32,
            sand: self.sand,
            organic: self.organic,
            rock: self.rock,
            density: self.density,
            dry_density: self.dry_density,
            clay: self.clay,
            ks: self.ks,
            frost_k: self.frost_k,
            frost_mean_k: self.frost_mean_k,
            lateral_k: self.lateral_k,
            coca: self.coca,
            threshold: self.threshold,
            hk: self.hk,
            rock_porosity: self.rock_porosity,
        }
    }

    // INFPAR computes the depth fractions before weighting each porosity.
    pub(super) fn tillage_porosity(a: &Self, b: &Self) -> f32 {
        let depth = a.dz + b.dz;
        a.por * (a.dz / depth) + b.por * (b.dz / depth)
    }

    pub(super) fn consolidate(&mut self, density: f32) {
        // SOIL uses SCON's stored COCA. Inverting a rounded porosity loses it.
        self.density = density;
        self.por = (2650. - density) / 2650. * self.coca;
    }
}

use super::{DISTRIBUTED, Depth, Flow, d6};
pub struct Column {
    pub(super) flows: Option<Vec<Flow>>,
    pub layers: Vec<Layer>,
    bottom: BottomBoundary,
    footer_anisotropy: Option<f32>,
    count_disconnected_wet_layers: bool,
    floor: Option<f32>,
    cover_ks: Option<CoverKs>,
}

#[derive(Clone, Copy)]
struct CoverKs {
    measured: [f32; 2],
    forest: bool,
    upper: f32,
    lower: f32,
}

impl CoverKs {
    // Forest INFPAR, V9005. The second .99 follows the saturation cap.
    fn effective(self, base: f32, cover: f32, saturation: f32, fc: f32, wp: f32) -> f32 {
        let scl = if self.forest { 0.3 } else { 0.1 };
        let interpolate = |k: f32| {
            let slope = (self.upper - k) / (1. - scl);
            self.upper - slope + slope * cover.max(0.3)
        };
        let psi = (log(1500.) - log(33.)) / (log(fc) - log(wp));
        let lambda = 1. / psi;
        (interpolate(base * 3.6e6) * pow(saturation * 0.99, 2. * lambda + 3.))
            .max(interpolate(self.lower))
            / 3.6e6
    }
}
enum BottomBoundary {
    Legacy { bed_k: Option<f32> },
    WithThickness { depth: f32, bed_k: Option<f32> },
}

impl BottomBoundary {
    fn conductivity(&self, layer: &Layer, hourly: bool) -> f32 {
        // PERC uses the arithmetic SSC from FRSOIL at the base.
        // Without a restrictive layer, the lower side has the same SSC.
        let soil = layer.frost_mean_k;
        let (bed_k, thickness) = match *self {
            Self::Legacy { bed_k } => (bed_k, None),
            Self::WithThickness { depth, bed_k } => (bed_k, hourly.then_some(depth)),
        };
        let bed = bed_k.unwrap_or(soil);
        if bed <= 0. || soil <= 0. {
            return 0.;
        }
        if let Some(depth) = thickness {
            (layer.dz + depth) / (layer.dz / soil + depth / bed)
        } else {
            soil * 2. / (soil + bed) * bed
        }
    }
}

// SCON derives these properties from the texture of each remapped layer.
fn texture_density(sand: f32, clay: f32, om: f32, solcon: f32) -> f32 {
    ((1.5138 + 0.25 * sand - 13. * sand * om - 6.000001 * clay * om - 0.48 * clay * solcon) * 1000.)
        .clamp(1000., 1800.)
}

fn texture_limits(sand: f32, clay: f32, om: f32, solcon: f32, bd: f32) -> (f32, f32) {
    let dry = 0.00217 + 0.383 * clay - 0.5 * clay.powi(2) * sand.powi(2)
        + 0.265 * clay * solcon.powi(2)
        + (-0.06 * clay.powi(2) + 0.108 * clay) * (bd / 1000.).powi(2);
    (0.2391 - 0.19 * sand + 2.1 * om + 0.72 * dry, dry)
}

fn texture_conductivity(surface: bool, sand: f32, clay: f32, cec: f32, bd: f32, avke: f32) -> f32 {
    let mm_h = if !surface {
        let low = 1.15 + 0.445 * sand;
        let high = 1.50 + 0.500 * sand;
        let bt2 = ((0.112 * low).ln() - (8. * high).ln()) / (low - high);
        let bt1 = (0.0112 * low).ln() - bt2 * low;
        let ssl = 0.1 + 0.0009 * bd / (0.001 * bd + (bt1 + bt2 * 0.001 * bd).exp());
        let nonclay = 100. - clay * 100.;
        (12.7 * nonclay * ssl / (nonclay + (11.45 - 0.097 * nonclay).exp())).max(0.000000108)
    } else if avke > 0. {
        avke
    } else if clay > 0.4 {
        (0.0066 * (244. / (clay * 100.)).exp()).max(0.2)
    } else {
        let sand_term = 0.0086 * (sand * 100.).powf(1.8);
        if cec > 1. {
            (-0.265 + sand_term + 11.46 * cec.powf(-0.75)).max(0.2)
        } else {
            (11.195 + sand_term).max(0.2)
        }
    };
    mm_h / 3.6e6
}

impl Column {
    // SOIL snapshots the limiting conductivity for GRNA before WINTER.
    pub(super) fn storm_percolation(&self, frozen: bool) -> f32 {
        self.layers
            .iter()
            .map(|l| if frozen { l.frost_k } else { l.ks })
            .fold(f32::INFINITY, f32::min)
    }

    #[allow(dead_code)]
    pub fn new(profile: &SoilProfile, index: usize, hourly: bool) -> Result<Self, Box<dyn Error>> {
        Self::build(profile, index, false, hourly, None)
    }
    control_only! {
    pub(super) fn channel(profile: &SoilProfile, index: usize) -> Result<Self, Box<dyn Error>> {
        Self::build(profile, index, true, true,None)
    }
    }
    #[allow(dead_code)]
    pub(super) fn build(
        profile: &SoilProfile,
        index: usize,
        channel: bool,
        hourly: bool,
        surface: Option<&crate::soil_input::Surface>,
    ) -> Result<Self, Box<dyn Error>> {
        Self::build_with_options(profile, index, channel, hourly, surface, false)
    }

    pub(super) fn build_with_options(
        profile: &SoilProfile,
        index: usize,
        channel: bool,
        hourly: bool,
        surface: Option<&crate::soil_input::Surface>,
        rock_fragment_porosity: bool,
    ) -> Result<Self, Box<dyn Error>> {
        let soil = profile.ofes.get(index).ok_or("missing OFE soil")?;
        if surface.is_some_and(|f| f.mineral == 0.) {
            return Ok(Self {
                flows: None,
                layers: Vec::new(),
                bottom: BottomBoundary::WithThickness {
                    depth: 0.,
                    bed_k: Some(0.),
                },
                footer_anisotropy: None,
                count_disconnected_wet_layers: false,
                floor: None,
                cover_ks: None,
            });
        }
        let derived = profile.datver == SoilDatver::V2006_2;
        let legacy_footer = matches!(profile.datver, SoilDatver::V2006_2 | SoilDatver::V7777);
        if legacy_footer && channel {
            return Err("Legacy restrictive-layer replay requires a cropland hillslope".into());
        }
        let floor = match &soil.policy {
            Some(DisturbedPolicy::V9003 {
                ksatadj,
                lkeff_mm_h,
                ..
            }) => ksatadj.then_some(*lkeff_mm_h as f32),
            // V9002 uses the V9003 saturation curve with no lower limit.
            Some(DisturbedPolicy::V9002 { ksatadj, .. }) => ksatadj.then_some(0.),
            Some(DisturbedPolicy::V9005 { .. }) => None,
            None if legacy_footer || profile.datver == SoilDatver::V7778 => None,
            _ => return Err("unsupported conductivity policy".into()),
        };
        // INFPAR adjusts cropland Ks before either water balance runs.
        // The saturation-dependent correction would have to follow it.
        if profile.ksflag && !channel && floor.is_some() {
            return Err(
                "combined internal and saturation conductivity adjustments are unsupported".into(),
            );
        }
        let horizons = &soil.layers;
        if profile.datver == SoilDatver::V7777
            && horizons.iter().any(|h| {
                h.bulk_density_g_cm3.unwrap_or(0.) <= 0.
                    || h.ksat_mm_h.unwrap_or(0.) <= 0.00000010801
                    || h.fc_measured.unwrap_or(0.) <= 0.
                    || h.wp_measured.unwrap_or(0.) <= 0.
            })
        {
            return Err("V7777 replay requires measured hydraulic properties".into());
        }
        // Standard INPUT extends the final horizon and rounds down to whole cells.
        // D6 uses the supplied bottom, including any fraction of the last 200 mm.
        let mut depths: Vec<f32> = horizons.iter().map(|h| h.depth_mm as f32).collect();
        let bottom_mm = horizons.last().ok_or("empty soil")?.depth_mm.min(1800.);
        if !DISTRIBUTED {
            let sum = depths.iter().sum::<f32>();
            *depths.last_mut().unwrap() += (200. - sum).max(0.) + 200.;
        }
        for depth in &mut depths {
            *depth = depth.min(1800.) * 0.001;
        }
        let cells = if DISTRIBUTED {
            (bottom_mm / 200.).ceil() as usize
        } else {
            (depths.last().unwrap() * 1000.).round() as usize / 200
        };
        let remainder_mm = bottom_mm % 200.;
        let mut thicknesses: Vec<f32> = depths
            .iter()
            .enumerate()
            .map(|(i, &z)| if i == 0 { z } else { z - depths[i - 1] })
            .collect();
        let mut conductivities = horizons
            .iter()
            .map(|h| {
                if derived {
                    return Ok(0.);
                }
                h.ksat_mm_h.ok_or("missing conductivity").map(|v| {
                    if surface.is_some() && v == 0. {
                        0.
                    } else {
                        (v as f32).max(0.000000108) / 3.6e6
                    }
                })
            })
            .collect::<Result<Vec<_>, _>>()?;
        let mut layers = Vec::new();
        let mut boundaries = vec![0_f32; cells + 1];
        for i in 1..=cells {
            boundaries[i] = boundaries[i - 1] + 0.2;
        }
        // INPUT loop 100 uses SLAYTH as left by the final iteration of loop 90.
        let last_width = if cells > 1 {
            boundaries[cells] - boundaries[cells - 1]
        } else {
            0.2
        };
        let mut saturation = soil.sat.min(if hourly { 1. } else { 0.95 }) as f32;
        let mut horizon_index = 0;
        for cell in 0..cells {
            let cell_top = boundaries[cell];
            let cell_bottom = boundaries[cell + 1];
            let tail = DISTRIBUTED && remainder_mm > 0. && cell + 1 == cells;
            let input_width = if tail {
                (remainder_mm * 0.001) as f32
            } else if cell + 1 == cells {
                last_width
            } else {
                0.2
            };
            // The historical full-grid width cannot be replaced globally by
            // the remainder. Normalize each partial cell by its own length.
            let k_width = if tail { input_width } else { last_width };
            let mut left = input_width;
            let mut v = [0f32; 8];
            let mut inverse_conductivity = 0.;
            let mut lateral_conductivity = 0.;
            while left > 0. && horizon_index < horizons.len() {
                let h = &horizons[horizon_index];
                let thickness = if tail {
                    let top = (cell * 200) as f64;
                    let prev = if horizon_index == 0 {
                        0.
                    } else {
                        horizons[horizon_index - 1].depth_mm
                    };
                    ((h.depth_mm.min(bottom_mm) - prev.max(top)).max(0.) * 0.001) as f32
                } else {
                    thicknesses[horizon_index].min(left)
                };
                let weight = thickness / input_width;
                // INPUT mutates the conductivity of each horizon intersecting
                // the first 0.2 m, including its remainder in the next cell.
                if cell == 0 {
                    conductivities[horizon_index] = conductivities[0];
                }
                let ks = conductivities[horizon_index];
                let (density, field_capacity, wilting_point) = if derived {
                    (0., 0., 0.)
                } else {
                    let density = h.bulk_density_g_cm3.ok_or("missing density")? as f32;
                    (
                        density.clamp(0.8, 2.) * 1000.,
                        h.fc_measured.ok_or("missing field capacity")? as f32,
                        h.wp_measured.ok_or("missing wilting point")? as f32,
                    )
                };
                let props = [
                    h.sand_pct as f32 / 100.,
                    h.clay_pct as f32 / 100.,
                    (h.orgmat_pct as f32).min(10.) / 100.,
                    h.cec_meq_100g as f32,
                    density,
                    (h.rock_frag_pct as f32).min(85.) / 100.,
                    field_capacity,
                    wilting_point,
                ];
                for (sum, value) in v.iter_mut().zip(props) {
                    *sum += weight * value;
                }
                if !derived {
                    inverse_conductivity += thickness / ks;
                    if !legacy_footer {
                        // INPUT accumulates UI_SSH from measured horizon anisotropy.
                        lateral_conductivity +=
                            thickness * ks * h.anisotropy_ratio.ok_or("missing anisotropy")? as f32;
                    }
                }
                // Compare measured endpoints before rounding to REAL metres.
                // The standard 1 mm tolerance can consume a genuine thin tail.
                if DISTRIBUTED {
                    let end_mm = bottom_mm.min(((cell + 1) * 200) as f64);
                    if h.depth_mm > end_mm {
                        thicknesses[horizon_index] -= thickness;
                        break;
                    }
                    horizon_index += 1;
                    if h.depth_mm == end_mm {
                        break;
                    }
                    if !tail {
                        left -= thickness;
                    }
                } else if thicknesses[horizon_index] <= left {
                    left -= thickness;
                    horizon_index += 1;
                    if left.abs() <= 0.001 {
                        break;
                    }
                } else {
                    thicknesses[horizon_index] -= thickness;
                    if thicknesses[horizon_index].abs() <= 0.001 {
                        horizon_index += 1;
                    }
                    break;
                }
            }
            let [sand, clay, om, cec, bd, rock, raw_fc, raw_wp] = v;
            let dz = if tail {
                if cell == 0 {
                    input_width / 2.
                } else {
                    input_width
                }
            } else if cell == 0 {
                0.1
            } else {
                cell_bottom - cell_top
            };
            let solcon = if clay <= 0. {
                0.15
            } else {
                ((cec - om * (142. + 170. * dz)) / (100. * clay)).clamp(0.15, 0.65)
            };
            let bd = if derived {
                texture_density(sand, clay, om, solcon)
            } else {
                bd
            };
            let (raw_fc, raw_wp) = if derived {
                texture_limits(sand, clay, om, solcon, bd)
            } else {
                (raw_fc, raw_wp)
            };
            let ks = if derived {
                texture_conductivity(cell == 0, sand, clay, cec, bd, soil.avke as f32)
            } else {
                k_width / inverse_conductivity
            };
            let oca = 3.8 + 1.9 * clay * clay - 3.365 * sand
                + 12.6 * solcon * clay
                + 100. * om * (sand / 2.).powi(2);
            // SCON stores COCA in REAL. Both WATBAL paths subtract this
            // rounded value from one when computing the drainage threshold.
            let coca = 1. - oca / 100.;
            let por = (2650. - bd) / 2650. * coca;
            let cpm = 1. - rock * bd / (rock * bd + 2650. * (1. - rock));
            let pore_scale = if rock_fragment_porosity { cpm } else { 1. };
            let storage_por = por * pore_scale;
            let mut wp = raw_wp * cpm;
            let mut theta_fc = raw_fc * cpm;
            if derived {
                let al = 10f32.ln();
                let slope = ((raw_wp.ln() / al - raw_fc.ln() / al)
                    / (15300f32.ln() / al - 333.3f32.ln() / al))
                    .abs();
                let mut near_saturation =
                    10f32.powf(slope * (15300f32.ln() / al - 1.) + raw_wp.ln() / al) * cpm;
                if near_saturation >= storage_por {
                    near_saturation = storage_por * 0.95;
                }
                if theta_fc >= near_saturation {
                    let available = theta_fc - wp;
                    theta_fc = near_saturation * 0.99;
                    wp = (theta_fc - available).max(0.01);
                    theta_fc = theta_fc.max(0.01);
                }
            }
            if theta_fc / storage_por > 0.83 {
                let limit = storage_por * 0.83;
                wp /= theta_fc / limit;
                theta_fc = limit;
            }
            let wp = wp.max(0.01);
            let theta_fc = theta_fc.max(0.01);
            let ul = (storage_por - wp) * dz;
            let fc = (theta_fc - wp) * dz;
            // SCON can floor both limits at 0.01 in very rocky horizons.
            // WATBAL and WATBAL_HOURLY set HK to zero at that boundary.
            let floored = wp == 0.01 && theta_fc == wp && raw_fc > raw_wp;
            if !((fc > 0. || floored) && ul > fc) {
                return Err("invalid soil water limits".into());
            }
            // SCON carries the OFE saturation index into the next layer.
            // See also openWEPP ce22bcd, 00_wb11_projection.rs.
            saturation = saturation.max(wp / (por * cpm));
            let available = ((saturation * por * cpm - wp) * dz).min(ul);
            let layer = Layer {
                dz,
                wp,
                theta_fc,
                por,
                cpm,
                ul,
                fc,
                st: if DISTRIBUTED {
                    available.max(0.) as Depth
                } else if available < super::TRACE_STOCK_M {
                    0.
                } else {
                    available as Depth
                },
                ice: 0.,
                sand,
                clay,
                ks,
                frost_k: ks,
                frost_mean_k: ks,
                organic: om,
                rock,
                density: bd,
                // SCON BDDRY at wilting point, independent of later tillage.
                dry_density: bd.max(
                    1000.
                        * (-0.024
                            + 0.001003 * bd
                            + 1.55 * clay * solcon
                            + clay.powi(2) * solcon.powi(2)
                            - 1.1 * solcon.powi(2) * clay
                            - 1.4 * om),
                ),
                lateral_k: lateral_conductivity / k_width,
                coca,
                threshold: fc + (1. - coca) * dz * pore_scale,
                hk: if floored {
                    0.
                } else {
                    percolation_exponent(fc, ul)
                },
                rock_porosity: rock_fragment_porosity,
            };
            if cell == 0 {
                layers.push(layer.clone());
            }
            layers.push(layer);
        }
        if layers.len() < 2 {
            return Err("shallow soil profile".into());
        }
        let bed = surface
            .map_or(&profile.restrictive_layer, |s| &s.bottom)
            .as_ref()
            .filter(|b| b.slflag);
        let bed_k = bed.map(|b| b.kslast_mm_h as f32 / 3.6e6);
        let bottom = if legacy_footer {
            BottomBoundary::Legacy { bed_k }
        } else {
            BottomBoundary::WithThickness {
                depth: bed.map_or(0.01, |b| (b.ui_bdrkth_mm as f32 / 1000.).clamp(0.01, 100.)),
                bed_k,
            }
        };
        let cover_ks = match soil.policy {
            Some(DisturbedPolicy::V9005 {
                ksatadj: true,
                burn_code,
                uksat_mm_h,
                lkeff_mm_h,
                ..
            }) => Some(CoverKs {
                measured: [layers[0].ks, layers[1].ks],
                forest: (300..400).contains(&burn_code),
                upper: uksat_mm_h as f32,
                lower: lkeff_mm_h as f32,
            }),
            _ => None,
        };
        Ok(Self {
            cover_ks,
            flows: None,
            layers,
            bottom,
            count_disconnected_wet_layers: profile.datver == SoilDatver::V2006_2,
            // INPUT 2006.2 and 7777 store anisotropy in the second footer field.
            footer_anisotropy: legacy_footer.then(|| {
                bed.map_or(1., |b| {
                    if b.ui_bdrkth_mm < 0. {
                        25.
                    } else {
                        b.ui_bdrkth_mm as f32
                    }
                })
            }),
            floor,
        })
    }
    control_only! {
    pub fn hydraulic(&self) -> (f32, f32) {
        let (ks, sm, _) = self.infiltration_parameters();
        (ks, sm)
    }
    }
    control_only! {
    pub fn infiltration_parameters(&self) -> (f32, f32, f32) {
        self.parameters(None, false, false)
    }
    }

    pub(super) fn cover_adjusted(&self) -> bool {
        self.cover_ks.is_some()
    }

    pub(super) fn daily_parameters(
        &mut self,
        cover: f32,
        rap: bool,
        frozen: bool,
    ) -> (f32, f32, f32) {
        let result = self.parameters(Some(cover), rap, frozen);
        if self.cover_adjusted() {
            for layer in &mut self.layers[..2] {
                layer.ks = result.0;
                if !frozen {
                    layer.frost_k = result.0;
                }
            }
        }
        result
    }

    fn parameters(&self, cover: Option<f32>, rap: bool, frozen: bool) -> (f32, f32, f32) {
        let a = &self.layers[0];
        let b = &self.layers[1];
        let por = Layer::tillage_porosity(a, b);
        let clay = a.clay;
        let sand = a.sand;
        let sf = (0.01
            * (6.531 - 7.33 * por
                + 15.8 * clay.powi(2)
                + 3.81 * por.powi(2)
                + sand * (3.4 * clay - 4.98 * por)
                + por.powi(2) * (16.1 * sand.powi(2) + 16. * clay.powi(2))
                - 14. * sand.powi(2) * clay
                - por * (34.8 * clay.powi(2) + 8. * sand.powi(2)))
            .exp())
        .min(0.5);
        let adjusted = self.cover_ks.zip(cover);
        let average = |x: f32, y: f32| {
            if adjusted.is_some() || rap {
                x * (a.dz / (a.dz + b.dz)) + y * (b.dz / (a.dz + b.dz))
            } else {
                x
            }
        };
        let wp = average(a.wp, b.wp);
        let limit = por * average(a.cpm, b.cpm);
        let mut sat = (a.st + b.st) as f32 / (a.dz + b.dz) + wp;
        if sat > por {
            sat = por * 0.98;
        }
        if sat >= limit {
            sat = limit * 0.99;
        }
        let mut ks = a.ks;
        if rap || adjusted.is_some() {
            // SOIL restores the measured SSC each day before INFPAR feeds
            // effective K back to the first two layers for percolation.
            let [ka, kb] = if frozen && a.frost_k > 0. && b.frost_k > 0. {
                [a.frost_k, b.frost_k]
            } else {
                self.cover_ks.map_or([a.ks, b.ks], |k| k.measured)
            };
            ks = (a.dz + b.dz) / (a.dz / ka + b.dz / kb);
            if let Some((policy, cover)) = adjusted {
                ks = policy.effective(ks, cover, sat / limit, average(a.theta_fc, b.theta_fc), wp);
            }
        } else {
            for l in &self.layers {
                if l.st < 0.95 * (l.ul as Depth - l.ice) {
                    break;
                }
                ks = ks.min(l.ks);
            }
        }
        if let Some(lower) = self.floor {
            let lambda = (a.theta_fc.ln() - a.wp.ln()) / (1500f32.ln() - 33f32.ln());
            ks = ((ks * 3.6e6) * (sat / limit).powf(2. * lambda + 3.)).max(lower) / 3.6e6;
        }
        (ks, (limit - sat) * sf, limit - sat)
    }
    // FRZW (ice) is relative to the dry point of frozen soil. Adding
    // the full layer dry-point stock restores that offset at any depth.
    pub fn total(&self) -> Depth {
        self.layers
            .iter()
            .map(|l| l.st + l.ice + l.wp as Depth * l.dz as Depth)
            .sum()
    }
    // Forest db053dbdf watbal_hourly.for:529-567. Allocate in double
    // precision and round once when posting to the REAL layer stocks.
    // Only the first two cells form the tilled layer in this soil grid.
    fn withdraw_hourly(&mut self, demand: f64) -> Result<(), String> {
        let mut stock: Vec<_> = self.layers.iter().map(|l| f64::from(l.st)).collect();
        let available = stock.iter().map(|v| v.max(0.)).sum::<f64>();
        if demand > available {
            return Err(format!(
                "hourly water demand {demand} m exceeds available liquid {available} m"
            ));
        }
        if demand == available {
            stock.fill(0.);
        } else {
            let mut remaining = demand;
            let tilled = self.layers[0].dz + self.layers[1].dz;
            let top = demand * f64::from(self.layers[0].dz) / f64::from(tilled);
            // First give the surface cell its weighted share. Deeper
            // layers fund the remainder, then revisit unused surface water.
            let first = top.min(stock[0].max(0.));
            stock[0] -= first;
            remaining -= first;
            let (surface, below) = stock.split_at_mut(1);
            for donor in below.iter_mut().chain(surface) {
                let taken = remaining.min(donor.max(0.));
                *donor -= taken;
                remaining -= taken;
                if remaining == 0. {
                    break;
                }
            }
        }
        for (layer, value) in self.layers.iter_mut().zip(stock) {
            layer.st = value as Depth;
        }
        Ok(())
    }

    pub fn percolate(&mut self, input: Depth) -> Result<Depth, String> {
        self.percolate_with_bed(input, None)
    }
    pub(super) fn percolate_with_bed(
        &mut self,
        input: Depth,
        bed: Option<&mut crate::groundwater::ReachDay>,
    ) -> Result<Depth, String> {
        if !input.is_finite() {
            return Err(format!("nonfinite hourly water input {input} m"));
        }
        if input < 0. {
            self.withdraw_hourly(-f64::from(input))?;
        }
        self.transfer(input.max(0.), true, bed)
    }
    pub fn percolate_daily(&mut self, input: Depth) -> Depth {
        self.percolate_step(input.max(0.), false)
    }
    fn percolate_step(&mut self, input: Depth, hourly: bool) -> Depth {
        self.transfer(input, hourly, None)
            .expect("unbounded legacy bed")
    }
    fn transfer(
        &mut self,
        input: Depth,
        hourly: bool,
        mut bed: Option<&mut crate::groundwater::ReachDay>,
    ) -> Result<Depth, String> {
        // WATBAL and WATBAL_HOURLY allocate positive XFIN over the
        // two surface layers. Preserve the REAL product before division.
        let top = input * self.layers[0].dz as Depth
            / (self.layers[0].dz as Depth + self.layers[1].dz as Depth);
        self.layers[0].st += top;
        self.layers[1].st += input - top;
        let mut deep = 0.;
        for i in (0..self.layers.len()).rev() {
            let l = &self.layers[i];
            let vv = l.st - (l.fc as Depth - l.ice).max(0.);
            let bottom = i + 1 == self.layers.len();
            if vv <= 0. {
                if bottom && let Some(receiver) = bed.take() {
                    receiver.drain_hour(&mut (l.st as f32), 0.)?;
                }
                continue;
            }
            let sat = (l.st + l.ice) / l.ul as Depth;
            let fx = if sat >= 0.95
                || (hourly
                    && (bottom
                        || self.layers[i + 1].st + self.layers[i + 1].ice
                            >= 0.95 * self.layers[i + 1].ul as Depth))
            {
                1.
            } else {
                (f64::from(sat).powf(f64::from(l.hk)) as Depth).max(0.002)
            };
            let k = if bottom {
                self.bottom.conductivity(l, hourly) as Depth
            } else {
                l.frost_k as Depth
            };
            // Between layers, convert conductivity (m/s) to a step depth
            // before limiting it by the current liquid excess (m).
            // Keep Forest PURK/PERC's daily limit for bottom seepage.
            let sep = if hourly && !bottom {
                (3600. * fx * k).min(vv)
            } else {
                (86400. * fx * k).min(vv) / if hourly { 24. } else { 1. }
            };
            if bottom && let Some(receiver) = bed.take() {
                let mut remaining = l.st as f32;
                receiver.drain_hour(&mut remaining, sep as f32)?;
                deep = l.st - remaining as Depth;
                self.layers[i].st = remaining as Depth;
                // The stock change already includes the accepted debit.
                // Preserve all rejected water, including trace quantities.
                continue;
            }
            if let Some(log) = &mut self.flows
                && sep > 0.
            {
                log.push(Flow::Down(i, f64::from(sep)));
            }
            self.layers[i].st -= sep;
            if !DISTRIBUTED && self.layers[i].st < super::TRACE_STOCK_M as Depth {
                self.layers[i].st = 0.;
            }
            if bottom {
                deep = sep;
            } else {
                self.layers[i + 1].st += sep;
            }
        }
        Ok(deep)
    }
    // Forest 86924d1f WATBAL and WATBAL_HOURLY call DRAIN after redistribution.
    fn withdraw_tile(&mut self, pipe: Option<&super::tile::Pipe>, hours: Depth) -> Depth {
        let Some(pipe) = pipe else { return 0. };
        let mut bottom = 0.;
        let mut profile: Vec<_> = self
            .layers
            .iter()
            .map(|l| {
                bottom += l.dz as Depth;
                super::tile::Layer {
                    bottom,
                    thickness: l.dz as Depth,
                    storage: l.st,
                    ice: l.ice,
                    field_capacity: l.fc as Depth,
                    coca: l.coca as Depth,
                    conductivity: l.frost_mean_k as Depth,
                }
            })
            .collect();
        let result = super::tile::drain(&mut profile, pipe, hours);
        for (i, depth) in result.donors {
            self.layers[i].st = profile[i].storage;
            if let Some(log) = &mut self.flows {
                log.push(Flow::Tile(i, f64::from(depth)));
            }
        }
        result.depth
    }
    // WATBAL counts every wet layer for 2006, only contiguous surface
    // layers for >=7777. The conductivity mean includes every wet layer.
    pub fn drain_daily(
        &mut self,
        input: Depth,
        slope: f32,
        length: f32,
        pipe: Option<&super::tile::Pipe>,
    ) -> (Depth, Depth, Depth) {
        self.redistribute_excess(input, None, None);
        let tile = self.withdraw_tile(pipe, 24.);
        let wet = |l: &Layer| l.st >= (l.threshold as Depth - l.ice).max(0.);
        let depth: Depth = if self.count_disconnected_wet_layers {
            self.layers
                .iter()
                .filter(|l| wet(l))
                .map(|l| l.dz as Depth)
                .sum()
        } else {
            self.layers
                .iter()
                .take_while(|l| wet(l))
                .map(|l| l.dz as Depth)
                .sum()
        };
        let mut lateral = 0.;
        if depth > 0. {
            let mut thickness = 0.;
            let mut transmissivity = 0.;
            for l in self.layers.iter().filter(|l| wet(l)) {
                thickness += l.dz as Depth;
                let sat = if l.ul as Depth > l.ice {
                    l.st / (l.ul as Depth - l.ice)
                } else {
                    1.
                };
                let fx = if sat < 0.95 {
                    (f64::from(sat).powf(f64::from(l.hk)) as Depth).max(0.002)
                } else {
                    1.
                };
                let k = if self.footer_anisotropy.is_some() {
                    l.frost_mean_k as Depth
                } else {
                    l.ks as Depth
                };
                transmissivity += k * fx * l.dz as Depth;
            }
            let requested = depth
                * self.footer_anisotropy.unwrap_or(1.) as Depth
                * (86400. * (transmissivity / thickness))
                * sin(atan(slope)) as Depth
                / length as Depth;
            let mut remaining = requested;
            for (i, l) in self.layers.iter_mut().enumerate() {
                let available = (l.st - (l.threshold as Depth - l.ice).max(0.)).max(0.);
                let draw = available.min(remaining);
                if let Some(log) = &mut self.flows
                    && draw > 0.
                {
                    log.push(Flow::Lateral(i, f64::from(draw)));
                }
                l.st -= draw;
                remaining -= draw;
            }
            lateral = requested - remaining;
        }
        let l = &mut self.layers[0];
        let excess = (l.st - (l.ul as Depth - l.ice).max(0.)).max(0.);
        l.st -= excess;
        (lateral, excess, tile)
    }
    fn has_lateral_drainage_support(&self, i: usize) -> bool {
        self.layers
            .get(i + 1)
            .is_none_or(|below| below.st / below.ul as Depth >= 1.)
    }

    // WATBAL and WATBAL_HOURLY test the daily FIN, even for an
    // hourly step. Without external water, melting ice alone does
    // not force liquid up from the subsurface layers.
    fn redistribute_excess(
        &mut self,
        input: Depth,
        opening: Option<&d6::Layers>,
        mut carry: Option<&mut d6::Layers>,
    ) {
        for i in (1..self.layers.len()).rev() {
            let layer = &mut self.layers[i];
            let pore = (layer.ul as Depth - layer.ice).max(0.);
            let limit = if input > 1e-6 {
                pore
            } else if let Some(start) = opening {
                // No new D6 inflow may enlarge dry-hour excess under ice.
                pore.max(start[i] as Depth).min(layer.ul as Depth)
            } else {
                layer.ul as Depth
            };
            if layer.st <= limit {
                continue;
            }
            let excess = layer.st - limit;
            layer.st = limit;
            if let Some(log) = &mut self.flows {
                log.push(Flow::Up(i, f64::from(excess)));
            }
            let upper = &mut self.layers[i - 1].st;
            let before = *upper;
            *upper += excess;
            if let Some(errors) = carry.as_deref_mut() {
                // TwoSum residual, with the sign used by the next D6 update.
                let added = *upper - before;
                errors[i - 1] -= f64::from((before - (*upper - added)) + (excess - added));
            }
        }
    }

    pub(super) fn drainage_batch(
        &mut self,
        input: f64,
        area: f64,
        slope: f32,
        length: f32,
    ) -> d6::Batch {
        // Conductivities are in m/s. The D6 clock uses hours.
        let angle = f64::from(atan(slope));
        let sin_i = f64::from(sin(atan(slope)));
        let cos_i = angle.cos();
        let len = f64::from(length);
        let geom = 3600. * sin_i / len;
        let (free_bottom, bed_thick_m) = match self.bottom {
            BottomBoundary::Legacy { bed_k } => (bed_k.is_none(), 0.01),
            BottomBoundary::WithThickness { depth, bed_k } => (bed_k.is_none(), f64::from(depth)),
        };
        let mut b = d6::Batch::new(self.layers.len(), area, self.flows.take());
        b.length = len;
        b.sin_i = sin_i;
        b.cos_i = cos_i;
        b.free_bottom = free_bottom;
        b.bed_thick_m = bed_thick_m.clamp(0.01, 100.0);
        for (i, l) in self.layers.iter().enumerate() {
            let dz = f64::from(l.dz);
            let ice = f64::from(l.ice);
            let guard = (f64::from(l.fc) - ice).max(0.);
            let limit = (f64::from(l.ul) - ice).max(0.);
            let span = f64::from(l.ul) - f64::from(l.fc);
            let ka = f64::from(l.frost_k);
            let scale = if l.ks > 0. { ka / f64::from(l.ks) } else { 0. };
            // 2006.2 and 7777 store one ratio in the footer instead of
            // per-horizon ratios. Apply it to the cell's vertical conductivity.
            let horizontal = self
                .footer_anisotropy
                .map_or(l.lateral_k, |ratio| ratio * l.ks);
            let kh_m_h = 3600. * f64::from(horizontal) * scale;
            let side = f64::from(horizontal) * scale * dz * geom;
            // Gravity drainage across the two adjacent half cells in series.
            let (v, kv) = if let Some(lower) = self.layers.get(i + 1) {
                let kb = f64::from(lower.frost_k);
                let below = f64::from(lower.dz);
                let k = if ka > 0. && kb > 0. {
                    3600. * (dz + below) / (dz / ka + below / kb)
                } else {
                    0.
                };
                (k, k / span)
            } else {
                (
                    3600. * f64::from(self.bottom.conductivity(l, true)),
                    1. / 24.,
                )
            };
            b.dz[i] = dz;
            b.span[i] = span;
            b.kh_m_h[i] = kh_m_h;
            b.state[i] = f64::from(l.st);
            b.rates[i] = d6::Rates {
                guard,
                limit,
                kv,
                kh: side / span,
                vertical: v,
                horizontal: side,
            };
        }
        b.set_input(input);
        b
    }

    // Within a day, only water stocks, source rates and the flow log
    // change between exchanges. Ice, layer thickness and conductivity
    // were fixed when the column was prepared.
    pub(super) fn reload_batch(&mut self, b: &mut d6::Batch, rate: f64) {
        b.reset_fluxes();
        for (i, l) in self.layers.iter().enumerate() {
            b.state[i] = f64::from(l.st);
            if b.state[i] == 0. {
                b.carry[i] = 0.;
            }
        }
        b.flows = self.flows.take();
        b.set_input(rate);
    }

    pub(super) fn settle_batch(&mut self, b: &mut d6::Batch) {
        for (l, st) in self.layers.iter_mut().zip(b.state) {
            l.st = st as Depth;
        }
        self.flows = b.flows.take();
    }

    /// Convert per-mineral-area depths to whole-OFE depths once.
    pub(super) fn close_footprint(
        &mut self,
        fin: Depth,
        b: &mut d6::Batch,
        pipe: Option<&super::tile::Pipe>,
        mineral: f64,
        area: f64,
        refined: bool,
    ) -> (Depth, Depth, Depth) {
        if mineral == 0. {
            return (0., (b.diverted / area) as Depth, 0.);
        }
        let share = mineral as Depth;
        self.redistribute_excess(
            fin / share,
            Some(&b.opening),
            refined.then_some(&mut b.carry),
        );
        let tile = self.withdraw_tile(pipe, 1.);
        (
            b.lateral() as Depth * share,
            self.surface_return() * share,
            tile * share,
        )
    }

    pub fn drain_hourly(
        &mut self,
        daily_fin: Depth,
        slope: f32,
        length: f32,
        pipe: Option<&super::tile::Pipe>,
    ) -> (Depth, Depth, Depth) {
        self.redistribute_excess(daily_fin, None, None);
        let mut transmissivity = 0.;
        let tile = self.withdraw_tile(pipe, 1.);
        let mut wet_depth = 0.;
        let mut conducting_depth = 0.;
        let mut drainable = 0.;
        for (i, l) in self.layers.iter().enumerate() {
            if !self.has_lateral_drainage_support(i) {
                continue;
            }
            let threshold = (l.threshold as Depth - l.ice).max(0.);
            if l.st >= threshold {
                wet_depth += l.dz as Depth;
                drainable += l.st - threshold;
            }
            if l.st >= l.threshold as Depth {
                conducting_depth += l.dz as Depth;
                transmissivity += l.lateral_k as Depth
                    * ((l.st - l.threshold as Depth) / (l.ul as Depth - l.threshold as Depth))
                        .min(1.)
                    * l.dz as Depth;
            }
        }
        let lateral = if conducting_depth > 0. {
            (wet_depth * (3600. * (transmissivity / conducting_depth)) * sin(atan(slope)) as Depth
                / length as Depth)
                .min(drainable)
        } else {
            0.
        };
        let mut left = lateral;
        // Top-down withdrawal leaves the supporting layer below each donor
        // at its pre-withdrawal stock when we test eligibility.
        for i in 0..self.layers.len() {
            if !self.has_lateral_drainage_support(i) {
                continue;
            }
            let l = &mut self.layers[i];
            let draw = (l.st - (l.threshold as Depth - l.ice).max(0.))
                .max(0.)
                .min(left);
            if let Some(log) = &mut self.flows
                && draw > 0.
            {
                log.push(Flow::Lateral(i, f64::from(draw)));
            }
            l.st -= draw;
            left -= draw;
        }
        (lateral - left, self.surface_return(), tile)
    }

    fn surface_return(&mut self) -> Depth {
        let l = &mut self.layers[0];
        // Surface return always uses the ice-adjusted limit.
        let limit = (l.ul as Depth - l.ice).max(0.);
        if l.st - limit > 1e-6 {
            let excess = l.st - limit;
            l.st = limit;
            excess
        } else {
            0.
        }
    }
}

// Forest INFPAR cropland crust reduction and IDAT rainfall energy.
pub(super) fn sealing(top: &Layer, cec: f32, kinetic_energy: f32, roughness: f32) -> f32 {
    let wetfront = (0.147 - 0.15 * top.sand.powi(2) - 0.0003 * top.clay * top.density).max(0.005);
    let sc = 0.736 + 0.19 * top.sand;
    let crust = (sc / (1. + (45.19 - 46.68 * sc) / (100. * wetfront))).max(0.20);
    let cke = (-0.0028 + 0.0113 * top.sand + 0.125 * top.clay / cec).clamp(0.0001, 0.01);
    let exponent = (-cke * kinetic_energy * (1. - roughness.min(0.04) / 0.04)).max(-25.);
    crust + (1. - crust) * exponent.exp()
}
pub(super) fn accumulate_rain_energy(total: &mut f32, shape: &[(f32, f32)]) {
    // IDAT pairs each rate with the interval ending at its timestamp.
    // CONTIN adds the completed storm to RKECUM once in REAL precision.
    let mut start = 0.;
    let mut storm = 0.;
    for &(end, rate) in shape {
        let hours = (end - start) / 3600.;
        start = end;
        let intensity = (rate * 3600.).min(0.0765);
        if hours > 0. && intensity > 0. {
            storm += ((3.812 + 0.3796 * intensity.ln()) * hours * intensity * 10000.).max(0.);
        }
    }
    *total += storm;
}

// Exercise the same layer exchange in standard and distributed precision.
#[test]
fn interior_percolation_limits_the_step_depth_by_liquid_excess() {
    use openwepp_input_contract::parsers::soil::parse_soil;
    let profile = parse_soil(
        "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n400 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
        Default::default(),
    )
    .unwrap();
    let mut c = Column::new(&profile, 0, true).unwrap();
    c.layers.truncate(2);
    c.layers[1].fc = 0.020;
    c.layers[1].ul = 0.044;
    // Forest PURK probe, 44 mm above wilting and 24 mm available.
    // At 2 mm/h the historical daily stock limit transfers only 1 mm.
    let mut check = |hourly: bool, k: f32, capacity: f32, fc: f32, ice: Depth, expected: Depth| {
        let donor = &mut c.layers[0];
        donor.ul = capacity;
        donor.st = capacity as Depth - ice;
        donor.ice = ice;
        donor.fc = fc;
        donor.frost_k = k;
        let before = donor.st;
        c.layers[1].st = 0.010;
        c.flows = Some(Vec::new());
        assert_eq!(c.percolate_step(0., hourly), 0.);
        let flows = c.flows.take().unwrap();
        let [Flow::Down(0, depth)] = flows[..] else {
            panic!("expected just the interior transfer");
        };
        assert_eq!(depth, f64::from(expected));
        assert_eq!(c.layers[0].st, before - expected);
        assert_eq!(c.layers[1].st, 0.010 + expected);
    };
    let k = 2.0_f32 / 3_600_000.;
    check(true, k, 0.044, 0.020, 0., 3600. * k as Depth);
    check(
        false,
        k,
        0.044,
        0.020,
        0.,
        0.044_f32 as Depth - 0.020_f32 as Depth,
    );

    // Binary fractions put the one-hour potential exactly at the excess
    // in both precisions. Ice occupies part of the field capacity.
    let k = 1.0_f32 / 131072.;
    let fc = 1.0_f32 / 64.;
    let excess = 3600. * k;
    for rate in [k.next_down(), k, k.next_up()] {
        let expected = if rate < k {
            3600. * rate as Depth
        } else {
            excess as Depth
        };
        check(true, rate, fc + excess, fc, 1. / 128., expected);
    }
}

control_tests! {
mod tests {
    use super::*;
    use openwepp_input_contract::parsers::soil as input;

    #[test]
    fn dry_profile_carries_the_saturation_floor_downward() {
        // Forest SCON, P2 barley V7778 at 5% input saturation. The
        // wilting fraction increases into cell 5 and drops at depth.
        let profile = input::parse_soil(
            "7778\nprobe\n1 1\n'Soil' 'SIL' 4 .16 .05 5282180 .015 3.5\n\
             200 1.2 32.4 10 .254 .096 14.2 14 2.5 12.5 0\n\
             410 1.2 32.4 1 .254 .096 14.2 14 2.5 12.5 0\n\
             1040 1.33 32.4 1 .252 .093 14.2 14 1.5 12.5 0\n\
             1600 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
            Default::default(),
        )
        .unwrap();
        let expected = [
            0.,
            0.,
            1.076_012_9e-5,
            0.,
            0.,
            0.,
            1.357_314_3e-3,
            1.696_634_7e-3,
            1.696_634_7e-3,
            1.696_639_1e-3,
        ];
        for hourly in [false, true] {
            let column = Column::new(&profile, 0, hourly).unwrap();
            assert_eq!(column.layers.len(), expected.len());
            for (layer, water) in column.layers.iter().zip(expected) {
                assert!((layer.st - water).abs() < 2e-8, "{} vs {water}", layer.st);
                assert!((0.0..=layer.ul).contains(&layer.st));
            }
            assert!((column.total() - 0.16596799).abs() < 1e-7);
        }
    }

    #[test]
    fn rap_conductivity_is_recomputed_from_measured_layers_even_without_cover_file() {
        let soil = "9005
probe
1 0
1 'forest' 300 'loam' 2 50 0.5
'Soil' 'L' 1 .3 .75 400000 .00003 1
1200 1.4 50 20 .3334 .1482 43 17.5 2 15 35.22 0.08081 0.3993 0.007739 1.427 19.53 0.1226 0.2386
1 10000 .01
";
        let profile = input::parse_soil(soil, Default::default()).unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        let ks = column.daily_parameters(0.999000072, true, false).0;
        assert!((ks - 1.38692476e-5).abs() < 2e-12);
        assert!(
            column.layers[..2]
                .iter()
                .all(|l| l.ks == ks && l.frost_k == ks)
        );
        for l in &mut column.layers[..2] {
            l.st = l.ul;
        }
        let capped = column.daily_parameters(0.2, false, false).0;
        assert_eq!(capped, column.daily_parameters(0.3, true, false).0);
        assert!(capped < ks);
        // At the forest cover floor Kfs is 50 mm/h. Check against
        // the independently evaluated saturation exponent in f64.
        let lambda = (0.3334_f64 / 0.1482).ln() / (1500_f64 / 33.).ln();
        let expected = 50. * 0.9801_f64.powf(2. * lambda + 3.) / 3.6e6;
        assert!((f64::from(capped) - expected).abs() < 5e-12);
    }

    fn frost_column() -> Column {
        let profile = input::parse_soil(
            "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n1600 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
            Default::default()).unwrap();
        Column::new(&profile, 0, true).unwrap()
    }

    // Characterize REAL PURK at the storage precision boundary. Keep
    // this control distinct from any wider distributed column.
    #[test]
    fn hourly_deep_flux_can_round_out_of_real_stock() {
        let mut c = frost_column();
        for l in &mut c.layers {
            l.st = l.fc;
        }
        let l = c.layers.last_mut().unwrap();
        l.st = 0.03125; // m, an exact binary fraction
        l.fc = l.st.next_down();
        let available = f64::from(l.st) - f64::from(l.fc);
        let before = super::super::audit::soil(&c);
        let deep = c.percolate(0.).unwrap();
        assert_eq!(deep, (available / 24.) as f32);
        assert!(deep > 0.);
        assert_eq!(before, super::super::audit::soil(&c));
        assert!(before - f64::from(deep) < before);
    }

    #[test]
    fn dry_saturated_return_meets_local_supply_across_signed_balance() {
        use super::super::{
            hourly::Timed,
            wave::{Arrival, Wave},
        };
        use crate::event::ponding::Plane;
        let mut donor = frost_column();
        for l in &mut donor.layers {
            l.st = l.ul;
        }
        donor.layers[0].st += 0.001;
        let before = super::super::audit::soil(&donor);
        let (lat, overflow, tile) = donor.drain_hourly(0., 0., 10., None);
        assert_eq!((lat, tile), (0., 0.));
        let lost = before - super::super::audit::soil(&donor);
        assert!(overflow > 0.);
        assert!((lost - f64::from(overflow)).abs() <= f64::from(f32::EPSILON) * before);
        let packet = Arrival {
            at_s: 3600.,
            direct_m3: 0.,
            return_m3: lost * 10.,
        };
        // Vary N about a prescribed outgoing depth, as in N+U-Q.
        // The signed diagnostic never funds entry on the distributed path.
        let q = 0.001_f32;
        for rain in [0., q.next_down(), q, q.next_up()] {
            for ks in [0., 1.] {
                let mut c = frost_column();
                for l in &mut c.layers {
                    l.st = 0.;
                }
                c.layers[0].ice = 0.001;
                let initial = super::super::audit::soil(&c);
                let p = Plane {
                    ks,
                    suction: 0.,
                    length: 10.,
                    alpha: 1.,
                    percolation: 0.,
                    depression: 0.,
                };
                let mut post = |_: usize, entry: f64| {
                    assert_eq!(c.percolate(entry as f32)?, 0.);
                    Ok(1.)
                };
                let (day, _, _, _) = Timed::coupled(
                    Wave::default(),
                    p,
                    1.,
                    super::super::hourly::Forcing::Rain(3600., &[(60., rain / 60.)]),
                    rain.into(),
                    10.,
                    Arrival::default(),
                    &[packet],
                    super::super::hourly::Recording::Sparse,
                    Some(&mut post),
                )
                .unwrap();
                assert_eq!(day.partition.soil[0], 0.);
                assert_eq!(day.partition.direct[0], 0.);
                let change = super::super::audit::soil(&c) - initial;
                let input = f64::from(rain) + lost;
                let discharged = day.partition.direct.iter().sum::<f64>();
                assert!(
                    (input - change - discharged - day.closing.mean().mobile_m).abs()
                        <= 4. * f64::from(f32::EPSILON) * input
                );
                if ks > 0. {
                    assert_eq!(discharged, 0.);
                } else {
                    assert_eq!(change, 0.);
                }
            }
        }
    }
    #[test]
    fn hourly_withdrawal_uses_only_available_liquid() {
        let mut c = frost_column();
        for l in &mut c.layers {
            l.st = 0.;
            l.ice = 0.;
        }
        c.layers[0].st = 0.0001;
        c.layers[1].st = 0.001;
        c.layers[0].ice = 0.001;
        assert_eq!(c.percolate(-0.0004).unwrap(), 0.);
        assert_eq!(c.layers[0].st, 0.);
        assert_eq!(c.layers[0].ice, 0.001);
        assert!((c.layers[1].st - 0.0007).abs() <= f32::EPSILON * 0.0007);
    }

    #[test]
    fn hourly_withdrawal_matches_forest_at_surface_exhaustion() {
        // Forest db053dbdf WATBAL_HOURLY with the H062 V7778 stocks.
        // Inputs divide the REAL demand in mm by 1000 before allocation.
        for (mm, expected_mm) in [
            (0.1_f32, [0.049999993, 0.95]),
            (0.2, [0., 0.90000004]),
            (0.4, [0., 0.70000005]),
            (1.1, [0., 5.0931703e-8]),
        ] {
            let mut c = frost_column();
            for l in &mut c.layers {
                l.st = 0.;
                l.ice = 0.;
            }
            c.layers[0].st = 0.0001;
            c.layers[1].st = 0.001;
            let stock = |c: &Column| c.layers.iter().map(|l| f64::from(l.st)).sum::<f64>();
            let opening = stock(&c);
            let demand = mm / 1000.;
            assert_eq!(c.percolate(-demand).unwrap(), 0.);
            let residual = opening - stock(&c) - f64::from(demand);
            assert!(residual.abs() <= f64::from(f32::EPSILON) * opening);
            assert_eq!(
                [c.layers[0].st * 1000., c.layers[1].st * 1000.],
                expected_mm
            );
            let left = stock(&c);
            for invalid in [-0.0012, f32::NAN, f32::INFINITY] {
                assert!(c.percolate(invalid).is_err());
                assert_eq!(stock(&c), left);
            }
        }
    }

    #[test]
    fn hourly_withdrawal_revisits_top_and_rejects_unfunded_without_mutation() {
        let mut c = frost_column();
        for l in &mut c.layers {
            l.st = 0.;
            l.ice = 0.;
        }
        c.layers[0].st = 0.001;
        assert_eq!(c.percolate(-0.0004).unwrap(), 0.);
        assert_eq!(c.layers[0].st, 0.001_f32 - 0.0004);
        c.layers[0].st = 0.0001;
        c.layers[1].st = 0.0001;
        c.layers[2].st = 0.001;
        assert_eq!(c.percolate(-0.0004).unwrap(), 0.);
        assert_eq!(c.layers[0].st, 0.);
        assert_eq!(c.layers[1].st, 0.);
        let available = c.layers[2].st;
        assert!((available - 0.0008).abs() <= f32::EPSILON * 0.0008);
        for demand in [available.next_up(), available.next_down(), available] {
            let mut probe = frost_column();
            probe.layers.clone_from(&c.layers);
            let result = probe.percolate(-demand);
            if demand > available {
                assert!(result.unwrap_err().contains("exceeds available liquid"));
                assert_eq!(probe.layers[2].st, available);
            } else {
                assert_eq!(result.unwrap(), 0.);
                assert_eq!(probe.layers[2].st, available - demand);
            }
        }
    }

    #[test]
    fn subsurface_return_uses_daily_fin_after_percolation() {
        // Full-depth initial frost, P2 day 13 hour 1 immediately after PURK.
        let mut c = frost_column();
        c.layers.truncate(2);
        for fin in [-0.001, 0., 1e-6, 2e-6] {
            c.flows = Some(vec![]);
            for (l, (st, ice)) in c
                .layers
                .iter_mut()
                .zip([(0.029043885, 0.002949501), (0.02214604, 0.021241732)])
            {
                l.ul = 0.042684175;
                l.st = st;
                l.ice = ice;
            }
            let start = c.total();
            let before = c.layers[0].st;
            let (lat, surface, tile) = c.drain_hourly(fin, 0., 135.9, None);
            assert_eq!((lat, surface, tile), (0., 0., 0.));
            let log = c.flows.as_ref().unwrap();
            if fin > 1e-6 {
                let room = c.layers[1].ul - c.layers[1].ice;
                assert_eq!(c.layers[1].st, room);
                assert!(
                    matches!(log.as_slice(), [Flow::Up(1, amount)] if *amount == f64::from(0.02214604 - room))
                );
                assert!(c.layers[0].st > before);
            } else {
                assert_eq!(c.layers[0].st, before);
                assert_eq!(c.layers[1].st, 0.02214604);
                assert!(log.is_empty());
            }
            assert!((start - c.total()).abs() < 1e-8);
        }
        // Ice beyond the nominal capacity cannot create negative liquid.
        c.layers[1].ice = 0.05;
        c.layers[1].st = 0.001;
        c.redistribute_excess(0.01,None,None);
        assert_eq!(c.layers[1].st, 0.);
        c.layers[0].ice = 0.05;
        let before = c.layers[0].st;
        let (_, returned, _) = c.drain_hourly(0., 0., 135.9, None);
        assert_eq!(returned, before);
        assert_eq!(c.layers[0].st, 0.);
    }

    #[test]
    fn p2_bottom_uses_current_frozen_mean_and_purk_clears_traces() {
        let mut c = frost_column();
        for l in &mut c.layers {
            l.st = 0.;
        }
        let bottom = c.layers.last_mut().unwrap();
        bottom.st = 0.02559464;
        bottom.ice = 0.026852634;
        bottom.frost_mean_k = 9.0008115e-7;
        // V7778 with a 10 m bed. Hour 1 of day 14 at full initial frost.
        let daily = (0..24).map(|_| c.percolate(0.).unwrap()).sum::<f32>() * 1000.;
        assert!((daily - 0.2447848).abs() < 5e-8, "{daily}");
        c.bottom = BottomBoundary::WithThickness {
            depth: 0.01,
            bed_k: None,
        };
        let bottom = c.layers.last_mut().unwrap();
        bottom.st = 2.5576222e-11;
        bottom.ice = bottom.fc;
        assert!((c.bottom.conductivity(bottom, true) - bottom.frost_mean_k).abs() < 1e-12);
        let seepage = c.percolate(0.).unwrap();
        assert_eq!(seepage, 2.5576222e-11 / 24.);
        assert_eq!(c.layers.last().unwrap().st, 0.);
    }

    #[test]
    fn p2_hourly_percolation_uses_forest_hk() {
        assert_eq!(percolation_exponent(0.031799998, 0.0765261), 6.961515);
    }

    #[test]
    fn p2_overlap_hour_six_matches_water_before_purk() {
        // Day 193. Both surface layers remain below field capacity.
        let profile = input::parse_soil(
            "2006.2\nprobe\n1 1\n'Soil' 'sandy loam' 1 .1 .75 400000 .00014 2 15\n400 65 10 5 15 25\n1 3 .01\n",
            Default::default()).unwrap();
        let mut c = Column::new(&profile, 0, true).unwrap();
        for l in &mut c.layers {
            l.st = 0.;
            l.fc = 0.015800001;
        }
        c.layers[0].st = 0.009124963;
        c.layers[1].st = 0.014446926;
        assert_eq!(c.percolate(0.0016024736).unwrap(), 0.);
        assert_eq!(c.layers[0].st, 0.0099262);
        assert_eq!(c.layers[1].st, 0.015248163);
    }

    #[test]
    fn daily_7777_requires_wet_surface_even_with_legacy_anisotropy() {
        let profile = input::parse_soil(
            "7777\nprobe\n1 1\n'Soil' 'SIL' 1 .1 .75 400000 .00014 2\n400 1.2 10 .30 .10 65 10 5 15 25\n1 10 .46\n",
            Default::default()).unwrap();
        let mut c = Column::new(&profile, 0, false).unwrap();
        for l in &mut c.layers {
            l.st = l.fc;
        }
        let b = c.layers.last_mut().unwrap();
        b.st = b.ul;
        let before = c.total();
        assert_eq!(c.drain_daily(0., 0.1, 10., None), (0., 0., 0.));
        assert_eq!(c.total(), before);
        c.layers[0].st = c.layers[0].ul;
        let before = c.total();
        let (lat, _, _) = c.drain_daily(0., 0.1, 10., None);
        assert!(lat > 0.);
        assert!((before - c.total() - lat).abs() < 1e-7);
    }

    #[test]
    fn daily_2006_counts_wet_layers_below_dry_surface() {
        let profile = input::parse_soil(
            "2006.2\nprobe\n1 1\n'Soil' 'sandy loam' 1 .1 .75 400000 .00014 2 15\n400 65 10 5 15 25\n1 3 .01\n",
            Default::default()).unwrap();
        let mut c = Column::new(&profile, 0, false).unwrap();
        for l in &mut c.layers {
            l.st = l.fc;
        }
        let b = c.layers.last_mut().unwrap();
        b.st = b.ul;
        b.frost_mean_k = 1e-6;
        let expected = b.dz * 3. * 86400. * 1e-6 * 0.01_f32.atan().sin() / 100.;
        let (lat, _, tile) = c.drain_daily(0., 0.01, 100., None);
        assert!((lat - expected).abs() < 1e-9);
        assert_eq!(tile, 0.);
    }

    #[test]
    fn tile_precedes_lateral_and_conserves_frozen_adjusted_supply() {
        let profile = input::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        let pipe = super::super::tile::Pipe {
            depth: 0.15,
            diameter: 0.05,
            spacing: 2.,
            capacity_per_day: 0.0024,
        };
        for hourly in [false, true] {
            let mut c = Column::new(&profile, 0, hourly).unwrap();
            c.flows = Some(vec![]);
            for l in &mut c.layers {
                l.coca = 1.;
                l.threshold = l.fc;
                l.st = l.ul;
                l.frost_mean_k = 1e-5;
                l.lateral_k = 1e-5;
            }
            // A frozen donor with no excess relative to unfrozen FC.
            c.layers[1].st = c.layers[1].fc;
            c.layers[1].ice = 0.00005;
            let start = c.total();
            let (lat, surface, tile) = if hourly {
                c.drain_hourly(0., 0.1, 100., Some(&pipe))
            } else {
                c.drain_daily(0., 0.1, 100., Some(&pipe))
            };
            assert_eq!(tile, pipe.capacity_per_day / if hourly { 24. } else { 1. });
            assert!(lat > 0.);
            assert!((start - c.total() - tile - lat - surface).abs() < 1e-7);
            let log = c.flows.unwrap();
            assert!(matches!(
                &log[..],
                [Flow::Tile(1, _), Flow::Tile(0, _), Flow::Lateral(..), ..]
            ));
            assert!((c.layers[1].st - (c.layers[1].fc - c.layers[1].ice)).abs() < 1e-9);
        }
    }

    #[test]
    fn rain_energy_tracks_each_interval_from_time_zero() {
        // Forest IDAT on the alfalfa replant, year 5 day 105. Each rate
        // applies up to its paired endpoint, including the long final tail.
        let shape = [
            (475.12582, 3.7884702e-6),
            (826.65424, 5.1204975e-6),
            (1278.4084, 3.9844676e-6),
            (1911.3882, 2.843693e-6),
            (2977.533, 1.688326e-6),
            (7848., 3.6957445e-7),
        ];
        let mut energy = 0.;
        accumulate_rain_energy(&mut energy, &shape);
        assert!((energy - 214.63895).abs() < 0.0001, "{energy}");
    }

    #[test]
    fn splitting_constant_rain_preserves_energy_and_antecedent_stock() {
        let rate = 0.01 / 3600.;
        let mut single = 50.;
        let mut split = single;
        accumulate_rain_energy(&mut single, &[(3600., rate)]);
        accumulate_rain_energy(&mut split, &[(900., rate), (3600., rate)]);
        assert!(single > 50.);
        assert_eq!(single, split);
    }

    #[test]
    fn profile_total_includes_shallow_ice_below_the_dry_point() {
        // OFE 1, year 3, day 360. Use Forest's ten layers and independent
        // fine-cell ice measurements, including negative top-layer FRZW.
        let profile = input::parse_soil(
            include_str!("../../docs/work-packages/20261212_alfalfa_frost/p2.sol"),
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                ..Default::default()
            },
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        let mut stock = include_str!("../../docs/work-packages/20261212_alfalfa_frost/stock.txt")
            .split_whitespace()
            .map(|v| v.parse::<f32>().unwrap());
        assert!(stock.next().unwrap() < 0.001);
        let mut expected = 0.0_f64;
        for layer in &mut column.layers {
            let [dz, wp, frozen, frzw, st, liquid, ice] =
                std::array::from_fn(|_| stock.next().unwrap());
            assert!((frzw + wp * frozen - ice).abs() < 1e-9);
            (layer.dz, layer.wp, layer.ice, layer.st) = (dz, wp, frzw, st);
            expected += f64::from(liquid) + f64::from(ice);
        }
        assert!(stock.next().is_none());
        assert!((f64::from(column.total()) - expected).abs() < 5e-8);
    }

    #[test]
    fn adjusted_measured_soils_use_their_own_daily_footer() {
        for (version, extra, ratio) in [("7777", "", Some(10.)), ("7778", "1", None)] {
            let text = format!(
                "{version}\nprobe\n1 1\n'Soil' 'SIL' 1 .1 .75 400000 .00014 2\n400 1.2 10 {extra} .30 .10 65 10 5 15 25\n1 10 .46\n"
            );
            let profile = input::parse_soil(&text, Default::default()).unwrap();
            let column = Column::new(&profile, 0, false).unwrap();
            assert_eq!(column.footer_anisotropy, ratio);
            assert!(column.hydraulic().0 > 0.);
        }
    }

    #[test]
    fn rocky_subsoil_at_the_dry_limit_drains_without_creating_water() {
        for hourly in [true, false] {
            let text = "7778\nprobe\n1 1\n'Soil' 'SIL' 2 .1 .75 400000 .00014 2\n200 1.2 10 1 .30 .10 65 10 5 15 25\n600 1.6 100 1 .036 .010 95 2 .5 2 85\n1 10 .46\n";
            let profile = input::parse_soil(text, Default::default()).unwrap();
            let mut column = Column::new(&profile, 0, hourly).unwrap();
            let layer = column.layers.last().unwrap();
            assert_eq!((layer.fc, layer.hk), (0., 0.));
            let before = column.total();
            let drained = column.percolate_step(0., hourly);
            assert!(drained > 0.);
            assert!((column.total() + drained - before).abs() < 1e-7);
            assert!(column.layers.iter().all(|l| l.st >= 0.));
        }
    }

    #[test]
    fn p113_dense_horizon_matches_native_storage_limits() {
        let profile = input::parse_soil(
            "7778\nAny comments:\n1 1\n'P113' 'SIL' 3 0.16 0.75 5227050 0.0136 3.5\n\
             200 1.15 32.4 1 0.273 0.118 14 15 4.5 17.5 0\n\
             990 1.15 32.4 1 0.273 0.118 14 15 4.5 17.5 0\n\
             1600 1.65 9.72 1 0.328 0.198 7 29.5 0.25 20 0\n1 10000 0.01\n",
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        let column = Column::new(&profile, 0, true).unwrap();
        assert_eq!(column.layers[0].theta_fc, 0.273);
        assert_eq!(column.layers[0].wp, 0.118);
        for layer in &column.layers[6..10] {
            assert!((layer.fc - 0.023301503).abs() < 1e-8);
            assert!((layer.ul - 0.035343133).abs() < 1e-8);
        }
    }

    #[test]
    fn grand_lake_texture_profile_matches_forest_storage_and_seepage() {
        let profile = input::parse_soil(
            "2006.2\nForest2006\n1 1\n'High sev fire-sandy loam' 'sandy loam' 1 .1 .75 400000 .00014 2 15\n400 65 10 5 15 25\n1 25 .00036\n",
            Default::default(),
        ).unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        let mut stores = [0.; 3];
        for layer in &column.layers {
            for (store, theta) in stores.iter_mut().zip([layer.por, layer.theta_fc, layer.wp]) {
                *store += theta * layer.dz * 1000.;
            }
        }
        for (actual, printed) in stores.into_iter().zip([320.02, 138.90, 33.08]) {
            assert!((actual - printed).abs() <= 0.00501, "{actual} vs {printed}");
        }
        assert!((column.percolate(0.).unwrap() * 24000. - 0.01727943).abs() < 1e-8);
    }

    #[test]
    fn legacy_hourly_bottom_uses_bed_conductivity_without_a_thickness() {
        for (version, layer) in [
            ("2006.2", "400 65 10 5 15 25"),
            ("7777", "400 1.2 10 .30 .10 65 10 5 15 25"),
        ] {
            for (enabled, ratio, bed) in
                [(1, 25., 0.00036), (1, -1., 36.), (1, 0., 0.), (0, 0., 0.)]
            {
                let data = format!(
                    "{version}\nprobe\n1 1\n'Soil' 'sandy loam' 1 .1 .75 400000 .00014 2 15\n{layer}\n{enabled} {ratio} {bed}\n"
                );
                let profile = input::parse_soil(&data, Default::default()).unwrap();
                let mut column = Column::new(&profile, 0, true).unwrap();
                let bottom = column.layers.last_mut().unwrap();
                bottom.st = bottom.ul;
                let k = bottom.ks as f64;
                let expected = if enabled == 0 {
                    k
                } else if bed == 0. {
                    0.
                } else {
                    2. / (1. / k + 3.6e6 / bed)
                };
                let expected = (expected * 86400.).min(f64::from(bottom.ul - bottom.fc)) / 24.;
                assert!((f64::from(column.percolate(0.).unwrap()) - expected).abs() < 1e-9);
            }
        }
    }

    #[test]
    fn p351_hourly_drainage_uses_the_stored_air_correction() {
        // Forest 77f6f327f, SCON and WATBAL_HOURLY, OFE 3. Isolate lateral
        // drainage with post-PURK stocks (m) from 165a596a. Hourly interior
        // percolation now differs from the native calculation.
        let profile = input::parse_soil(
            "7778\nKlickitat\n1 0\n'Klickitat' 'ST-L' 5 .16 .75 1000000 .0001 1\n\
             200 1.3 100 10 .4 .224 39.2 23.5 4.5 20 53.8\n\
             380 1.3 32.4 10 .4 .224 39.2 23.5 4.5 20 53.8\n\
             1040 1.3 32.4 1 .294 .168 33.5 30 1.75 17.5 70.55\n\
             1320 1.3 32.4 1 .23 .104 39.2 23.5 .25 12.5 74.35\n\
             1600 1.52 21.3038 1 .1958 .0815 66.8 7 7 11.3 55.5\n1 10000 .001\n",
            Default::default(),
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        let slope = 0.456735522_f32.tan();
        // 2020/001. Only the bottom layer can drain.
        let set_stocks = |column: &mut Column, stocks: [f32; 10]| {
            for (layer, stock) in column.layers.iter_mut().zip(stocks) {
                layer.st = stock;
            }
        };
        set_stocks(&mut column, [0.009413609, 0.009413609, 0.018268183, 0.017760327, 0.018028809, 0.018028809, 0.02088294, 0.024315884, 0.026823506, 0.027425649]);
        let (lat, returned, _) = column.drain_hourly(1.99388489e-2, slope, 65.56, None);
        assert_eq!(lat, 4.73422870e-6);
        assert_eq!(returned, 0.);
        assert_eq!(column.layers[9].threshold, 1.82759445e-2);

        // 2021/034. The second layer is just below saturation. The first
        // layer must keep its water while the second supplies lateral flow.
        set_stocks(&mut column, [0.022969514, 0.034334548, 0.06851693, 0.08072613, 0.081634104, 0.081636176, 0.08740723, 0.08318344, 0.07411773, 0.07618216]);
        let (lat, returned, _) = column.drain_hourly(6.13884768e-3, slope, 65.56, None);
        assert_eq!(lat, 1.33868004e-3);
        assert_eq!(returned, 0.);
        assert_eq!(column.layers[0].st, 0.0229695141);
        assert_eq!(column.layers[1].st, 0.0331187956);
    }

    #[test]
    fn mccall_bottom_donor_uses_the_forest_slope_factor() {
        // P27, year 1 day 1 hour 1. Only layer 10 has drainage support.
        // WATBAL_HOURLY sees these stocks after PURK, with no ice or input.
        let mut column = frost_column();
        column.layers.truncate(1);
        let donor = &mut column.layers[0];
        donor.st = 0.0263863392;
        donor.threshold = 0.0163754784;
        donor.ul = 0.0726791844;
        donor.dz = 0.200000048;
        donor.lateral_k = 1.66315003e-5;
        let (flow, surface, _) = column.drain_hourly(0., 0.367086828, 150.7, None);
        assert_eq!(flow, 4.86859153e-6);
        assert_eq!(column.layers[0].st, 0.0263814703);
        assert_eq!(surface, 0.);
    }

    #[test]
    fn p59_hourly_lateral_flow_uses_the_bottom_donor() {
        // OFE 1, 2000 day 11 hour 13, before the WATBAL_HOURLY debit.
        let profile = input::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        let stocks = [
            0.0121171102,
            0.0131035214,
            0.0213701539,
            0.0209639203,
            0.0210208688,
            0.0378451236,
        ];
        let limits = [
            0.0379507244,
            0.0379507244,
            0.0759371147,
            0.0759371147,
            0.0759371072,
            0.0759371072,
        ];
        let thresholds = [
            0.0129780192,
            0.0129780192,
            0.0258804355,
            0.0258804373,
            0.0258804336,
            0.0258804336,
        ];
        column.layers.resize(stocks.len(), column.layers[0].clone());
        for (i, layer) in column.layers.iter_mut().enumerate() {
            layer.st = stocks[i];
            layer.ice = 0.;
            layer.threshold = thresholds[i];
            layer.ul = limits[i];
            layer.dz = if i < 2 { 0.1 } else { 0.199999988 };
            layer.lateral_k = 1.07988062e-5;
        }
        let (flow, surface, _) = column.drain_hourly(0., 0.368033022_f32.tan(), 87.9000015, None);
        assert!((flow - 7.60670946e-6).abs() < 1e-10);
        assert_eq!(surface, 0.);
        for (layer, start) in column.layers[..5].iter().zip(stocks) {
            assert_eq!(layer.st, start);
        }
        assert!((stocks[5] - column.layers[5].st - flow).abs() < 3e-9);
    }

    #[test]
    fn hourly_lateral_flow_draws_from_frozen_adjusted_stock() {
        let profile = input::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        column.layers.truncate(2);
        for l in &mut column.layers {
            l.ul = 0.1;
            l.threshold = 0.05;
            l.lateral_k = 1e-6;
        }
        column.layers[0].st = 0.045;
        column.layers[0].ice = 0.01;
        column.layers[1].st = 0.1;
        // Both layers supply wet thickness. Only the lower one sets the
        // conductivity mean. WATBAL_HOURLY withdraws from the top one first.
        let expected = 0.2 * 3600. * 1e-6 / 2_f32.sqrt();
        let (lateral, surface, _) = column.drain_hourly(0., 1., 1., None);
        assert!((lateral - expected).abs() < 1e-9);
        assert!((column.layers[0].st - (0.045 - expected)).abs() < 1e-8);
        assert_eq!(column.layers[1].st, 0.1);
        assert_eq!(surface, 0.);
    }

    #[test]
    fn accumulated_profile_boundaries_match_p326() {
        let mut profile = input::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        profile.ofes[0].layers.last_mut().unwrap().depth_mm = 1800.;
        let column = Column::new(&profile, 0, false).unwrap();
        // DG and SSC from the original 1.8-m P326 profile. Both decks supply
        // 20 mm/h in the first horizon.
        assert_eq!(column.layers[3].dz, 0.200000018);
        assert_eq!(column.layers[9].dz, 0.200000048);
        assert_eq!(column.layers[0].ks, 5.55555698e-6);
    }

    #[test]
    fn daily_bottom_seepage_matches_p326_purk_entry() {
        // Measured in the dated Forest executable at PURK on 2020/001.
        let profile = input::parse_soil(
            include_str!("../../examples/delicate-game/p1.sol"),
            input::SoilParserOptions {
                mode: input::ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        let mut column = Column::new(&profile, 0, false).unwrap();
        column.bottom = BottomBoundary::WithThickness {
            bed_k: Some(0.01 / 3.6e6),
            depth: 0.01,
        };
        let bottom = column.layers.last_mut().unwrap();
        bottom.st = 0.0326283425;
        bottom.fc = 0.0299665108;
        bottom.ul = 0.0944454744;
        bottom.hk = 5.32549715;
        bottom.frost_mean_k = 2.49999994e-5;
        let initial = column.total();
        let seepage = column.percolate_daily(0.);
        assert!((seepage - 1.67115741e-6).abs() < 1e-11);
        assert!((column.total() + seepage - initial).abs() < 1e-7);
    }
}
}

pub(super) fn stock(c: &Column) -> f64 {
    c.layers
        .iter()
        .map(|l| f64::from(l.st) + f64::from(l.ice) + f64::from(l.dz) * f64::from(l.wp))
        .sum()
}

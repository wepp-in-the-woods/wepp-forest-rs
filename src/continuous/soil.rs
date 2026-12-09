//! Forest b96bfced INPUT, SCON, INFPAR, PURK/PERC and WATBAL_HOURLY.
use openwepp_input_contract::parsers::soil::{DisturbedPolicy, SoilProfile};
use std::error::Error;
#[derive(Clone)]
pub struct Layer {
    pub dz: f32,
    pub wp: f32,
    pub theta_fc: f32,
    pub por: f32,
    pub cpm: f32,
    pub ul: f32,
    pub fc: f32,
    pub st: f32,
    pub ice: f32,
    pub sand: f32,
    pub organic: f32,
    pub rock: f32,
    pub density: f32,
    pub clay: f32,
    pub ks: f32,
    pub frost_k: f32,
    lateral_k: f32,
    threshold: f32,
    hk: f32,
}
pub struct Column {
    pub layers: Vec<Layer>,
    bed_depth: f32,
    bed_k: f32,
    floor: Option<f32>,
}
impl Column {
    pub fn new(profile: &SoilProfile, index: usize) -> Result<Self, Box<dyn Error>> {
        Self::build(profile, index, false)
    }
    pub(super) fn channel(profile: &SoilProfile) -> Result<Self, Box<dyn Error>> {
        Self::build(profile, 0, true)
    }
    fn build(profile: &SoilProfile, index: usize, channel: bool) -> Result<Self, Box<dyn Error>> {
        let soil = profile.ofes.get(index).ok_or("missing OFE soil")?;
        let floor = match &soil.policy {
            Some(DisturbedPolicy::V9003 {
                ksatadj,
                lkeff_mm_h,
                ..
            }) => ksatadj.then_some(*lkeff_mm_h as f32),
            Some(DisturbedPolicy::V9002 { ksatadj: false, .. }) => None,
            None if channel
                && profile.datver == openwepp_input_contract::parsers::soil::SoilDatver::V7778 =>
            {
                None
            }
            _ => return Err("unsupported conductivity policy".into()),
        };
        if profile.ksflag && !channel {
            return Err(
                "hourly hillslope driver supports fixed conductivity inputs (ksflag=0)".into(),
            );
        }
        let horizons = &soil.layers;
        let last = horizons.last().ok_or("empty soil")?;
        let depth = (last.depth_mm + 200.).min(1800.);
        let cells = depth.round() as usize / 200;
        let mut layers = Vec::new();
        for cell in 0..cells {
            let top = cell as f32 * 200.;
            let mut prev = 0.;
            let mut v = [0f32; 10];
            for (i, h) in horizons.iter().enumerate() {
                let bottom = if i + 1 == horizons.len() {
                    depth as f32
                } else {
                    h.depth_mm as f32
                };
                let weight = (bottom.min(top + 200.) - top.max(prev)).max(0.) / 200.;
                prev = bottom;
                let ks = if cell == 0 {
                    horizons[0].ksat_mm_h
                } else {
                    h.ksat_mm_h
                }
                .ok_or("missing conductivity")?
                .max(0.000000108)
                    / 3.6e6;
                let props = [
                    h.sand_pct / 100.,
                    h.clay_pct / 100.,
                    h.orgmat_pct.min(10.) / 100.,
                    h.cec_meq_100g,
                    h.bulk_density_g_cm3
                        .ok_or("missing density")?
                        .clamp(0.8, 2.)
                        * 1000.,
                    h.rock_frag_pct.min(85.) / 100.,
                    h.fc_measured.ok_or("missing field capacity")?,
                    h.wp_measured.ok_or("missing wilting point")?,
                    1. / ks,
                    ks * h.anisotropy_ratio.ok_or("missing anisotropy")?,
                ];
                for (sum, value) in v.iter_mut().zip(props) {
                    *sum += weight * value as f32;
                }
            }
            let [
                sand,
                clay,
                om,
                cec,
                bd,
                rock,
                raw_fc,
                raw_wp,
                inv_k,
                lateral_k,
            ] = v;
            let dz = if cell == 0 { 0.1 } else { 0.2 };
            let solcon = ((cec - om * (142. + 170. * dz)) / (100. * clay)).clamp(0.15, 0.65);
            let oca = 3.8 + 1.9 * clay * clay - 3.365 * sand
                + 12.6 * solcon * clay
                + 100. * om * (sand / 2.).powi(2);
            let por = (2650. - bd) / 2650. * (1. - oca / 100.);
            let cpm = 1. - rock * bd / (rock * bd + 2650. * (1. - rock));
            let wp = (raw_wp * cpm).max(0.01);
            let theta_fc = (raw_fc * cpm).max(0.01);
            let ul = (por - wp) * dz;
            let fc = (theta_fc - wp) * dz;
            if !(fc > 0. && ul > fc) {
                return Err("invalid soil water limits".into());
            }
            let layer = Layer {
                dz,
                wp,
                theta_fc,
                por,
                cpm,
                ul,
                fc,
                st: ((soil.sat as f32 * por * cpm - wp) * dz).max(0.),
                ice: 0.,
                sand,
                clay,
                ks: 1. / inv_k,
                frost_k: 1. / inv_k,
                organic: om,
                rock,
                density: bd,
                lateral_k,
                threshold: fc + oca / 100. * dz,
                hk: -2.655 / (fc / ul).log10(),
            };
            if cell == 0 {
                layers.push(layer.clone());
            }
            layers.push(layer);
        }
        if layers.len() < 2 {
            return Err("shallow soil profile".into());
        }
        let bed = profile.restrictive_layer.as_ref().filter(|b| b.slflag);
        let bed_k = bed.map_or(layers.last().unwrap().ks, |b| b.kslast_mm_h as f32 / 3.6e6);
        Ok(Self {
            layers,
            bed_k,
            bed_depth: bed.map_or(0.01, |b| (b.ui_bdrkth_mm as f32 / 1000.).clamp(0.01, 100.)),
            floor,
        })
    }
    pub fn hydraulic(&self) -> (f32, f32) {
        let a = &self.layers[0];
        let b = &self.layers[1];
        let por = a.por;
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
        let limit = por * a.cpm;
        let mut sat = (a.st + b.st) / (a.dz + b.dz) + a.wp;
        if sat > por {
            sat = por * 0.98;
        }
        if sat >= limit {
            sat = limit * 0.99;
        }
        let mut ks = a.ks;
        for l in &self.layers {
            if l.st < 0.95 * (l.ul - l.ice) {
                break;
            }
            ks = ks.min(l.ks);
        }
        if let Some(lower) = self.floor {
            let lambda = (a.theta_fc.ln() - a.wp.ln()) / (1500f32.ln() - 33f32.ln());
            ks = ((ks * 3.6e6) * (sat / limit).powf(2. * lambda + 3.)).max(lower) / 3.6e6;
        }
        (ks, (limit - sat) * sf)
    }
    pub fn total(&self) -> f32 {
        self.layers.iter().map(|l| l.st + l.ice + l.wp * l.dz).sum()
    }
    pub fn percolate(&mut self, input: f32) -> f32 {
        self.layers[0].st += input / 2.;
        self.layers[1].st += input - input / 2.;
        let mut deep = 0.;
        for i in (0..self.layers.len()).rev() {
            let l = &self.layers[i];
            let vv = l.st - (l.fc - l.ice).max(0.);
            if vv <= 0. {
                continue;
            }
            let bottom = i + 1 == self.layers.len();
            let sat = (l.st + l.ice) / l.ul;
            let fx = if bottom
                || sat >= 0.95
                || self.layers[i + 1].st + self.layers[i + 1].ice >= 0.95 * self.layers[i + 1].ul
            {
                1.
            } else {
                sat.powf(l.hk).max(0.002)
            };
            let k = if bottom {
                (l.dz + self.bed_depth) / (l.dz / l.ks + self.bed_depth / self.bed_k)
            } else {
                l.frost_k
            };
            let sep = (86400. * fx * k).min(vv) / 24.;
            self.layers[i].st -= sep;
            if bottom {
                deep = sep;
            } else {
                self.layers[i + 1].st += sep;
            }
        }
        deep
    }
    pub fn drain(&mut self, slope: f32, length: f32) -> (f32, f32) {
        for i in (1..self.layers.len()).rev() {
            let l = &mut self.layers[i];
            let excess = (l.st - l.ul + l.ice).max(0.);
            l.st -= excess;
            self.layers[i - 1].st += excess;
        }
        let mut transmissivity = 0.;
        let mut drainable = 0.;
        for (i, l) in self.layers.iter().enumerate() {
            if l.st >= l.threshold && self.layers.get(i + 1).is_none_or(|b| b.st >= b.ul) {
                transmissivity +=
                    l.lateral_k * ((l.st - l.threshold) / (l.ul - l.threshold)).min(1.) * l.dz;
                drainable += l.st - l.threshold;
            }
        }
        let lateral = (3600. * transmissivity * slope.atan().sin() / length).min(drainable);
        let mut left = lateral;
        for l in &mut self.layers {
            let draw = (l.st - l.threshold).max(0.).min(left);
            l.st -= draw;
            left -= draw;
        }
        let l = &mut self.layers[0];
        let surface = if l.st - l.ul + l.ice > 1e-6 {
            l.st - l.ul + l.ice
        } else {
            0.
        };
        l.st -= surface;
        (lateral - left, surface)
    }
}

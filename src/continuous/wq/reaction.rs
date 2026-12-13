//! Assembled SRC/computeSoilTemperature, compute{Nitrogen,Phosphorus}Uptake,
//! harvestKillOperation, fertilizerApplication, pesticideApplication,
//! computeNutrientMineralization, computeNitrogenVolatilization,
//! computePhosphorusMineralization, computeAtmosphericDeposition and computePesticide*.
use super::*;
use std::f64::consts::LN_2;

fn water(l: &Layer) -> f64 {
    (l.st + l.wp * l.dz).max(0.) as f64 * 1000.
}
fn fc(l: &Layer) -> f64 {
    (l.theta_fc * l.dz) as f64 * 1000.
}
fn response(rate: f64) -> f64 {
    -(-rate).exp_m1()
}
// SRC/harvestKillOperation and Forest ptgra.for. Grain composition is
// capped by plant inventory. Silage and cuttings remove a dry mass share.
fn harvest_nutrient(
    plant: &mut f64,
    operation: &str,
    yield_kg: f64,
    yield_fraction: f64,
    biomass: f64,
) -> f64 {
    let removal = if operation == "grain" {
        (yield_kg * yield_fraction).min(0.8 * *plant)
    } else {
        *plant * proportion(yield_kg, biomass)
    };
    take(plant, removal)
}
pub(super) fn proportion(amount: f64, total: f64) -> f64 {
    if total > 0. {
        (amount / total).clamp(0., 1.)
    } else {
        0.
    }
}
// Physical RTPART stocks are masses in disjoint bands, not a uniform
// concentration over the entire profile. Split each by layer overlap.
fn terminated_weights(dz: &[f64], depth: f64, stocks: [f32; 4]) -> Vec<f64> {
    let mut weights = vec![0.; dz.len()];
    let total = stocks[0] as f64;
    if total <= 0. {
        return weights;
    }
    let limit = depth.min(dz.iter().sum());
    let mut remaining = total;
    if limit <= 0. {
        weights[0] = 1.;
        return weights;
    }
    let mut upper = 0.;
    for (edge, stock) in [
        (0.15_f64, stocks[1]),
        (0.30, stocks[2]),
        (0.60, stocks[3]),
        (limit, stocks[0]),
    ] {
        let lower = edge.min(limit);
        let mass = if lower >= limit {
            remaining
        } else {
            (stock as f64).clamp(0., remaining)
        };
        let mut top = 0_f64;
        for (w, thickness) in weights.iter_mut().zip(dz) {
            let base = top + thickness;
            let overlap = (base.min(lower) - top.max(upper)).max(0.);
            *w += mass / total * overlap / (lower - upper);
            top = base;
        }
        remaining -= mass;
        if lower >= limit {
            break;
        }
        upper = lower;
    }
    weights
}
fn stress(stock: f64, demand: f64) -> f64 {
    let x = 200. * (stock / (demand + 0.0001) - 0.5);
    if demand <= 1e-6 || x >= 99. {
        1.
    } else if x <= 0. {
        0.
    } else {
        x / (x + (3.535 - 0.02597 * x).exp())
    }
}
fn concentration(curve: &[f64], heat: f64) -> f64 {
    let (start, mid, mut end) = (curve[0], curve[1], curve[2]);
    if mid - end < 0.0001 {
        end *= 0.75
    }
    let range = start - end;
    if range <= 1e-5 || mid <= end || mid >= start {
        return start + (curve[2] - start) * heat;
    }
    let logit = |x: f64, y: f64| (x / y - x).ln();
    let half = logit(0.5, (start - mid) / range);
    let full = logit(1., 1. - 1e-5 / range);
    let shape = half + 2. * (heat - 0.5) * (full - half);
    end + range * (1. - heat / (heat + shape.exp()))
}
fn uptake(s: &mut Species, layers: &[Layer], root: f64, shape: f64, target: f64) -> f64 {
    let depth = layers.iter().map(|l| l.dz as f64 * 1000.).sum::<f64>();
    let mut top = 0.;
    let mut taken = 0.;
    for (l, p) in layers.iter().zip(&mut s.soil) {
        let dz = l.dz as f64 * 1000.;
        let fraction = proportion(root - top, dz);
        top += dz;
        let cumulative = if shape == 0. {
            top / depth
        } else {
            response(shape * top / depth) / response(shape)
        };
        let request = (target * cumulative - taken).min(fraction * p.mobile);
        if water(l) > 0. {
            taken += take(&mut p.mobile, request)
        }
    }
    s.plant += taken;
    taken
}
fn fixation(heat: f64, layers: &[Layer], s: &Species, remaining: f64) -> f64 {
    let growth = ((heat - 0.15) / 0.15)
        .min((0.75 - heat) / 0.2)
        .clamp(0., 1.);
    let water = layers.iter().map(water).sum::<f64>() / (0.85 * layers.iter().map(fc).sum::<f64>());
    let nitrate = s.soil.iter().map(|p| p.mobile).sum::<f64>();
    let supply = ((300. - nitrate) / 200.).clamp(0., 1.);
    (remaining * growth * water.min(supply)).clamp(0., 6.)
}
fn intercept(lai: f64) -> f64 {
    // Abramowitz & Stegun 7.1.26 for the canopy erfc term.
    let x = 1.333 * lai - 2.;
    let t = 1. / (1. + 0.3275911 * x.abs());
    let erf = x.signum()
        * (1.
            - (((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t
                + 0.254829592)
                * t)
                * (-x * x).exp());
    ((0.99532 + erf) / 2.1).clamp(0., 1.)
}
impl State {
    pub(super) fn temperature(&mut self, layers: &[Layer], h: &Host, d: &Weather, annual: f64) {
        let density = layers
            .iter()
            .map(|l| l.dry_density as f64 / 1000.)
            .sum::<f64>()
            / layers.len() as f64;
        let max_depth = 1000. + 2500. * density / (density + 686. * (-5.63 * density).exp());
        let depth = layers.iter().map(|l| l.dz as f64 * 1000.).sum::<f64>();
        let scale = layers.iter().map(water).sum::<f64>() / ((0.356 - 0.144 * density) * depth);
        let damping = max_depth * (500. / max_depth).powf(((1. - scale) / (1. + scale)).powi(2));
        let cover = h.standing / (h.standing + (7.563 - 1.297e-4 * h.standing).exp());
        let bare = (d.tmax + d.tmin) / 2.
            + (d.tmax - d.tmin) * (d.rad * 0.04184 * (1. - self.albedo) - 14.) / 40.;
        let surface = bare.min(cover * self.temp[1] + (1. - cover) * bare);
        let mut top = 0.;
        for (t, l) in self.temp.iter_mut().zip(layers) {
            let dz = l.dz as f64 * 1000.;
            let x = (top + dz / 2.) / damping;
            *t = 0.8 * *t
                + 0.2 * (surface + (annual - surface) * x / (x + (-0.8669 - 2.0775 * x).exp()));
            top += dz;
        }
    }
    pub(super) fn crop(
        &mut self,
        day: &Daily,
        h: &Host,
        crop: &input::Crop,
        site: &Site,
        coupled: bool,
    ) {
        let params = &site.soil.parameters;
        if let Some(litter) = &mut self.litter {
            let top = &day.layers[0];
            let activity = coupled::conditions(
                self.temp[0],
                water(top),
                (top.ul + top.wp * top.dz) as f64 * 1000.,
            )
            .map_or(0., |(_, a)| a);
            litter.events(
                &h.events,
                activity,
                &mut self.species[0],
                &site.fractions,
                &mut self.residue,
                &mut self.carbon,
            );
        }
        for event in &h.events {
            for (k, s) in self.species[..2].iter_mut().enumerate() {
                if k == 0 && self.litter.is_some() {
                    continue;
                }
                match *event {
                    Residue::Decay(a, b) | Residue::Remove(a, b) => {
                        let request = s.surface * proportion((a - b) as f64, a as f64);
                        let mass = take(&mut s.surface, request);
                        if matches!(event, Residue::Decay(..)) {
                            s.soil[0].active += 0.2 * mass;
                            s.soil[0].mobile += 0.8 * mass;
                            s.flux.mineral += 0.8 * mass;
                        } else {
                            s.flux.removed += mass
                        }
                    }
                    Residue::Add(dry) => {
                        let mass = dry as f64 * 10000. * [0.0015, 0.0003][k];
                        s.surface += mass;
                        s.flux.added += mass;
                    }
                    Residue::Bury(a, b) => {
                        let mass = s.surface * proportion(b as f64, a as f64);
                        s.surface -= mass;
                        s.flux.burial += mass;
                        for (j, &frac) in site.fractions.iter().enumerate() {
                            s.soil[j].fresh += mass * frac;
                            if k == 0 {
                                let dry = b.max(0.) as f64 * 10000. * frac;
                                self.residue[j] += dry;
                                if let Some(c) = self.carbon.get_mut(j) {
                                    c.buried += coupled::RESIDUE_C * dry;
                                }
                            }
                        }
                    }
                }
            }
        }
        // The host cuts and grazes before growth. Subtract those sinks
        // before attributing any remaining decline to senescence.
        let after_grazing = (self.last_biomass - h.grazed).max(0.);
        let mut terminated = after_grazing > 0. && h.biomass == 0.;
        let yield_kg = day.harvest.map_or(0., |(_, _, v)| v as f64 * 10000.);
        if let Some((_, op, _)) = day.harvest {
            terminated = op != "cutting";
        }
        let mut weights = vec![0.; day.layers.len()];
        let mut root_mass = self.last_roots;
        if coupled {
            // A cut or loss of shoots alone does not transfer live roots.
            if let Some((depth, stocks)) = h.terminated_roots {
                terminated = true;
                root_mass = stocks[0] as f64 * 10000.;
                let dz = day.layers.iter().map(|l| l.dz as f64).collect::<Vec<_>>();
                weights = terminated_weights(&dz, depth as f64, stocks);
            } else {
                root_mass = 0.;
            }
        } else if terminated && self.last_depth > 0. {
            let mut remaining = self.last_depth;
            for (weight, l) in weights.iter_mut().zip(&day.layers) {
                let dz = remaining.min(l.dz as f64 * 1000.);
                *weight = dz / self.last_depth;
                remaining -= dz;
            }
            let total = weights.iter().sum::<f64>();
            for weight in &mut weights {
                *weight /= total;
            }
        } else {
            weights[0] = 1.;
        }
        let root_share = if coupled {
            proportion(root_mass, root_mass + (h.prior_shoot - yield_kg).max(0.))
        } else {
            proportion(root_mass, after_grazing - yield_kg)
        };
        if terminated && (coupled || self.last_depth > 0.) {
            for (j, weight) in weights.iter().enumerate() {
                let dry = root_mass * weight;
                self.residue[j] += dry;
                if let Some(c) = self.carbon.get_mut(j) {
                    c.roots += coupled::RESIDUE_C * dry;
                }
            }
        }
        for s in &mut self.species[2..] {
            s.flux.grazed = s.plant * proportion(h.grazed, h.prior_shoot);
            s.plant -= s.flux.grazed;
            s.flux.harvest = s.plant * proportion(yield_kg, h.prior_shoot);
            s.plant -= s.flux.harvest;
            if terminated {
                s.flux.returned = s.plant;
                s.soil[0].mobile += s.plant;
                s.plant = 0.;
            }
        }
        for (k, s) in self.species[..2].iter_mut().enumerate() {
            s.flux.grazed = s.plant * proportion(h.grazed, self.last_biomass);
            s.plant -= s.flux.grazed;
            if let Some((_, op, _)) = day.harvest {
                s.flux.harvest = harvest_nutrient(
                    &mut s.plant,
                    op,
                    yield_kg,
                    crop.yield_fraction[k],
                    self.last_biomass.max(h.prior_shoot),
                );
            }
            if terminated {
                let roots = s.plant * root_share;
                for (pool, weight) in s.soil.iter_mut().zip(&weights) {
                    pool.fresh += roots * weight;
                }
                s.surface += s.plant - roots;
                s.flux.returned = s.plant;
                s.plant = 0.;
                continue;
            }
            if day.harvest.is_none() && h.biomass < after_grazing {
                let shed = s.plant * proportion(after_grazing - h.biomass, after_grazing);
                s.plant -= shed;
                s.surface += shed;
                s.flux.returned = shed;
            }
            if h.biomass <= 0. {
                continue;
            }
            let demand = concentration(&crop.tissue[k], h.heat) * h.biomass;
            s.flux.demand = demand;
            let deficit = (demand - s.plant).max(0.);
            let shape = params.get(["ubn", "ubp"][k], 20.);
            s.flux.uptake = uptake(s, &day.layers, h.root_mm, shape, deficit * [1., 1.5][k]);
            if k == 0 && crop.legume && h.root_mm > 0. {
                s.flux.fixation = fixation(h.heat, &day.layers, s, deficit - s.flux.uptake);
                s.plant += s.flux.fixation;
            } else {
                s.stress = stress(s.plant, demand)
            }
        }
        if let Some(litter) = &mut self.litter {
            let n = &mut self.species[0];
            let shoots = if terminated {
                n.flux.returned - n.flux.returned * root_share
            } else {
                n.flux.returned
            };
            litter.return_shoots(h.returned_dry, shoots);
            n.surface = litter.n();
        }
        self.last_biomass = h.biomass;
        self.last_roots = h.roots;
        self.last_depth = h.root_mm;
    }
    pub(super) fn apply(&mut self, event: &Event, config: &Config, site: &Site, lai: f64) {
        match *event {
            Event::Spray(id, mass) => {
                let s = self.species.iter_mut().find(|s| s.id == id + 2).unwrap();
                let delivered = mass * config.pesticides[&id].efficiency;
                let canopy = delivered * intercept(lai);
                s.flux.applied += delivered;
                s.flux.operations += 1;
                s.plant += canopy;
                s.soil[0].mobile += delivered - canopy;
            }
            Event::Fert {
                mass,
                top,
                composition: c,
                compost,
            } => {
                let params = &site.soil.parameters;
                for (k, s) in self.species[..2].iter_mut().enumerate() {
                    s.flux.operations += 1;
                    s.flux.applied += mass * (c[k] + c[k + 2]);
                    for (p, part) in s.soil.iter_mut().zip([top, 1. - top]) {
                        let mineral = part * mass * c[k];
                        let organic = part * mass * c[k + 2];
                        let nh4 = if k == 0 { mineral * c[4] } else { 0. };
                        p.ammonium += nh4;
                        if compost && k == 1 {
                            let ratio = (1. - params.get("pai", 0.1)) / params.get("pai", 0.1);
                            let labile = mineral / (1. + 5. * ratio);
                            p.mobile += labile;
                            p.sorbed += labile * ratio;
                            p.fixed += 4. * labile * ratio;
                        } else {
                            p.mobile += mineral - nh4;
                        }
                        let available = if compost {
                            params.rtn * organic
                        } else {
                            organic
                        };
                        p.stable += organic - available;
                        p.fresh += params.rtof * available;
                        p.active += (1. - params.rtof) * available;
                    }
                }
            }
        }
    }
    pub(super) fn react(
        &mut self,
        layers: &[Layer],
        site: &Site,
        config: &Config,
        decay: f64,
        air: [f64; 4],
        day: &Daily,
    ) {
        let par = &site.soil.parameters;
        let mut depth = 0.;
        for (j, l) in layers.iter().enumerate() {
            let t = self.temp[j];
            let dz = l.dz as f64 * 1000.;
            let mid = depth + dz / 2.;
            depth += dz;
            let [n, p, ..] = self.species.as_mut_slice() else {
                unreachable!()
            };
            let a = &mut n.soil[j];
            let b = &mut p.soil[j];
            if t > 0. && water(l) > 0. {
                let moisture = 0.1 + 0.9 * (water(l) / fc(l)).sqrt();
                let thermal = 0.1 + 0.9 * t / (t + (9.93 - 0.312 * t).exp());
                let factor = (moisture * thermal).sqrt();
                let cmn = par.get("cmn", 0.0003);
                let transfer = if par.rtn == 0. {
                    a.active
                } else {
                    1e-5 * (a.active * (1. / par.rtn - 1.) - a.stable)
                }
                .clamp(-a.stable, a.active);
                a.active -= transfer;
                a.stable += transfer;
                let (mineral_n, mineral_p) = mineralize_humus(a, b, cmn, factor);
                n.flux.mineral += mineral_n;
                p.flux.mineral += mineral_p;
                if config.reaction.model == "coupled" {
                    let params = config.reaction.coupled.unwrap_or_default();
                    let x = coupled::LayerDay {
                        temp: t,
                        water: water(l),
                        saturation: (l.ul + l.wp * l.dz) as f64 * 1000.,
                        carbon_pct: carbon(l),
                        soil_mass: soil_mass(l),
                        decay,
                        residue: self.residue[j],
                        fresh: a.fresh,
                        live: a.microbial,
                        ammonium: a.ammonium,
                        nitrate: a.mobile,
                    }
                    .configured(params);
                    if let Some(c) = self.carbon.get_mut(j) {
                        c.reaction(&x);
                    }
                    self.residue[j] *= 1. - x.fraction;
                    a.fresh -= x.released;
                    let [no3, nh4] = x.mineral;
                    a.active += x.active_n;
                    a.microbial = a.microbial - x.turnover + x.from_nh4 + x.from_no3;
                    a.ammonium = (a.ammonium + nh4) - x.from_nh4;
                    a.mobile = (a.mobile + no3 - x.from_no3) - x.gas;
                    n.flux.mineral += no3 + nh4;
                    n.flux.immobilized += x.from_nh4 + x.from_no3;
                    n.flux.denit += x.gas;
                    decompose(b, &mut p.flux, x.fraction, 0.);
                } else {
                    let c = 0.58 * self.residue[j];
                    let limit = |stock: f64, ratio: f64| {
                        if c == 0. {
                            1.
                        } else if stock <= 0. {
                            0.
                        } else {
                            (-LN_2 * (c / stock / ratio - 1.)).exp().min(1.)
                        }
                    };
                    let fraction = (decay
                        * factor
                        * limit(a.fresh + a.mobile, 25.).min(limit(b.fresh + b.mobile, 200.)))
                    .clamp(0.0001, 1.);
                    self.residue[j] *= 1. - fraction;
                    decompose(a, &mut n.flux, fraction, c / 25.);
                    decompose(b, &mut p.flux, fraction, c / 200.);
                    let loss =
                        denitrification(&config.reaction, l, t, moisture, thermal, self.residue[j]);
                    let amount = a.mobile * loss;
                    n.flux.denit += take(&mut a.mobile, amount);
                }
                oxidize(
                    a,
                    &mut n.flux,
                    t,
                    proportion(l.st as f64, 0.25 * l.fc as f64),
                    mid,
                );
            }
            exchange(b, &mut p.flux, par.get("pai", 0.1));
        }
        let top = &mut self.species[0];
        let rain = day.water[0] as f64;
        top.flux.dry = air[0] + air[1];
        top.flux.wet = (air[2] + air[3]) * rain * 0.01;
        // Mix deposition with snow and release only the liquid share.
        let swe = day.water[2] as f64;
        let liquid = day.water[5] as f64;
        let released = if swe > 0. {
            proportion(liquid, liquid + swe)
        } else {
            1.
        };
        for ion in 0..2 {
            top.snow[ion] += air[ion] + air[ion + 2] * rain * 0.01;
            let mass = top.snow[ion] * released;
            top.snow[ion] -= mass;
            if ion == 0 {
                top.soil[0].mobile += mass
            } else {
                top.soil[0].ammonium += mass
            }
        }
        for s in &mut self.species[2..] {
            let v = &config.pesticides[&(s.id - 2)];
            if rain.min(liquid) >= 2.54 {
                s.flux.wash = v.wash * s.plant;
                s.plant -= s.flux.wash;
                s.soil[0].mobile += s.flux.wash;
            }
            s.flux.decay = degrade(&mut s.plant, v.foliar_half_days);
            for p in &mut s.soil {
                s.flux.decay += degrade(&mut p.mobile, v.soil_half_days);
            }
        }
    }
}
fn denitrification(
    r: &input::Reaction,
    l: &Layer,
    t: f64,
    moisture: f64,
    thermal: f64,
    residue: f64,
) -> f64 {
    if r.model == "soiln" {
        let wet = proportion((l.st - l.fc) as f64, (l.ul - l.fc) as f64);
        let active = 24.5 + 0.0031 * (10000. * carbon(l) + 0.58 * residue * 1e6 / soil_mass(l));
        (r.soiln_rate.unwrap_or(0.0006) * active * wet * (0.1 * (0.046 * t).exp()).min(1.)).min(1.)
    } else if moisture >= 0.6 {
        response(r.stock_rate.unwrap_or(0.8) * thermal * carbon(l))
    } else {
        0.
    }
}
fn degrade(pool: &mut f64, half: f64) -> f64 {
    let amount = if half > 0. {
        *pool * response(LN_2 / half)
    } else {
        *pool
    };
    take(pool, amount)
}
fn mineralize_humus(n: &mut Pool, p: &mut Pool, cmn: f64, factor: f64) -> (f64, f64) {
    let release_n = n.active * (cmn * factor);
    // Forest computes both requests before debiting either active pool.
    let organic_n = n.active + n.stable;
    let release_p = if organic_n > 0. {
        1.4 * cmn / organic_n * p.active
    } else {
        0.
    };
    (mobilize(n, release_n), mobilize(p, release_p))
}
fn mobilize(p: &mut Pool, request: f64) -> f64 {
    let amount = take(&mut p.active, request);
    p.mobile += amount;
    amount
}
fn decompose(p: &mut Pool, f: &mut Flux, fraction: f64, demand: f64) {
    let released = fraction * p.fresh;
    let immobilized = take(&mut p.mobile, fraction * (demand - p.fresh));
    p.fresh -= released;
    p.mobile += 0.8 * released;
    p.active += 0.2 * released + immobilized;
    f.mineral += 0.8 * released;
    f.immobilized += immobilized;
}
fn oxidize(p: &mut Pool, f: &mut Flux, t: f64, moisture: f64, depth: f64) {
    let rate = 0.041 * (t - 5.).max(0.);
    let n = rate * moisture;
    let v = rate * 0.15 * (1. - depth / (depth + (4.706 - 0.0305 * depth).exp()));
    let sum = response(n) + response(v);
    if sum > 0. {
        let loss = p.ammonium * response(n + v);
        let gas = loss * (response(v) / sum);
        p.ammonium -= loss;
        p.mobile += loss - gas;
        f.volatile += gas;
        f.nitrified += loss - gas;
    }
}
fn exchange(b: &mut Pool, f: &mut Flux, pai: f64) {
    let diff = if pai == 1. {
        -b.sorbed
    } else {
        b.mobile - b.sorbed * pai / (1. - pai)
    };
    let adsorb = (diff * if diff > 0. { 0.1 } else { 0.6 }).clamp(-b.sorbed, b.mobile);
    let diff = 4. * b.sorbed - b.fixed;
    let fix = (diff * if diff > 0. { 0.0006 } else { 0.00006 })
        .clamp(-b.fixed, b.sorbed + adsorb.min(0.));
    b.mobile -= adsorb;
    b.sorbed = (b.sorbed + adsorb) - fix;
    b.fixed += fix;
    f.sorption += adsorb;
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pullman_peas_fix_only_the_deficit_after_rooted_uptake() {
        // Forest 86924d1f computeNitrogenUptake, soiln year 9 day 208.
        // Bottom (mm), entering nitrate (kg N/ha), total liquid water (mm).
        let inputs = [
            (100., 0.0192845277, 13.4000006),
            (200., 0.00475460337, 13.4194422),
            (400., 0.00838830136, 28.2575054),
            (600., 0.00730746752, 33.6803474),
            (800., 12.866787, 57.0827827),
            (1000., 19.8020477, 53.3994827),
            (1200., 12.8259344, 41.6833878),
            (1400.00012, 9.82462788, 40.1215858),
            (1600.00012, 4.16202068, 39.1145096),
            (1800.00024, 1.71299779, 38.6674843),
        ];
        let mut layers = vec![super::super::test_layers().remove(0); inputs.len()];
        let mut top = 0.;
        for (l, (bottom, _, liquid)) in layers.iter_mut().zip(inputs) {
            l.dz = ((bottom - top) / 1000.) as f32;
            // Fixation uses only the profile sum of field capacity (521.940125 mm).
            l.theta_fc = (521.940125 / 1800.00024) as f32;
            l.wp = 0.;
            l.st = (liquid / 1000.) as f32;
            top = bottom;
        }
        let mut n = Species {
            id: 1,
            soil: inputs
                .map(|(_, mobile, _)| Pool {
                    mobile,
                    ..Default::default()
                })
                .into(),
            plant: 176.357574,
            surface: 0.,
            snow: [0.; 2],
            stress: 1.,
            flux: Flux::default(),
            opening: 0.,
        };
        let heat = 0.505521834;
        let demand = 178.722626;
        let estimated = concentration(&[0.05, 0.03, 0.02], heat) * 6069.20166;
        assert!((estimated - demand).abs() < 0.00005);
        let before = n.total();
        let deficit = demand - n.plant;
        let taken = uptake(&mut n, &layers, 614.924988, 20., deficit);
        // All nitrate above 600 mm plus the rooted fraction of layer five.
        let accessible =
            inputs[..4].iter().map(|x| x.1).sum::<f64>() + inputs[4].1 * (614.924988 - 600.) / 200.;
        assert!((taken - accessible).abs() < 1e-6);
        assert!((taken - 0.999918103).abs() < 2e-6);
        assert!((n.total() - before).abs() < 1e-10);
        let fixed = fixation(heat, &layers, &n, deficit - taken);
        assert!((fixed - 1.104129314).abs() < 2e-6);
        assert!(n.plant + fixed <= demand);
        assert_eq!(fixation(heat, &layers, &n, 0.), 0.);
        assert_eq!(fixation(heat, &layers, &n, 10.), 6.);
    }

    #[test]
    fn grain_and_silage_match_the_native_harvest_with_equal_donors() {
        // Forest 86924d1f harvestKillOperation with the entering Rust stocks.
        // Pullman year 1 day 227 reaches the grain cap only for N.
        // Grand Lake 2005 day 236 uses the same cut fraction for N and P.
        for (op, biomass, yield_kg, stock, content, exported, returned) in [
            (
                "grain",
                4559.545517,
                1459.054649,
                25.25945284,
                0.023,
                20.2075634,
                5.05188942,
            ),
            (
                "grain",
                4559.545517,
                1459.054649,
                5.75496842,
                0.0022,
                3.20992041,
                2.54504824,
            ),
            (
                "silage",
                1179.689243,
                857.463181,
                8.518424644,
                0.05,
                6.19166136,
                2.32676363,
            ),
            (
                "silage",
                1179.689243,
                857.463181,
                2.871137162,
                0.0051,
                2.08690095,
                0.784236193,
            ),
        ] {
            let mut remaining = stock;
            let removed = harvest_nutrient(&mut remaining, op, yield_kg, content, biomass);
            assert!((removed - exported).abs() < 2e-6);
            assert!((remaining - returned).abs() < 2e-6);
            assert!((remaining + removed - stock).abs() < 1e-14);
        }
    }

    #[test]
    fn indian_head_phosphorus_stress_uses_the_entering_plant_supply() {
        // Day 132. Forest computeNutrientStress with a common P demand
        // and the two post-uptake plant stocks from the P-depleted runs.
        let demand = 0.01591619623;
        assert_eq!(stress(0.000395479467, demand), 0.);
        assert!((stress(0.01039908065, demand) - 0.654031813).abs() < 1e-7);
    }

    #[test]
    fn indian_head_spray_partitions_before_the_first_decay() {
        // Day 159 foliage and soil from Forest pesticideApplication and
        // computePesticideDecay. Native uses 0.693 in place of ln(2).
        let mut foliage = 0.75 * intercept(0.170710862);
        let mut soil = 0.75 - foliage;
        let decay = degrade(&mut foliage, 5.) + degrade(&mut soil, 20.);
        assert!((foliage - 0.002334808).abs() < 1e-7);
        assert!((soil - 0.721867025).abs() < 6e-6);
        assert!((foliage + soil + decay - 0.75).abs() < 1e-15);
    }

    #[test]
    fn humus_releases_share_the_entering_organic_n_stock() {
        // Forest computeNutrientMineralization, 2 C, 20 mm water, 30 mm FC.
        let moisture = 0.1 + 0.9 * (20_f64 / 30.).sqrt();
        let thermal = 0.1 + 1.8 / (2. + (9.93_f64 - 0.312 * 2.).exp());
        let mut n = Pool {
            active: 0.5,
            stable: 0.5,
            ..Pool::default()
        };
        let mut p = Pool {
            active: 0.25,
            ..Pool::default()
        };
        let (released_n, released_p) =
            mineralize_humus(&mut n, &mut p, 0.25, (moisture * thermal).sqrt());
        assert!((released_n - 0.0361466706).abs() < 1e-8);
        assert!((released_p - 0.0875).abs() < 1e-14, "{released_p}");
        assert_eq!((n.total(), p.total()), (1., 0.25));
        // Even complete depletion today must leave the entering denominator intact.
        n.stable = 0.;
        n.active = 1.;
        assert_eq!(mineralize_humus(&mut n, &mut p, 1., 1.), (1., 0.1625));
        p.active = 0.25;
        assert_eq!(mineralize_humus(&mut n, &mut p, 1., 1.), (0., 0.));
    }
    #[test]
    fn denitrification_wetness_gates_and_saturation() {
        let mut l = super::super::test_layers().remove(0);
        let mut r = input::Reaction {
            coupled: None,
            surface: None,
            model: "soiln".into(),
            stock_rate: None,
            soiln_rate: None,
        };
        l.st = l.fc;
        assert_eq!(denitrification(&r, &l, 20., 1., 0.4, 0.), 0.);
        l.st = l.ul;
        let saturated = denitrification(&r, &l, 20., 1., 0.4, 0.);
        l.st = (l.fc + l.ul) / 2.;
        assert!((denitrification(&r, &l, 20., 1., 0.4, 0.) / saturated - 0.5).abs() < 1e-6);
        r.soiln_rate = Some(1e6);
        assert_eq!(denitrification(&r, &l, 20., 1., 0.4, 0.), 1.);
        r.model = "stock".into();
        assert_eq!(denitrification(&r, &l, 20., 0.59, 0.4, 0.), 0.);
        assert!(
            (denitrification(&r, &l, 20., 0.6, 0.4, 0.) - (1. - (-0.32 * carbon(&l)).exp())).abs()
                < 1e-12
        );
    }
    #[test]
    fn dry_and_unrooted_layers_keep_both_nutrients() {
        let mut layers = super::super::test_layers();
        let half = layers[0].dz as f64 * 500.;
        let mut s = Species {
            id: 1,
            soil: vec![
                Pool {
                    mobile: 10.,
                    ..Default::default()
                };
                layers.len()
            ],
            plant: 0.,
            surface: 0.,
            snow: [0.; 2],
            stress: 1.,
            flux: Flux::default(),
            opening: 0.,
        };
        let before = s.total();
        assert_eq!(uptake(&mut s, &layers, 0., 20., 100.), 0.);
        assert_eq!(uptake(&mut s, &layers, half, 20., 100.), 5.);
        assert_eq!(s.soil[1].mobile, 10.);
        s.id = 2;
        layers[0].st = 0.;
        layers[0].wp = 0.;
        assert_eq!(uptake(&mut s, &layers, half, 0., 100.), 0.);
        assert_eq!(uptake(&mut s, &layers, 10000., 0., 3.), 3.);
        assert_eq!(before, s.total());
    }
    #[test]
    fn mineralization_and_immobilization_are_internal() {
        let mut pool = Pool {
            mobile: 2.,
            fresh: 5.,
            ..Default::default()
        };
        let mut flux = Flux::default();
        decompose(&mut pool, &mut flux, 0.5, 100.);
        assert_eq!(flux.immobilized, 2.);
        assert_eq!(flux.mineral, 2.);
        assert_eq!(pool.fresh, 2.5);
        assert_eq!(pool.total(), 7.);
        assert_eq!(mobilize(&mut pool, 10.), 2.5);
        assert_eq!(pool.total(), 7.);
    }
    #[test]
    fn grand_lake_thaw_separates_fresh_release_from_immobilization() {
        // Forest 4c46152cc computeNutrientMineralization with humus and gas
        // rates off. Supply its turnover fractions to isolate the transfer.
        for (nitrate, fraction, forest_nitrate) in [
            (1.09758246, 0.0001, 1.09770250),
            (21.9516048, 0.00840306748, 21.9616890),
        ] {
            let mut n = Pool {
                fresh: 1.5,
                mobile: nitrate,
                active: 0.0300207566,
                ..Default::default()
            };
            let before = n;
            let mut flux = Flux::default();
            decompose(&mut n, &mut flux, fraction, 580. / 25.);
            // Native single precision releases 80% of decomposed N to nitrate.
            assert!((n.mobile + flux.immobilized - forest_nitrate).abs() < 1e-6);
            let released = before.fresh - n.fresh;
            assert!((flux.mineral - 0.8 * released).abs() < 1e-14);
            assert!((released + flux.immobilized - fraction * 580. / 25.).abs() < 1e-14);
            assert!((n.active - before.active - 0.2 * released - flux.immobilized).abs() < 1e-14);
            assert!((n.total() - before.total()).abs() < 1e-14);
        }
    }

    #[test]
    fn ammonium_loss_splits_into_nitrate_and_gas_once() {
        let mut p = Pool {
            ammonium: 100.,
            ..Default::default()
        };
        let mut f = Flux::default();
        oxidize(&mut p, &mut f, 5., 1., 50.);
        assert_eq!(p.ammonium, 100.);
        oxidize(&mut p, &mut f, 25., 1., 50.);
        assert!(f.nitrified > f.volatile && f.volatile > 0.);
        assert_eq!(p.mobile, f.nitrified);
        assert!((p.total() + f.volatile - 100.).abs() < 1e-13);
        oxidize(&mut p, &mut f, 30., 0., 50.);
        assert_eq!(p.mobile, f.nitrified);
        assert!((p.total() + f.volatile - 100.).abs() < 1e-13);
    }
    #[test]
    fn phosphorus_exchange_is_bounded_and_reversible() {
        let mut p = Pool {
            mobile: 10.,
            ..Default::default()
        };
        let mut f = Flux::default();
        exchange(&mut p, &mut f, 0.1);
        assert_eq!((p.mobile, p.sorbed), (9., 1.));
        p.fixed += p.mobile;
        p.mobile = 0.;
        exchange(&mut p, &mut f, 0.9999);
        assert!(p.mobile > 0.);
        for _ in 0..1000 {
            exchange(&mut p, &mut f, 0.1);
        }
        assert!((p.total() - 10.).abs() < 1e-12);
        assert!(p.values().iter().all(|x| *x >= 0.));
    }
    #[test]
    fn canopy_and_parent_pesticide_limits() {
        assert!(intercept(0.) < 1e-5);
        assert!((0.9..1.).contains(&intercept(8.)));
        let mut parent = 8.;
        let products = (0..10).map(|_| degrade(&mut parent, 10.)).sum::<f64>();
        assert!((parent - 4.).abs() < 1e-13);
        assert!((parent + products - 8.).abs() < 1e-13);
        let prior = parent;
        assert_eq!(degrade(&mut parent, 0.), prior);
        assert_eq!(parent, 0.);
    }
    #[test]
    fn stress_tracks_cumulative_nutrient_stock() {
        assert_eq!(stress(0., 0.), 1.);
        assert_eq!(stress(0.4, 1.), 0.);
        assert_eq!(stress(2., 1.), 1.);
        assert!(stress(0.6, 1.) < stress(0.8, 1.));
        assert!((concentration(&[0.06, 0.02, 0.01], 0.5) - 0.02).abs() < 1e-12);
    }

    #[test]
    fn growing_roots_retain_their_earlier_depth_increments() {
        use crate::continuous::plant::root_bands;
        let mut bands = [0.; 3];
        for (i, depth) in [0.1, 0.3, 0.6, 1.2].into_iter().enumerate() {
            bands = root_bands(bands, depth, i as f32, i as f32 + 1.);
        }
        for (actual, expected) in bands.into_iter().zip([2.47, 0.98, 0.45]) {
            assert!((actual - expected).abs() < 1e-6);
        }
    }

    #[test]
    fn termination_conserves_root_bands_and_splits_crossing_layers() {
        let stocks = [0.0781111568, 0.0338298157, 0.0219506957, 0.0153758107];
        // Same five layers and input as Forest's RESUP/harvestKillOperation probe.
        let native = terminated_weights(&[0.15, 0.15, 0.3, 0.7, 0.3], 1.21988809, stocks);
        for (w, expected) in native
            .into_iter()
            .zip([338.298157, 219.506958, 153.758102, 69.5483475, 0.])
        {
            assert!((w * stocks[0] as f64 * 10000. - expected).abs() < 1e-4);
        }
        let w = terminated_weights(&[0.1, 0.05, 0.15, 0.3, 0.4, 0.4, 0.2], 1.21988809, stocks);
        assert!((w.iter().sum::<f64>() - 1.).abs() < 1e-12);
        for (mass, fraction) in stocks[1..].iter().zip([w[0] + w[1], w[2], w[3]]) {
            assert!((fraction * stocks[0] as f64 - *mass as f64).abs() < 1e-12);
        }
        assert!(w[4] > w[5] && w[5] > 0. && w[6] == 0.);
        let cross = terminated_weights(&[0.2, 0.2], 0.3, [1., 0.6, 0.4, 0.]);
        assert!((cross[0] - (0.6 + 0.4 / 3.)).abs() < 1e-7);
        assert_eq!(
            terminated_weights(&[0.1, 0.2], 0.08, [1., 1., 0., 0.]),
            [1., 0.]
        );
        assert_eq!(terminated_weights(&[0.1, 0.2], 0., [0.; 4]), [0., 0.]);
    }
}

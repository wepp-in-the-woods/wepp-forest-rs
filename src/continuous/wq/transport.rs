//! SRC/computeSoluble*, computeSediment*, computeEnrichmentRatio.
//! Across an OFE boundary carry kg, m3 and kg sediment, never kg/ha.
use super::super::d6;
use super::super::erosion::timed::{Exchange, Load as Mineral, Source};
use super::*;
use std::collections::{BTreeMap, BTreeSet};

pub(super) type Timed<'a> = (Source, &'a Exchange);

// Daily WQ assigns each source a single set of bound pools per kg of
// mineral. Transport in each class retains that source's concentration.
#[derive(Default)]
struct Attached {
    concentration: BTreeMap<(Source, usize), Pool>,
    live: BTreeSet<Source>,
}

fn generated(source: Source, x: &Exchange) -> f64 {
    x.exported
        .0
        .iter()
        .chain(&x.closing.0)
        .filter(|(k, _)| *k == source)
        .map(|(_, m)| m.iter().sum::<f64>())
        .sum()
}

impl Attached {
    fn mass(&self, load: &Mineral, id: usize, exclude: Option<Source>) -> Pool {
        let mut result = Pool::default();
        for &(key, m) in &load.0 {
            if Some(key) == exclude {
                continue;
            }
            let amount = m.iter().sum::<f64>();
            let c = self.concentration[&(key, id)];
            result.mobile += c.mobile * amount;
            result.fresh += c.fresh * amount;
            result.active += c.active * amount;
            result.stable += c.stable * amount;
            result.sorbed += c.sorbed * amount;
            result.fixed += c.fixed * amount;
        }
        result
    }

    fn exchange(
        &mut self,
        (source, x): Timed<'_>,
        s: &mut Species,
        area: f64,
        net: f64,
        fraction: f64,
        pesticide: bool,
    ) -> Pool {
        // Locally detached material that settled on the same OFE that
        // day never left its chemical stock. Return all other deposits.
        let settled = self.mass(&x.deposited, s.id, Some(source));
        let mut withdrawn = Pool::default();
        exchange_bound(
            &mut s.soil[0],
            &mut withdrawn,
            area,
            0.,
            fraction,
            pesticide,
        );
        if net > 0. {
            // This withdrawal is in kg over the full OFE.
            self.concentration.insert(
                (source, s.id),
                Pool {
                    mobile: withdrawn.mobile / net,
                    fresh: withdrawn.fresh / net,
                    active: withdrawn.active / net,
                    stable: withdrawn.stable / net,
                    sorbed: withdrawn.sorbed / net,
                    fixed: withdrawn.fixed / net,
                    ..Default::default()
                },
            );
        }
        s.opening += self.mass(&x.opening, s.id, None).total() / area;
        s.flux.sediment_in = self.mass(&x.accepted, s.id, None).total() / area;
        s.flux.sediment = self.mass(&x.exported, s.id, None).total() / area;
        s.flux.suspended = self.mass(&x.closing, s.id, None).total() / area;
        s.flux.pending_attached_kg = self.mass(&x.pending, s.id, None).total();
        settled
    }
}

#[derive(Default)]
pub(super) struct Routing {
    water: f64,
    sediment: f64,
    loads: Vec<Load>,
    attached: Attached,
}
#[derive(Default)]
struct Load {
    packets: Vec<runon::Packet>,
    dissolved: f64,
    bound: Pool,
    lateral: f64,
    lateral_kg: d6::Layers,
}

fn pass(out: f64, incoming: f64) -> f64 {
    if incoming > 0. {
        (out / incoming).clamp(0., 1.)
    } else {
        0.
    }
}
#[derive(Clone, Copy)]
enum Solute<'a> {
    Nitrate,
    Phosphate,
    Pesticide(&'a input::Compound),
}
enum Pathway {
    Surface,
    TopLateral,
    Subsurface,
}

// SRC/computeSolublePesticideTransport.f90. All top-layer outlets
// compete for one daily mobile mass. Concentrations are kg/ha per mm.
struct PesticideMix {
    vertical: f64,
    horizontal: f64,
}

fn sorbed_fraction(top: &Layer, compound: &input::Compound) -> f64 {
    let kd = compound.koc * carbon(top) / 100.;
    let bound = kd * soil_mass(top);
    bound / ((top.ul + top.wp * top.dz) as f64 * 1e7 + bound)
}

fn pesticide_mix(
    v: &input::Compound,
    l: &Layer,
    stock: f64,
    down: f64,
    horizontal: f64,
    percop: f64,
) -> PesticideMix {
    let weighted = down + percop * horizontal;
    let vertical = if weighted > 0. && stock > 0. {
        let sat = (l.ul + l.wp * l.dz) as f64 * 1000.;
        let kd = v.koc * carbon(l) / 100.;
        let volume = sat + kd * soil_mass(l) / 10000.;
        let mass = -stock * (-(down + horizontal) / volume).exp_m1();
        (mass / weighted).min(v.solubility_mg_l * 0.01)
    } else {
        0.
    };
    PesticideMix {
        vertical,
        horizontal: percop * vertical,
    }
}

fn top_water(runoff: f64, flows: &[Flow]) -> (f64, f64) {
    let mut down = 0.;
    let mut horizontal = runoff;
    for &flow in flows {
        match flow {
            Flow::Down(0, m) | Flow::Tile(0, m) => down += m as f64 * 1000.,
            Flow::Lateral(0, m) => horizontal += m as f64 * 1000.,
            _ => {}
        }
    }
    (down, horizontal)
}

fn mobile(
    solute: Solute,
    l: &Layer,
    p: &Params,
    mm: f64,
    path: Pathway,
    depth: f64,
    stock: f64,
) -> f64 {
    if mm <= 0. || stock <= 0. {
        return 0.;
    }
    let horizontal = !matches!(path, Pathway::Subsurface);
    let surface = matches!(path, Pathway::Surface);
    let sat = (l.ul + l.wp * l.dz) as f64 * 1000.;
    let density = l.dry_density as f64 / 1000.;
    match solute {
        Solute::Nitrate => {
            let volume = sat * (1. - p.get("anion_excl", 0.5));
            let fraction = if volume > 0. {
                -(-mm / volume).exp_m1()
            } else {
                1.
            };
            stock * fraction * if horizontal { p.get("nperco", 0.2) } else { 1. }
        }
        Solute::Phosphate => {
            let dz = l.dz as f64 * 1000.;
            let cap = if surface {
                1.
            } else {
                0.2 + 0.3 * ((10. - depth + dz) / dz).clamp(0., 1.)
            };
            let kd = if surface {
                p.get("phoskd", 175.)
            } else {
                10. * p.get("pperco", 10.)
            };
            stock * (mm / (density * depth * kd)).min(cap)
        }
        // Below the mixing layer, each withdrawal uses its current donor.
        Solute::Pesticide(v) => pesticide_mix(v, l, stock, mm, 0., 1.).vertical * mm,
    }
}

fn exchange_bound(
    stock: &mut Pool,
    incoming: &mut Pool,
    area: f64,
    through: f64,
    fraction: f64,
    pesticide: bool,
) {
    let move_mass = |local: &mut f64, load: &mut f64| {
        let export = *local * fraction;
        let deposit = *load * (1. - through);
        *local = *local - export + deposit / area;
        *load = *load - deposit + export * area;
    };
    if pesticide {
        move_mass(&mut stock.mobile, &mut incoming.mobile);
    } else {
        move_mass(&mut stock.fresh, &mut incoming.fresh);
        move_mass(&mut stock.active, &mut incoming.active);
        move_mass(&mut stock.stable, &mut incoming.stable);
        move_mass(&mut stock.sorbed, &mut incoming.sorbed);
        move_mass(&mut stock.fixed, &mut incoming.fixed);
    }
}
impl Routing {
    pub(super) fn route(
        &mut self,
        state: &mut State,
        site: &Site,
        config: &Config,
        day: &Daily,
        sediment: f64,
        outlet: bool,
        timed: Option<Timed<'_>>,
    ) -> Result<()> {
        let h = day.chemistry.as_ref().unwrap();
        let area = state.area;
        let layers = &day.layers;
        let p = &site.soil.parameters;
        let top = &layers[0];
        let mut depth = 0.;
        let depths: Vec<_> = layers
            .iter()
            .map(|l| {
                depth += l.dz as f64 * 1000.;
                depth
            })
            .collect();
        // QOFE is the whole through volume expressed over the local plan area.
        let mm = (day.water[12] as f64).max(0.);
        let (down, horizontal) = top_water(mm, &h.flows);
        let volume = mm * 10. * area;
        let sediment = if volume > 0. { sediment.max(0.) } else { 0. };
        let (net, carrier, mineral) = if let Some((source, x)) = timed {
            self.attached
                .live
                .extend(x.pending.0.iter().chain(&x.closing.0).map(|(key, _)| *key));
            (
                generated(source, x),
                volume + x.closing_water_m3,
                sediment + x.closing.classes().iter().sum::<f64>(),
            )
        } else {
            ((sediment - self.sediment).max(0.), volume, sediment)
        };
        let enrichment = if net > 0. {
            0.78 * (mineral / 1000. / carrier).powf(-0.2468)
        } else {
            0.
        };
        self.loads.resize_with(state.species.len(), Load::default);
        for ((s, load), runon) in state
            .species
            .iter_mut()
            .zip(&mut self.loads)
            .zip(&mut state.runon)
        {
            let f = &mut s.flux;
            let solute = match s.id {
                1 => Solute::Nitrate,
                2 => Solute::Phosphate,
                id => Solute::Pesticide(&config.pesticides[&(id - 2)]),
            };
            f.lateral_in = load.lateral / area;
            let received = h
                .lateral_map
                .as_ref()
                .map(|map| d6::credit(std::mem::take(&mut load.lateral_kg), map, area));
            let opening_runon = runon.stock() / area;
            let mut delivery = None;
            let mut through = 0.;
            if let Some(history) = &day.history {
                let d = runon.advance(history, std::mem::take(&mut load.packets))?;
                f.surface_in = d.accepted / area;
                f.routed = runon.stock() / area;
                f.pending_dissolved_kg = runon.pending();
                delivery = Some(d);
            } else {
                f.surface_in = load.dissolved / area;
                f.sediment_in = load.bound.total() / area;
                through = pass(volume, self.water) * f.surface_in;
                s.soil[0].mobile += f.surface_in - through + 0.5 * f.lateral_in;
                s.soil[1].mobile += 0.5 * f.lateral_in;
            }
            let factor = if let Solute::Pesticide(v) = solute {
                let bound = sorbed_fraction(top, v);
                let ratio = site
                    .soil
                    .pesticide
                    .iter()
                    .find(|x| x.id + 2 == s.id)
                    .map_or(0., |x| x.enrichment_ratio);
                bound * if ratio > 0. { ratio } else { enrichment }
            } else {
                enrichment
            };
            let fraction = (net * factor / (area * soil_mass(top))).min(1.);
            let pesticide = matches!(solute, Solute::Pesticide(_));
            let mut settled = Pool::default();
            if let Some(input) = timed {
                settled = self
                    .attached
                    .exchange(input, s, area, net, fraction, pesticide);
                // Sum in the same order as yesterday’s closing inventory.
                s.opening += opening_runon;
            } else {
                exchange_bound(
                    &mut s.soil[0],
                    &mut load.bound,
                    area,
                    pass(sediment, self.sediment),
                    fraction,
                    pesticide,
                );
                f.sediment = load.bound.total() / area;
            }
            let f = &mut s.flux;
            let mix = match solute {
                Solute::Pesticide(v) => Some(pesticide_mix(
                    v,
                    top,
                    s.soil[0].mobile,
                    down,
                    horizontal,
                    p.get("percop", 0.5),
                )),
                _ => None,
            };
            let amount = match &mix {
                Some(c) => c.horizontal * mm,
                None => mobile(
                    solute,
                    top,
                    p,
                    mm,
                    Pathway::Surface,
                    depths[0],
                    s.soil[0].mobile,
                ),
            };
            f.runoff = if let Some(d) = &mut delivery {
                let limit = match solute {
                    Solute::Pesticide(v) => v.solubility_mg_l / 1000.,
                    _ => f64::INFINITY,
                };
                d.enrich(&mut s.soil[0].mobile, area, amount, limit)
            } else {
                through + take(&mut s.soil[0].mobile, amount)
            };
            for &flow in &h.flows {
                let (i, destination, m) = match flow {
                    Flow::Down(i, m) => (i, Some(i + 1), m),
                    Flow::Up(i, m) => (i, Some(i - 1), m),
                    Flow::Lateral(i, m) | Flow::Tile(i, m) => (i, None, m),
                };
                // Deliver each share in withdrawal order, so deeper layers
                // receive it only when the recorded water actually moves.
                let mm = m as f64 * 1000.;
                // Tile gets the unattenuated subsurface concentration, even
                // for a shallow donor. Include it once in the top mixture.
                let tile = matches!(flow, Flow::Tile(..));
                let amount = match (&mix, i, destination) {
                    (Some(c), 0, None) if tile => c.vertical * mm,
                    (Some(c), 0, None) => c.horizontal * mm,
                    (Some(c), 0, Some(_)) => c.vertical * mm,
                    _ => mobile(
                        solute,
                        &layers[i],
                        p,
                        mm,
                        if !tile && destination.is_none() && i == 0 {
                            Pathway::TopLateral
                        } else {
                            Pathway::Subsurface
                        },
                        depths[i],
                        s.soil[i].mobile,
                    ),
                };
                let mass = take(&mut s.soil[i].mobile, amount);
                // Observe the actual limited withdrawal at its donor. The
                // profile bottom already has its own ledger boundary.
                if let Some(layer) = f.layers.get_mut(i) {
                    match flow {
                        Flow::Down(..) if i + 1 < layers.len() => layer.down += mass,
                        Flow::Down(..) => (),
                        Flow::Up(..) => layer.up += mass,
                        Flow::Lateral(..) => layer.lateral += mass,
                        Flow::Tile(..) => layer.tile += mass,
                    }
                }
                match destination {
                    None if tile => f.tile += mass,
                    None => {
                        f.lateral += mass;
                        if received.is_some() {
                            load.lateral_kg[i] += mass * area;
                        }
                    }
                    Some(to) if to == layers.len() => f.bottom += mass,
                    Some(to) => {
                        s.soil[to].mobile += mass;
                        f.vertical += mass;
                    }
                }
            }
            // Daily soil withdrawals have no substep clock. Late intake
            // and deposits cannot supply earlier exports. Credit these
            // donors after withdrawals for the next daily chemistry step.
            if let Some(d) = delivery {
                if let Some(incoming) = received {
                    s.soil[0].mobile += d.infiltrated / area;
                    for (pool, amount) in s.soil.iter_mut().zip(incoming) {
                        pool.mobile += amount;
                    }
                } else {
                    s.soil[0].mobile += d.infiltrated / area + 0.5 * f.lateral_in;
                    s.soil[1].mobile += 0.5 * f.lateral_in;
                }
                exchange_bound(&mut s.soil[0], &mut settled, area, 0., 0., pesticide);
                load.packets = d.outgoing;
            } else {
                load.dissolved = f.runoff * area;
            }
            load.lateral = f.lateral * area;
        }
        self.sediment = sediment;
        self.water = volume;
        if outlet {
            self.water = 0.;
            self.sediment = 0.;
            self.loads.clear();
            if timed.is_some() {
                self.attached
                    .concentration
                    .retain(|(key, _), _| self.attached.live.contains(key));
                self.attached.live.clear();
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn mr13_matched_native_pesticide_donors() {
        // See MR-13 native.sh for the two production calls with fresh donors.
        let mut top = super::super::test_layers().remove(0);
        top.dz = 0.1;
        top.ul = 0.05;
        top.wp = 0.;
        top.dry_density = 1500.;
        top.organic = 0.0173;
        let v = input::Compound {
            koc: 100.,
            solubility_mg_l: 1.,
            ..Default::default()
        };
        let mm = 0.15478964;
        let c = pesticide_mix(&v, &top, 6., 0., mm, 0.5);
        let eps = f64::from(f32::EPSILON);
        assert!((c.horizontal * mm - 7.73948210e-4).abs() < eps * 0.001);
        // 100 Mg/ha, enrichment 1, 6 kg/ha parent.
        let fraction = 100_000. * sorbed_fraction(&top, &v) / soil_mass(&top);
        assert!((6. * fraction - 0.300000012).abs() < eps);
    }

    #[test]
    fn carrier_and_solubility_limit_exports() {
        let l = &super::super::test_layers()[0];
        let p = Params {
            rtn: 0.02,
            rtof: 0.5,
            extra: Default::default(),
        };
        let properties = input::Compound {
            koc: 1.,
            solubility_mg_l: 0.01,
            ..Default::default()
        };
        for solute in [Solute::Nitrate, Solute::Phosphate] {
            let transport = |mm| mobile(solute, l, &p, mm, Pathway::Surface, 100., 5.);
            assert_eq!(transport(0.), 0.);
            assert!((0.0..=5.).contains(&transport(1e9)));
        }
        let mix = pesticide_mix(&properties, l, 5., 1., 2., 0.5);
        assert!((mix.horizontal * 2. - 0.0001).abs() < 1e-12);
        assert!((mix.vertical - 0.0001).abs() < 1e-12);
        let dry = pesticide_mix(&properties, l, 5., 0., 0., 0.5);
        assert_eq!(dry.vertical + dry.horizontal, 0.);
        let blocked = pesticide_mix(&properties, l, 5., 0., 2., 0.);
        assert_eq!(blocked.horizontal, 0.);
    }

    #[test]
    fn pullman_nitrate_runoff_with_matched_stocks_and_water() {
        // Pullman soiln, OFE 1, year 27 day 336. No other top-layer outlets.
        // Forest 86924d1f computeSolubleNitrogenTransport uses f32.
        let mut top = super::super::test_layers().remove(0);
        top.dz = 0.1;
        top.wp = 0.;
        top.ul = 0.0520894165;
        let params = Params {
            rtn: 0.02,
            rtof: 0.5,
            extra: Default::default(),
        };
        let runoff = |stock, mm| {
            mobile(
                Solute::Nitrate,
                &top,
                &params,
                mm,
                Pathway::Surface,
                100.,
                stock,
            )
        };
        assert!((runoff(183.838593, 11.5478306) - 13.1679888).abs() < 3e-6);
        assert!((runoff(67.47470409315264, 11.644187927246094) - 4.8650638).abs() < 1e-6);
    }

    #[test]
    fn pesticide_outlets_share_the_daily_mobile_pool() {
        // Indian Head 2017 day 165, Forest 4eb3cb95b production routine.
        let mut l = super::super::test_layers().remove(0);
        l.dz = 0.1;
        l.ul = 0.023536188;
        l.wp = 0.24959286;
        l.dry_density = 1609.4965;
        l.organic = 49.1084442 * 1.73 / 2600.;
        let v = input::Compound {
            koc: 2600.,
            solubility_mg_l: 2.5,
            ..Default::default()
        };
        let stock = 0.587393463;
        let runoff = 6.98653984;
        let flows = [
            Flow::Down(0, 0.001),
            Flow::Down(1, 0.01),
            Flow::Up(1, 0.002),
            Flow::Down(0, 0.00160505486),
        ];
        let (down, horizontal) = top_water(runoff, &flows);
        let mix = pesticide_mix(&v, &l, stock, down, horizontal, 0.5);
        // Native single-precision 1-exp(-x) loses digits at x near 0.001.
        assert!((mix.horizontal * runoff - 0.000405579893).abs() < 2e-8);
        assert!((mix.vertical * down - 0.000302455242).abs() < 2e-8);
        let mut flows = flows.to_vec();
        flows.push(Flow::Lateral(0, 0.001));
        let (down, horizontal) = top_water(runoff, &flows);
        let three = pesticide_mix(&v, &l, stock, down, horizontal, 0.5);
        assert!((three.horizontal * runoff - 0.000413900911).abs() < 2e-8);
        assert!((three.horizontal - 0.0000592426186).abs() < 2e-8);
        let full = pesticide_mix(&v, &l, stock, down, horizontal, 1.);
        let total = three.vertical * down + three.horizontal * horizontal;
        assert!((total - full.vertical * (down + horizontal)).abs() < 1e-15);
        assert!(total <= stock);
    }
    #[test]
    fn top_tile_shares_mobile_supply_with_runoff_down_and_lateral() {
        let l = &super::super::test_layers()[0];
        let v = input::Compound {
            solubility_mg_l: 1000.,
            ..Default::default()
        };
        let flows = [
            Flow::Down(0, 0.125),
            Flow::Tile(0, 0.25),
            Flow::Tile(1, 0.5),
            Flow::Lateral(0, 0.125),
        ];
        let (down, horizontal) = top_water(125., &flows);
        assert_eq!((down, horizontal), (375., 250.));
        let mix = pesticide_mix(&v, l, 1., down, horizontal, 0.5);
        let mut stock = 1.;
        let mut lost = 0.;
        for amount in [
            mix.horizontal * 125.,
            mix.vertical * 125.,
            mix.vertical * 250.,
            mix.horizontal * 125.,
        ] {
            lost += take(&mut stock, amount);
        }
        assert!(lost > 0. && lost <= 1. && stock >= 0.);
        assert!((stock + lost - 1.).abs() < 1e-14);
        let dry = pesticide_mix(&v, l, 1., 0., 0., 0.5);
        assert_eq!(dry.vertical, 0.);
    }
    #[test]
    fn unequal_areas_deposit_and_export_exactly_once() {
        for pesticide in [false, true] {
            let mut source = if pesticide {
                Pool {
                    mobile: 4.,
                    ..Default::default()
                }
            } else {
                Pool {
                    stable: 2.,
                    active: 1.,
                    fresh: 1.,
                    ..Default::default()
                }
            };
            let mut down = Pool::default();
            let mut load = Pool::default();
            exchange_bound(&mut source, &mut load, 2., 0., 0.5, pesticide);
            assert_eq!(load.total(), 4.);
            exchange_bound(&mut down, &mut load, 0.5, pass(1., 4.), 0., pesticide);
            assert_eq!(load.total(), 1.);
            assert_eq!(down.total(), 6.);
            assert_eq!(source.total() * 2. + down.total() * 0.5 + load.total(), 8.);
            exchange_bound(&mut down, &mut load, 0.5, pass(0., 1.), 0., pesticide);
            assert_eq!(load.total(), 0.);
            assert_eq!(down.total(), 8.);
        }
    }
    #[test]
    fn mr09_bound_load_follows_its_own_source_and_suspension() {
        let mut a = Attached::default();
        let source = (1, 59);
        let mineral = |kg| Mineral(vec![(source, [kg, 0., 0., 0., 0.])]);
        for pesticide in [false, true] {
            let mut s = Species {
                id: if pesticide { 3 } else { 1 },
                soil: vec![if pesticide {
                    Pool {
                        mobile: 4.,
                        ..Default::default()
                    }
                } else {
                    Pool {
                        fresh: 4.,
                        ..Default::default()
                    }
                }],
                plant: 0.,
                surface: 0.,
                snow: [0.; 2],
                stress: 1.,
                flux: Flux::default(),
                opening: 4.,
            };
            // Two hectares lose 4 kg with 2 kg of mineral. Half of that
            // mineral is still suspended and half crosses at midnight.
            let first = Exchange {
                exported: mineral(1.),
                closing: mineral(1.),
                ..Default::default()
            };
            a.exchange((source, &first), &mut s, 2., 2., 0.5, pesticide);
            assert_eq!((s.total(), s.flux.sediment, s.flux.suspended), (2., 1., 1.));
            let dry = Exchange {
                opening: mineral(1.),
                exported: mineral(0.75),
                deposited: mineral(0.25),
                ..Default::default()
            };
            s.opening = s.total();
            let mut settled = a.exchange(((1, 60), &dry), &mut s, 2., 0., 0., pesticide);
            exchange_bound(&mut s.soil[0], &mut settled, 2., 0., 0., pesticide);
            assert_eq!(
                (s.opening, s.total(), s.flux.sediment, s.flux.suspended),
                (3., 2.25, 0.75, 0.)
            );
            // The half-hectare receiver retains the midnight packet,
            // then exports the later 0.75 kg. Its own 1 kg carries a
            // different concentration from the incoming material.
            s.soil[0] = if pesticide {
                Pool {
                    mobile: 2.,
                    ..Default::default()
                }
            } else {
                Pool {
                    fresh: 2.,
                    ..Default::default()
                }
            };
            let mut exported = mineral(0.75);
            exported.0.push(((2, 60), [0., 1., 0., 0., 0.]));
            let x = Exchange {
                accepted: mineral(1.75),
                deposited: mineral(1.),
                exported,
                ..Default::default()
            };
            let mut settled = a.exchange(((2, 60), &x), &mut s, 0.5, 1., 0.5, pesticide);
            exchange_bound(&mut s.soil[0], &mut settled, 0.5, 0., 0., pesticide);
            assert_eq!(
                (s.flux.sediment_in, s.total(), s.flux.sediment),
                (7., 5., 4.)
            );
        }
    }
}

//! SRC/computeSoluble*, computeSediment*, computeEnrichmentRatio.
//! Across an OFE boundary carry kg, m3 and kg sediment, never kg/ha.
use super::*;

#[derive(Default)]
pub(super) struct Routing {
    water: f64,
    sediment: f64,
    loads: Vec<Load>,
}
#[derive(Default)]
struct Load {
    dissolved: f64,
    bound: Pool,
    lateral: f64,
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
        Solute::Pesticide(v) => {
            let kd = v.koc * carbon(l) / 100.;
            let volume = sat + kd * soil_mass(l) / 10000.;
            let effective = if horizontal {
                p.get("percop", 0.5) * mm
            } else {
                mm
            };
            (-stock * (-mm / volume).exp_m1()).min(v.solubility_mg_l * 0.01 * effective)
        }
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
    ) {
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
        let volume = mm * 10. * area;
        let sediment = if volume > 0. { sediment.max(0.) } else { 0. };
        let net = (sediment - self.sediment).max(0.);
        let enrichment = if net > 0. {
            0.78 * (sediment / 1000. / volume).powf(-0.2468)
        } else {
            0.
        };
        self.loads.resize_with(state.species.len(), Load::default);
        for (s, load) in state.species.iter_mut().zip(&mut self.loads) {
            let f = &mut s.flux;
            let solute = match s.id {
                1 => Solute::Nitrate,
                2 => Solute::Phosphate,
                id => Solute::Pesticide(&config.pesticides[&(id - 2)]),
            };
            f.lateral_in = load.lateral / area;
            f.surface_in = load.dissolved / area;
            f.sediment_in = load.bound.total() / area;
            let through = pass(volume, self.water) * f.surface_in;
            s.soil[0].mobile += f.surface_in - through + 0.5 * f.lateral_in;
            s.soil[1].mobile += 0.5 * f.lateral_in;
            let factor = if let Solute::Pesticide(v) = solute {
                let kd = v.koc * carbon(top) / 100.;
                let bound = kd * soil_mass(top)
                    / ((top.ul + top.wp * top.dz) as f64 * 1e7 + kd * soil_mass(top));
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
            exchange_bound(
                &mut s.soil[0],
                &mut load.bound,
                area,
                pass(sediment, self.sediment),
                fraction,
                matches!(solute, Solute::Pesticide(_)),
            );
            f.sediment = load.bound.total() / area;
            let amount = mobile(
                solute,
                top,
                p,
                mm,
                Pathway::Surface,
                depths[0],
                s.soil[0].mobile,
            );
            f.runoff = through + take(&mut s.soil[0].mobile, amount);
            for &flow in &h.flows {
                let (i, destination, m) = match flow {
                    Flow::Down(i, m) => (i, Some(i + 1), m),
                    Flow::Up(i, m) => (i, Some(i - 1), m),
                    Flow::Lateral(i, m) => (i, None, m),
                };
                let amount = mobile(
                    solute,
                    &layers[i],
                    p,
                    m as f64 * 1000.,
                    if destination.is_none() && i == 0 {
                        Pathway::TopLateral
                    } else {
                        Pathway::Subsurface
                    },
                    depths[i],
                    s.soil[i].mobile,
                );
                let mass = take(&mut s.soil[i].mobile, amount);
                match destination {
                    None => f.lateral += mass,
                    Some(to) if to == layers.len() => f.bottom += mass,
                    Some(to) => {
                        s.soil[to].mobile += mass;
                        f.vertical += mass;
                    }
                }
            }
            load.lateral = f.lateral * area;
            load.dissolved = f.runoff * area;
        }
        self.sediment = sediment;
        self.water = volume;
        if outlet {
            *self = Self::default();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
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
        for solute in [
            Solute::Nitrate,
            Solute::Phosphate,
            Solute::Pesticide(&properties),
        ] {
            let transport = |mm| mobile(solute, l, &p, mm, Pathway::Surface, 100., 5.);
            assert_eq!(transport(0.), 0.);
            assert!((0.0..=5.).contains(&transport(1e9)));
            if matches!(solute, Solute::Pesticide(_)) {
                assert!((transport(2.) - 0.0001).abs() < 1e-12);
            }
        }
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
}

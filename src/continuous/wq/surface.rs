//! Optional, per-OFE surface C and N balance. Physical cover loss sets
//! substrate supply. The faster fraction is depleted before the slower one.
use super::*;
use serde::Deserialize;

#[derive(Clone, Copy, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Composition {
    pub carbon_fraction: f64,
    pub nitrogen_fraction: f64,
    pub fast_c_fraction: f64,
    pub fast_n_fraction: f64,
    pub turnover_rate: Option<f64>,
}

impl Composition {
    pub fn validate(self) -> Result<()> {
        if !(0.0..=1.).contains(&self.carbon_fraction)
            || self.carbon_fraction == 0.
            || !(0.0..=1.).contains(&self.nitrogen_fraction)
            || self.carbon_fraction + self.nitrogen_fraction > 1.
            || !(0. < self.fast_c_fraction && self.fast_c_fraction < 1.)
            || !(0.0..=1.).contains(&self.fast_n_fraction)
            || self.turnover_rate.is_some_and(|r| !(0.0..=1.).contains(&r))
        {
            return Err("invalid denitrification.surface fractions or turnover rate".into());
        }
        Ok(())
    }
}

#[derive(Clone, Copy, Default)]
struct Mass {
    c: f64,
    n: f64,
}

impl Mass {
    fn drain(&mut self, fraction: f64) -> Self {
        let part = Self {
            c: self.c * fraction,
            n: self.n * fraction,
        };
        self.c -= part.c;
        self.n -= part.n;
        part
    }
}

impl std::ops::Add for Mass {
    type Output = Self;
    fn add(self, other: Self) -> Self {
        Self {
            c: self.c + other.c,
            n: self.n + other.n,
        }
    }
}

#[derive(Default)]
struct Day {
    opening: Mass,
    added: Mass,
    returned: Mass,
    removed: Mass,
    buried: Mass,
    processed: Mass,
    mineral: f64,
    active: f64,
    uptake: f64,
    turnover: f64,
    respiration: f64,
}

pub(super) struct Litter {
    composition: Composition,
    params: coupled::Parameters,
    fast: Mass,
    slow: Mass,
    pending: Mass,
    live_n: f64,
    unresolved_c: f64,
    day: Day,
}

pub(super) const HEADER: &str = "year,month,day,julian_day,ofe,area_ha,opening_c,opening_n,added_c,added_n,returned_c,returned_n,removed_c,removed_n,buried_c,buried_n,processed_c,processed_n,mineralized_n,active_transfer_n,immobilized_n,turnover_n,respired_c,fast_c,fast_n,slow_c,slow_n,pending_c,pending_n,live_c,live_n,unresolved_c,closing_c,closing_n,residual_c,residual_n";

impl Litter {
    pub fn new(composition: Composition, mut params: coupled::Parameters, dry: f64) -> Self {
        if let Some(rate) = composition.turnover_rate {
            params.turnover_rate = rate;
        }
        let mut litter = Self {
            composition,
            params,
            fast: Mass::default(),
            slow: Mass::default(),
            pending: Mass::default(),
            live_n: 0.,
            unresolved_c: 0.,
            day: Day::default(),
        };
        litter.add(dry, dry * composition.nitrogen_fraction);
        litter
    }

    fn stock(&self) -> Mass {
        self.fast
            + self.slow
            + self.pending
            + Mass {
                c: self.live_n * self.params.microbial_cn + self.unresolved_c,
                n: self.live_n,
            }
    }

    pub fn n(&self) -> f64 {
        self.stock().n
    }

    fn add(&mut self, dry: f64, n: f64) -> Mass {
        let c = dry * self.composition.carbon_fraction;
        let fast = Mass {
            c: c * self.composition.fast_c_fraction,
            n: n * self.composition.fast_n_fraction,
        };
        self.fast = self.fast + fast;
        self.slow = self.slow
            + Mass {
                c: c - fast.c,
                n: n - fast.n,
            };
        Mass { c, n }
    }

    pub fn return_shoots(&mut self, dry: f64, n: f64) {
        // Crop N is transferred from the plant, never inferred from dry mass.
        self.day.returned = self.add(dry, n);
    }

    fn decay(&mut self, fraction: f64) {
        if fraction == 0. {
            return;
        }
        let loss = (self.fast.c + self.slow.c) * fraction;
        let fast = self.fast.drain(if loss >= self.fast.c {
            1.
        } else {
            loss / self.fast.c
        });
        let rest = (loss - fast.c).max(0.);
        let slow = self.slow.drain(if fraction == 1. || rest >= self.slow.c {
            1.
        } else {
            rest / self.slow.c
        });
        self.pending = self.pending + fast + slow;
    }

    fn react(&mut self, activity: f64, n: &mut Species) {
        // Do not count weather twice. Cover decay already selected the
        // substrate. Wait for liquid, unfrozen soil before exchanging N.
        if activity <= 0. {
            return;
        }
        let p = self.params;
        let mass = std::mem::take(&mut self.pending);
        let top = &mut n.soil[0];
        let turnover = p.turnover_rate * activity * self.live_n;
        let (t, remaining) =
            coupled::immobilize(p, mass.c, mass.n, turnover, top.ammonium, top.mobile);
        let [no3, nh4] = p.supply(mass.n, turnover);
        let d = &mut self.day;
        d.processed = mass;
        d.turnover = turnover;
        d.respiration = t.respired_c;
        d.uptake = t.from_no3 + t.from_nh4;
        d.mineral = no3 + nh4;
        d.active = p.fresh_retained * mass.n + (1. - p.turnover_return) * turnover;
        self.live_n = (self.live_n - turnover) + d.uptake;
        self.unresolved_c += turnover * p.microbial_cn;
        top.active += d.active;
        top.mobile = remaining;
        top.ammonium = (top.ammonium + nh4) - t.from_nh4;
        n.flux.mineral += d.mineral;
        n.flux.immobilized += d.uptake;
    }

    pub fn events(
        &mut self,
        events: &[Residue],
        activity: f64,
        n: &mut Species,
        fractions: &[f64],
        residue: &mut [f64],
        carbon: &mut [carbon::Layer],
    ) {
        self.day = Day {
            opening: self.stock(),
            ..Day::default()
        };
        for event in events {
            use super::reaction::proportion;
            match *event {
                Residue::Decay(a, b) => self.decay(proportion((a - b) as f64, a as f64)),
                Residue::Remove(a, b) => {
                    let f = proportion((a - b) as f64, a as f64);
                    let m = self.fast.drain(f) + self.slow.drain(f);
                    self.day.removed = self.day.removed + m;
                    n.flux.removed += m.n;
                }
                Residue::Add(dry) => {
                    let dry = dry as f64 * 10000.;
                    let m = self.add(dry, dry * self.composition.nitrogen_fraction);
                    self.day.added = self.day.added + m;
                    n.flux.added += m.n;
                }
                Residue::Bury(a, b) => {
                    let f = proportion(b as f64, a as f64);
                    let m = self.fast.drain(f) + self.slow.drain(f);
                    self.day.buried = self.day.buried + m;
                    n.flux.burial += m.n;
                    for (i, &weight) in fractions.iter().enumerate() {
                        n.soil[i].fresh += m.n * weight;
                        // The soil reaction stores residue in 44%-C dry equivalents.
                        residue[i] += m.c * weight / coupled::RESIDUE_C;
                        if let Some(layer) = carbon.get_mut(i) {
                            layer.buried += m.c * weight;
                        }
                    }
                }
            }
        }
        self.react(activity, n);
        n.surface = self.n();
    }

    pub fn finish(&self, key: &str, out: Option<&mut BufWriter<File>>) -> Result<()> {
        let d = &self.day;
        let end = self.stock();
        let supply = d.opening + d.added + d.returned;
        let debits = d.removed + d.buried;
        let rc = supply.c - debits.c - d.respiration - end.c;
        let rn = supply.n + d.uptake - debits.n - d.mineral - d.active - end.n;
        let live_c = self.live_n * self.params.microbial_cn;
        let values = [
            d.opening.c,
            d.opening.n,
            d.added.c,
            d.added.n,
            d.returned.c,
            d.returned.n,
            d.removed.c,
            d.removed.n,
            d.buried.c,
            d.buried.n,
            d.processed.c,
            d.processed.n,
            d.mineral,
            d.active,
            d.uptake,
            d.turnover,
            d.respiration,
            self.fast.c,
            self.fast.n,
            self.slow.c,
            self.slow.n,
            self.pending.c,
            self.pending.n,
            live_c,
            self.live_n,
            self.unresolved_c,
            end.c,
            end.n,
        ];
        if values.iter().any(|x| !x.is_finite() || *x < 0.)
            || rc.abs() > 1e-12 * supply.c.max(1.)
            || rn.abs() > 1e-12 * (supply.n + d.uptake).max(1.)
        {
            return Err(format!("invalid surface balance at {key}, C {rc}, N {rn}").into());
        }
        if let Some(out) = out {
            write!(out, "{key}")?;
            for v in values.into_iter().chain([rc, rn]) {
                write!(out, ",{v:.16e}")?;
            }
            writeln!(out)?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const ASSAY: Composition = Composition {
        carbon_fraction: 0.422,
        nitrogen_fraction: 0.0145,
        fast_c_fraction: 0.39,
        fast_n_fraction: 0.71,
        turnover_rate: Some(0.022),
    };

    fn nitrogen() -> Species {
        Species {
            id: 1,
            soil: vec![Pool::default(); 2],
            plant: 0.,
            snow: [0.; 2],
            surface: 0.,
            stress: 1.,
            flux: Flux::default(),
            opening: 0.,
        }
    }

    #[test]
    fn composition_bounds() {
        ASSAY.validate().unwrap();
        for bad in [
            Composition {
                carbon_fraction: 0.,
                ..ASSAY
            },
            Composition {
                nitrogen_fraction: 0.6,
                ..ASSAY
            },
            Composition {
                fast_c_fraction: 1.,
                ..ASSAY
            },
            Composition {
                fast_c_fraction: 0.,
                ..ASSAY
            },
            Composition {
                fast_n_fraction: f64::NAN,
                ..ASSAY
            },
            Composition {
                turnover_rate: Some(-0.1),
                ..ASSAY
            },
        ] {
            assert!(bad.validate().is_err());
        }
    }

    #[test]
    fn ordered_management_and_shoot_return() {
        let mut l = Litter::new(ASSAY, Default::default(), 0.);
        let mut n = nitrogen();
        let mut dry = [0.; 2];
        let mut layers = [carbon::Layer::default(), carbon::Layer::default()];
        l.events(
            &[
                Residue::Add(1.),
                Residue::Remove(1., 0.75),
                Residue::Bury(0.75, 0.5),
            ],
            1.,
            &mut n,
            &[0.25, 0.75],
            &mut dry,
            &mut layers,
        );
        assert_eq!(n.flux.removed, 36.25);
        assert_eq!(n.flux.burial, 72.5);
        assert_eq!(n.surface, 36.25);
        for i in 0..2 {
            let weight = [0.25, 0.75][i];
            assert_eq!(n.soil[i].fresh, 72.5 * weight);
            assert_eq!(layers[i].buried, 2110. * weight);
            assert_eq!(dry[i], 2110. * weight / coupled::RESIDUE_C);
        }
        l.return_shoots(100., 3.);
        assert_eq!(l.n(), 39.25);
        l.finish("management", None).unwrap();
    }

    #[test]
    fn frozen_loss_waits_for_thaw_and_growth_is_donor_limited() {
        let mut l = Litter::new(
            Composition {
                nitrogen_fraction: 0.,
                ..ASSAY
            },
            Default::default(),
            100.,
        );
        let mut n = nitrogen();
        n.soil[0].ammonium = 0.2;
        n.soil[0].mobile = 0.3;
        l.events(
            &[Residue::Decay(1., 0.5), Residue::Remove(0.5, 0.)],
            0.,
            &mut n,
            &[],
            &mut [],
            &mut [],
        );
        assert_eq!(l.fast.c + l.slow.c, 0.);
        assert!((l.pending.c - 21.1).abs() < 1e-13);
        assert_eq!(l.live_n, 0.);
        l.finish("frozen", None).unwrap();
        l.events(&[], 1., &mut n, &[], &mut [], &mut []);
        assert_eq!(n.soil[0].mobile + n.soil[0].ammonium, 0.);
        assert_eq!(l.live_n, 0.5);
        assert!((l.day.respiration - 17.1).abs() < 1e-13);
        l.finish("thaw", None).unwrap();
        l.events(&[], 0.5, &mut n, &[], &mut [], &mut []);
        assert_eq!(l.day.turnover, 0.0055);
        assert_eq!(l.unresolved_c, 0.044);
        l.finish("turnover", None).unwrap();
    }

    #[test]
    fn coppens_surface_schedules() {
        // 20261212_surface_residue/scores.csv, surface/nds_first.
        check_column(
            [
                (0.843, 71.417949, 9.42),
                (0.792, 62.133333, 12.48),
                (0.738, 52.302564, 15.72),
            ],
            9.774118,
        );
        let third = 0.64_f32.cbrt();
        check_column(
            [
                (third, 74.835757, 8.293567),
                (third * third, 53.149870, 15.440747),
                (0.64, 34.461538, 21.6),
            ],
            10.510052,
        );
    }

    fn check_column(schedule: [(f32, f64, f64); 3], gain: f64) {
        // Masses scale uniformly to mg per kg of soil in this column.
        let mut l = Litter::new(ASSAY, Default::default(), 2300.);
        let mut n = nitrogen();
        n.soil[0].mobile = 10.;
        let mut respired = 0.;
        let mut prev = 1_f32;
        for ((end, coarse, resp), (obs_n, obs_c)) in
            schedule
                .into_iter()
                .zip([(55.9, 9.1), (51.2, 12.9), (43.1, 18.4)])
        {
            let start = prev;
            for i in 1..=21 {
                let next = start + (end - start) * (i as f32 / 21.);
                n.soil[0].mobile += 0.1;
                l.events(
                    &[Residue::Decay(prev, next)],
                    1.,
                    &mut n,
                    &[],
                    &mut [],
                    &mut [],
                );
                l.finish("column", None).unwrap();
                respired += l.day.respiration;
                prev = next;
            }
            let remaining = 100. * (l.fast.n + l.slow.n) / (2300. * 0.0145);
            let mineralized = 100. * respired / (2300. * 0.422);
            assert!((remaining - coarse).abs() < 1e-4 && (remaining / obs_n - 1.).abs() <= 0.5);
            assert!((mineralized - resp).abs() < 1e-4 && (mineralized / obs_c - 1.).abs() <= 0.5);
        }
        let mineral = n.soil[0].mobile + n.soil[0].ammonium - 10.;
        assert!((mineral - gain).abs() < 1e-4 && (mineral / 10.7 - 1.).abs() <= 0.5);
    }
}

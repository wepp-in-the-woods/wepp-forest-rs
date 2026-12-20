//! R3 exchange from r3-candidate a250ab3, docs/work-packages/20261217_carryover/implicit.rs.
//! Use one fixed substrate reserve and two implicit sediment updates
//! within the accepted MC4 interval. Shear stresses are in lbf/ft².
use super::*;

fn drive(shear: f64, threshold: f64, substrate_critical: f64) -> f64 {
    let excess = (shear - threshold).max(0.);
    // A bed with no critical stress supplies no reference velocity.
    // Preserve linear excess shear in that case rather than fitting a floor.
    if substrate_critical == 0. {
        return excess;
    }
    // sqrt(excess / rho) divided by sqrt(substrate_critical / rho).
    excess * (excess / substrate_critical).sqrt()
}

// Vertical mixing time in seconds, estimated from flow depth and shear velocity.
fn mixing_time_s(g: &Geometry, flow: f32, tau: f64) -> f64 {
    use crate::channel_capacity::WS18_MSDH2O;
    f64::from(g.normal_depth(flow)) * 3.281 / (tau / WS18_MSDH2O).sqrt()
}

// Transfer from the upstream boundary and from uniform pickup along the reach.
// Keep the original effective fall velocity and turbulent suspension correction.
fn passage(fall: f64, area: f64, q: f64, shear: f64) -> (f64, f64) {
    use crate::channel_capacity::WS18_MSDH2O;
    const KAPPA: f64 = 0.4;
    if fall == 0. || area == 0. {
        return (1., 1.);
    }
    let mixing = KAPPA * (shear / WS18_MSDH2O).sqrt();
    let x = (area / q) * fall * (fall / (fall + mixing));
    if x == 0. {
        return (1., 1.);
    }
    ((-x).exp(), -(-x).exp_m1() / x)
}

// One mapped section per reach. The external inputs are passed exactly once.
// All amounts are kg over this step. For the uptake-limited solution choose s
// so sum(A_k/(s+p_k)) = allowance. s is the reciprocal of fractional turnover.
// For mixing-limited supply use s = T/dt and solve the fresh residual directly.
fn allocate<const C: usize>(
    bed: [f64; C],
    returning: [f64; C],
    pass: [f64; C],
    minimum: f64,
    demand: f64,
    bare: f64,
    stock: f64,
) -> (f64, f64) {
    if demand == 0. {
        return (f64::INFINITY, bare.min(stock));
    }
    let fresh = (bare - demand).max(0.).min(stock);
    let supply = std::array::from_fn::<_, C, _>(|k| bed[k] + fresh * returning[k]);
    let sum = supply.iter().sum::<f64>();
    // 0 <= p <= 1 brackets the monotone scalar equation.
    let mut s = minimum.max(sum / demand - 1.);
    let hi = (sum / demand).max(s);
    loop {
        let mut rate = 0.;
        let mut slope = 0.;
        for k in 0..C {
            let inv = 1. / (s + pass[k]);
            rate += supply[k] * inv;
            slope += supply[k] * inv * inv;
        }
        if s == minimum && rate <= demand {
            let mut old = 0.;
            let mut new = 0.;
            for k in 0..C {
                old += bed[k] / (s + pass[k]);
                new += returning[k] / (s + pass[k]);
            }
            return (s, ((bare - old).max(0.) / (1. + new)).min(stock));
        }
        if (rate - demand).abs() <= 16. * f64::EPSILON * demand || rate < demand {
            return (s, fresh);
        }
        let trial = (s + (rate - demand) / slope).min(hi);
        if trial <= s {
            return (s, fresh);
        }
        s = trial;
    }
}

// The flow and reach properties fix these coefficients before any sediment
// arrives. The moving load and available bed are still updated in step order.
pub(in crate::channel::interval) struct WetStep<const C: usize> {
    base: f64,
    demand: f64,
    minimum: f64,
    initial: f64,
    coeff: [(f64, f64); C],
    local: [f64; C],
    mix: [f64; C],
    returns: [f64; C],
    scale: f64,
    capacity: crate::channel_capacity::TransportCapacity<C>,
}

impl<const C: usize> Inventory<C>
where
    [Load; C]: Default,
    [Stored; C]: Default,
{
    pub(in crate::channel::interval) fn hydraulics(
        &self,
        bed: &Bed,
        g: &Geometry,
        flow: f32,
        critical: f64,
        bare: f64,
        p: &[(f64, f64, f64, f64); C],
    ) -> Result<Option<WetStep<C>>, &'static str> {
        if !flow.is_finite() {
            return Err("invalid channel flow or sediment load");
        }
        if flow <= 0. {
            return Ok(None);
        }
        let q = f64::from(flow * CHANNEL_FT3_PER_M3);
        let (width, tau) = sediment_section(
            q,
            f64::from(g.slope).atan().sin(),
            critical,
            bare,
            f64::from(g.rough),
            bed.bottom[1],
            false,
        );
        let area = width * f64::from(g.length) * 3.281;
        let dt = f64::from(DT) / UPDATES as f64;
        let factor = bed.erodibility * area * KG_PER_LB * dt;
        let base = factor * (tau - critical).max(0.);
        let (pickup, settling) = self.response.factors(tau, critical);
        let demand = self.parameters.release_share
            * (factor * drive(tau, critical * self.response.loose_critical_ratio, critical))
            * pickup;
        if !(area.is_finite()
            && area > 0.
            && tau.is_finite()
            && tau >= 0.
            && demand.is_finite()
            && demand >= 0.
            && base.is_finite()
            && base >= 0.)
        {
            return Err("invalid R3 shear, area or pickup demand");
        }
        let minimum = if demand > 0. {
            mixing_time_s(g, flow, tau) / dt
        } else {
            1.
        };
        // Same dry bulk density as Forest DCAP. A fixed bottom footprint
        // gives a finite substrate supply independent of wetted width.
        const BULK_DENSITY_LB_FT3: f64 = 96.;
        let initial = bed.depth_ft[1]
            * bed.bottom[1]
            * f64::from(g.length)
            * 3.281
            * BULK_DENSITY_LB_FT3
            * KG_PER_LB;
        if !(initial.is_finite() && minimum.is_finite() && minimum > 0.) {
            return Err("invalid R3 erodible reserve or mixing time");
        }
        let coeff =
            p.map(|grain| passage(grain.3, self.parameters.settling * settling * area, q, tau));
        let local = coeff.map(|x| x.1);
        let sum = p.iter().map(|x| x.2).sum::<f64>();
        if !(sum.is_finite()
            && sum > 0.
            && p.iter().all(|x| x.2 >= 0. && x.3 >= 0. && x.3.is_finite())
            && coeff
                .iter()
                .all(|&(a, b)| (0.0..=1.).contains(&a) && (0.0..=1.).contains(&b)))
        {
            return Err("invalid R3 particle composition or settling");
        }
        let mix = p.map(|x| x.2 / sum);
        let returns = std::array::from_fn(|k| mix[k] * (1. - local[k]));
        let scale = width * dt * KG_PER_LB;
        let capacity =
            crate::channel_capacity::TransportCapacity::new(tau, &p.map(|x| x.0), &p.map(|x| x.1));
        Ok(Some(WetStep {
            base,
            demand,
            minimum,
            initial,
            coeff,
            local,
            mix,
            returns,
            scale,
            capacity,
        }))
    }

    #[cfg(test)]
    pub(super) fn step(
        &mut self,
        bed: &Bed,
        incoming: [Load; C],
        g: &Geometry,
        flow: f32,
        critical: f64,
        bare: f64,
        p: &[(f64, f64, f64, f64); C],
    ) -> Result<[ExchangeRow; C], Box<dyn Error>> {
        let hydraulics = self.hydraulics(bed, g, flow, critical, bare, p)?;
        let mut rows = [ExchangeRow::default(); C];
        self.exchange(&incoming, hydraulics.as_ref(), &mut rows)?;
        Ok(rows)
    }

    pub(super) fn exchange(
        &mut self,
        incoming: &[Load; C],
        hydraulics: Option<&WetStep<C>>,
        rows: &mut [ExchangeRow; C],
    ) -> Result<(), Box<dyn Error>> {
        if !incoming.iter().all(|m| m.valid()) {
            return Err("invalid channel flow or sediment load".into());
        }
        let mut loose = self.loose;
        let Some(hydraulics) = hydraulics else {
            // With no throughflow, any load left after water retention settles.
            for (k, row) in rows.iter_mut().enumerate() {
                let opening = loose[k];
                let deposited = incoming[k].stored();
                let mut closing = opening;
                closing.add(deposited);
                row.deposited = deposited;
                row.closing = closing;
            }
            return self.accept(incoming, rows, self.cut_kg);
        };
        let mut cut = self.cut_kg;
        let &WetStep {
            base,
            demand,
            minimum,
            initial,
            coeff,
            local,
            mix,
            returns,
            scale,
            ref capacity,
        } = hydraulics;
        if !(initial >= cut) {
            return Err("invalid R3 erodible reserve or mixing time".into());
        }
        let mut remaining = *incoming;
        for left in (1..=UPDATES).rev() {
            // Divide what is left at each call so subnormal inputs are not
            // rounded to the same half twice.
            let each = if left == 1 {
                remaining
            } else {
                std::array::from_fn(|k| {
                    let (portion, rest) = remaining[k].split(1. / left as f64);
                    remaining[k] = rest;
                    portion
                })
            };
            let mut direct = [Load::default(); C];
            let mut held = [Stored::default(); C];
            for k in 0..C {
                let mut head = each[k];
                let side = head.side;
                head.hill -= side;
                head.side = 0.;
                let (mut out, mut dep) = head.split(coeff[k].0);
                out.hill += side * local[k];
                dep.hill += side * (1. - local[k]);
                direct[k] = out;
                held[k] = dep.stored();
            }

            let before: [f64; C] = std::array::from_fn(|k| loose[k].total() + held[k].total());
            let (s, fresh) = allocate(before, returns, local, minimum, demand, base, initial - cut);
            cut = (cut + fresh).min(initial);
            let flux = std::array::from_fn(|k| {
                let released = (before[k] + fresh * returns[k]) / (s + local[k]);
                (each[k].total() + released + fresh * mix[k]) / scale
            });
            let cap = capacity.for_load(&flux);
            for k in 0..C {
                let r = &mut rows[k];
                let new = fresh * mix[k];
                let mut mobile = direct[k];
                mobile.channel += new * local[k];
                let mut dep = held[k];
                dep.stored_channel += new * (1. - local[k]);
                let mut pool = loose[k];
                pool.add(dep);
                let inv = 1. / (s + local[k]);
                let released = pool.scale(inv);
                let pass = local[k] * inv;
                let (carried, mut retained) = pool.split(pass.min(1.));
                mobile.stored_hill += carried.stored_hill;
                mobile.stored_channel += carried.stored_channel;
                // Capacity rejects join closing storage after this substep.
                let limit = cap[k] * scale;
                let fraction = if mobile.total() > limit {
                    limit / mobile.total()
                } else {
                    1.
                };
                if self.trace_pollutants || self.sources.is_some() {
                    r.transfer.head = coeff[k].0;
                    r.transfer.side = local[k];
                    r.transfer.updates[UPDATES - left] = (pass.min(1.), fraction);
                }
                let (sent, rejected) = mobile.split(fraction);
                retained.add(rejected.stored());
                dep.add(released.scale(1. - local[k]));
                dep.add(rejected.stored());
                #[expect(
                    clippy::manual_range_contains,
                    reason = "Evaluate both bounds without short-circuiting"
                )]
                if !((limit <= f64::MAX)
                    & (limit >= 0.)
                    & retained.valid()
                    & sent.valid()
                    & released.valid())
                {
                    return Err(format!("invalid R3 exchange in class {}", k + 1).into());
                }
                loose[k] = retained;
                r.closing = retained;
                r.fresh += new;
                r.released.add(released);
                r.outgoing.add(sent);
                r.deposited.add(dep);
            }
        }
        self.accept(incoming, rows, cut)
    }

    // Commit only after both substeps balance by particle class and origin.
    fn accept(
        &mut self,
        incoming: &[Load; C],
        rows: &[ExchangeRow; C],
        cut: f64,
    ) -> Result<(), Box<dyn Error>> {
        for (k, r) in rows.iter().enumerate() {
            let incoming = incoming[k].stored();
            let out = r.outgoing.stored();
            for (a, b) in [
                (
                    self.loose[k].stored_hill + incoming.stored_hill,
                    r.closing.stored_hill + out.stored_hill,
                ),
                (
                    self.loose[k].stored_channel + incoming.stored_channel + r.fresh,
                    r.closing.stored_channel + out.stored_channel,
                ),
            ] {
                // Split, scale, mix and sum both pathways per origin.
                const SPACINGS: u64 = (16 * UPDATES) as u64;
                let relative = SPACINGS as f64 * (f64::EPSILON * a.max(b));
                let delta = (a - b).abs();
                // Preserve the absolute floor of SPACINGS times the smallest
                // subnormal. For nonnegative binary64, the first bit patterns
                // count spacings from zero. This avoids subnormal multiplication
                // on every balanced zero without flushing tiny loads to zero.
                if !a.is_finite()
                    || !b.is_finite()
                    || (delta > relative && delta.to_bits() > SPACINGS)
                {
                    return Err(format!("class {} R3 imbalance {a} vs {b} kg", k + 1).into());
                }
            }
        }
        self.loose = rows.each_ref().map(|r| r.closing);
        self.cut_kg = cut;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::{allocate, drive, passage};

    #[test]
    fn origin_balance_preserves_absolute_and_relative_roundoff_limits() {
        use super::{ExchangeRow, Inventory, Load, UPDATES};
        let bound = (16 * UPDATES) as u64;
        let accepts = |input, output| {
            let mut stock = Inventory::<1>::default();
            let mut row = ExchangeRow::default();
            row.outgoing.hill = output;
            let incoming = Load {
                hill: input,
                ..Default::default()
            };
            stock.accept(&[incoming], &[row], 0.).is_ok()
        };
        for n in [0, bound - 1, bound, bound + 1] {
            let tiny = f64::from_bits(n);
            assert_eq!(accepts(tiny, 0.), n <= bound);
            assert_eq!(accepts(0., tiny), n <= bound);
            assert_eq!(accepts(1., f64::from_bits(1_f64.to_bits() + n)), n <= bound);
        }
        assert!(!accepts(f64::INFINITY, f64::INFINITY));
        assert!(!accepts(f64::NAN, 0.));
    }

    #[test]
    fn mixing_limits_turnover_and_returns_are_counted_once() {
        // 3 kg loose, T = dt, half of each lift returns. The remaining
        // fresh allowance solves fresh + (3 + fresh/2)/(1 + 1/2) = 6.
        let (s, fresh) = allocate([3.], [0.5], [0.5], 1., 8., 6., 10.);
        assert_eq!(s, 1.);
        assert_eq!(fresh, 3.);
        assert_eq!(allocate([3.], [0.5], [0.5], 1., 8., 6., 2.), (1., 2.));
        // Stock-rich solution: 12/(s+1/2) = 4. The rest goes to fresh erosion.
        let (s, fresh) = allocate([12.], [0.], [0.5], 1., 4., 6., 10.);
        let released = 12. / (s + 0.5);
        assert!((released - 4.).abs() <= 16. * f64::EPSILON * 4.);
        assert_eq!(fresh, 2.);
    }

    #[test]
    fn reach_passage_integrates_distinct_head_and_distributed_sources() {
        assert_eq!(passage(0., 1., 1., 0.), (1., 1.));
        assert_eq!(passage(1., 0., 1., 1.), (1., 1.));
        let (head, local) = passage(0.01, 100., 1., 0.);
        assert_eq!(head, (-1.0_f64).exp());
        assert_eq!(local, 1. - head);
        let mixed = passage(0.01, 100., 1., 0.2);
        assert!(mixed.0 > head && mixed.1 > local && mixed.1 < 1.);
    }

    #[test]
    fn onset_has_no_jump_at_the_release_threshold() {
        let substrate = 1.0_f64;
        for threshold in [substrate, substrate / 16.] {
            assert_eq!(drive(threshold.next_down(), threshold, substrate), 0.);
            assert_eq!(drive(threshold, threshold, substrate), 0.);
            let just_above = drive(threshold.next_up(), threshold, substrate);
            let linear = threshold.next_up() - threshold;
            assert!(just_above > 0. && just_above < linear);
            assert_eq!(just_above * just_above * substrate, linear.powi(3));
        }
    }

    #[test]
    fn changing_stress_units_scales_the_output_only_once() {
        for scale in [0.125, 1., 19., 64.] {
            // At one-quarter, one and four times the reference excess,
            // the predicted multipliers are one-half, one and two.
            for (shear, expected) in [(1.25, 0.125), (2., 1.), (5., 8.)] {
                assert_eq!(drive(scale * shear, scale, scale), scale * expected);
            }
        }
    }

    #[test]
    fn concentrated_and_persistent_flows_with_equal_excess_impulse() {
        // Compare potential release under fixed area, erodibility and
        // abundant stock. Both sequences span sixteen routing intervals.
        let dt = 600.;
        let critical = 1.;
        let persistent = [1.25; 16];
        let mut burst = [0.; 16];
        burst[0] = 5.;
        let integral = |series: [f64; 16], nonlinear: bool| {
            series
                .into_iter()
                .map(|tau| {
                    let stress = if nonlinear {
                        drive(tau, critical, critical)
                    } else {
                        (tau - critical).max(0.)
                    };
                    dt * stress
                })
                .sum::<f64>()
        };
        assert_eq!(integral(burst, false), integral(persistent, false));
        assert_eq!(integral(persistent, true), 1200.);
        assert_eq!(integral(burst, true), 4800.);
        // Uniform exposure is invariant to subdivision before stock caps.
        assert_eq!(
            integral(persistent, true),
            32. * (dt / 2.) * drive(1.25, critical, critical)
        );
    }

    #[test]
    fn mobile_classes_can_move_below_substrate_onset_without_singular_gain() {
        // A particle threshold of 1/16 and shear of 5/16 give 1/4
        // excess. Only the substrate defines the reference stress.
        let substrate = 1.;
        assert_eq!(drive(5. / 16., substrate, substrate), 0.);
        assert_eq!(drive(5. / 16., 1. / 16., substrate), 1. / 8.);
        assert_eq!(drive(0.25, 0., substrate), 1. / 8.);
        assert_eq!(drive(0., 0., substrate), 0.);
    }

    #[test]
    fn zero_reference_recovers_linear_excess_for_both_thresholds() {
        assert_eq!(drive(0., 0., 0.), 0.);
        assert_eq!(drive(1., 0., 0.), 1.);
        assert_eq!(drive(1., 0.25, 0.), 0.75);
        assert_eq!(drive(0.25, 1., 0.), 0.);
    }
}

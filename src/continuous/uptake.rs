//! Forest EVAPPM and SWU.
use super::{
    DISTRIBUTED, Depth,
    plant::Plant,
    portable::{exp, pow},
    soil::Layer,
};
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;
/// Post-growth balance. ET and remaining canopy storage are in metres.
pub(super) struct PlantWaterUse {
    pub et: Depth,
    pub carry: Depth,
    pub stress: f32,
}

pub(super) fn evaporation(
    plant: &Plant,
    day: &Day,
    elev: f32,
    radpot_ly: f32,
    kcb: f32,
    rawp: f32,
    resint: Depth,
    layers: &mut [Layer],
) -> (Depth, Depth) {
    let (hi, lo) = (day.tmax as f32, day.tmin as f32);
    let t = (hi + lo) / 2.;
    let saturation = |v: f32| exp(17.27 * v / (v + 237.3));
    let vapor = |v: f32| 0.6108 * saturation(v);
    let ed = vapor(day.tdpt as f32);
    let ee = (vapor(hi) + vapor(lo)) / 2.;
    let ra = day.rad as f32 / 23.9;
    let rso = radpot_ly / 23.9;
    let rbo = (0.34 - 0.14 * ed.sqrt()) * 4.9e-9 * ((hi + 273.2).powi(4) + (lo + 273.2).powi(4))
        / 2.
        * (1.35 * ra / rso - 0.35);
    let wind = day.vwind as f32 * 4.87 / (67.8f32 * 10. - 5.42).ln();
    let dlt = 4098. / (t + 237.3).powi(2) * 0.6108 * saturation(t);
    let gma = 0.000665 * (101.3 * pow(1. - 0.0065 * elev / 293., 5.26));
    let eto = (0.408 * dlt * (ra * 0.77 - rbo) + gma * (900. / (t + 273.)) * (ee - ed) * wind)
        / (dlt + gma * (1. + 0.34 * wind));
    let adjust =
        (0.04 * (wind - 2.) - 0.004 * (ed / vapor(hi) * 100. - 45.)) * pow(plant.height / 3., 0.3);
    let kcbadj = if plant.lai > 0. && (layers.is_empty() || plant.root > 0.) {
        kcb + adjust
    } else {
        0.
    };
    let shade = exp(-0.45 * plant.lai);
    let etke = if kcbadj > 0. { kcbadj * shade } else { 1.2 };
    let Some(l) = layers.first() else {
        // Retain canopy demand without any mineral withdrawal.
        return (
            eto as Depth * (kcbadj as Depth * (1. - shade as Depth)) * 0.001,
            resint,
        );
    };
    // EVAPPM integrates the top 100 mm. Keep the thickness factors
    // separate even when the first layer spans exactly this depth.
    const EPDP: Depth = 0.1;
    let (eto, kcbadj, shade, etke, rawp) = (
        eto as Depth,
        kcbadj as Depth,
        shade as Depth,
        etke as Depth,
        rawp as Depth,
    );
    let tew = 1000. * (l.theta_fc as Depth - 0.3 * l.wp as Depth) * EPDP;
    let rew = (57.856 * (l.theta_fc as Depth - l.wp as Depth) + 0.280) * EPDP / EPDP;
    let wfevp = 1000. * (l.st * EPDP / l.dz as Depth + 0.7 * l.wp as Depth * EPDP);
    let kr = if tew - wfevp <= rew {
        1.
    } else {
        (wfevp / (tew - rew)).powi(2)
    };
    let mut taw = 0.;
    let mut wf = 0.;
    let mut top = 0.;
    for l in layers.iter() {
        let dz = (plant.root as Depth - top).min(l.dz as Depth);
        taw += 1000. * (l.theta_fc as Depth - l.wp as Depth) * dz;
        if top + l.dz as Depth >= plant.root as Depth {
            // Complete the root-zone sum with a partial terminal layer.
            wf += l.st * 1000. * dz / l.dz as Depth;
            break;
        }
        wf += 1000. * l.st;
        top += l.dz as Depth;
    }
    let raw = (rawp + 0.04 * (5. - kcbadj * eto)) * taw;
    let deficit = taw - raw;
    let ks = if deficit <= 0. || taw - wf <= raw {
        1.
    } else {
        wf / deficit
    };
    let ep = eto * ks * (kcbadj * (1. - shade)) * 0.001;
    let pot = eto * etke * 0.001;
    let es = if pot > resint {
        let ke = (etke * kr).min(
            exp(-0.5 * ((plant.standing + plant.residue) + 0.1)) as Depth * (1.2 + adjust) as Depth,
        );
        ke * (pot - resint) / etke + resint
    } else {
        pot
    };
    let draw = (es - resint).min(layers[0].st);
    layers[0].st -= draw;
    (ep, draw + resint)
}
// Forest WATBAL and WATBAL_HOURLY after growth. SWU defines
// stress as uptake / root demand, or 1 when there is no demand.
pub(super) fn water_use(
    plant: &Plant,
    layers: &mut [Layer],
    ep: Depth,
    intercepted: Depth,
    crop_tolerance: f64,
) -> PlantWaterUse {
    if layers.is_empty() || ep <= 0. || plant.root <= 0. {
        // WATBAL clears PINTLV before dispatch. Only a wet canopy
        // enters the interception balance when SWU is bypassed.
        let (et, carry) = if intercepted > 0. {
            (ep.min(intercepted), (intercepted - ep).max(0.))
        } else {
            (0., 0.)
        };
        return PlantWaterUse {
            et,
            carry,
            stress: 1.,
        };
    }

    let carry = (intercepted - ep).max(0.);
    let demand = (ep - intercepted).max(0.);
    let (uptake, stress) = if demand > 0. {
        let tolerance = if crop_tolerance <= 0. {
            0.25
        } else {
            (crop_tolerance as Depth).clamp(0.1, 0.4)
        };
        let actual = uptake(plant, layers, demand, tolerance);
        (actual, actual / demand)
    } else {
        (0., 1.)
    };
    PlantWaterUse {
        et: uptake + intercepted - carry,
        carry,
        stress: stress as f32,
    }
}

pub(super) fn uptake(plant: &Plant, layers: &mut [Layer], ep: Depth, tolerance: Depth) -> Depth {
    if ep <= 0. {
        return 0.;
    }
    let mut used = 0.;
    let mut z = 0.;
    for l in layers {
        z += l.dz as Depth;
        let target =
            (1. - super::math::exp(-3.065 * z.min(plant.root as Depth) / plant.root as Depth)) * ep
                / 0.953346;
        // SWU scales the unmet demand before dividing by the stress threshold.
        let limit = tolerance * l.ul as Depth;
        let mut draw = target - used;
        if l.st < limit {
            draw = draw * l.st / limit;
        }
        draw = draw.min(l.st);
        if draw < 1e-10 {
            draw = 0.;
        }
        l.st -= draw;
        if !DISTRIBUTED && l.st < super::TRACE_STOCK_M as Depth {
            l.st = 0.;
        }
        used += draw;
        if z >= plant.root as Depth {
            break;
        }
    }
    used
}

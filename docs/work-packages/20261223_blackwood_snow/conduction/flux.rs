// Isolated Blackwood experiment. One persistent ice inventory, one temperature.
// Effective conductance makes the one-pole response match a surface-temperature
// step over one hour in an initially uniform slab with an insulated base.
use std::f64::consts::PI;
const CONDUCTIVITY: f64 = 0.24; // W/(m K), Essery (2015), table 2
const HEAT_CAPACITY: f64 = 2100.; // J/(kg K), same as ../compaction/thermal.rs

fn log_retention(fo: f64) -> f64 {
    // For short exposures the first reflected image is O(exp(-1/Fo)).
    // Use the semi-infinite integral when it is below double precision.
    if fo <= -1. / f64::EPSILON.ln() {
        return (-(2. * (fo / PI).sqrt())).ln_1p();
    }
    // Factor out the slowest mode to avoid underflow for thin snow.
    let a = PI * PI * fo / 4.;
    let mut relative = 1.;
    let mut n = 3.;
    loop {
        let weight = (-a * (n * n - 1.)).exp() / (n * n);
        if weight < f64::EPSILON {
            break;
        }
        relative += weight;
        n += 2.;
    }
    (8. / (PI * PI) * relative).ln() - a
}

fn conductance(ice: f64, depth: f64) -> f64 {
    let fo = CONDUCTIVITY * SECONDS_H / (WATER_KG_M3 * ice * HEAT_CAPACITY * depth);
    -CP_OVER_L * ice * log_retention(fo)
}

#[derive(Debug, Default, Clone, Copy)]
struct Flux {
    phase: Phase,
    contact: f64,  // heat entering from atmosphere in m melt-equivalent
    returned: f64, // part of surface melt that refreezes on passage
    g: f64,
    ripe: f64,  // time at a melting surface before depletion
    skin: f64,  // diagnostic end surface before liquid contact
    inner: f64, // ice at end of exposure before liquid contact
}

// As in the bulk trial, equilibrate arrivals, use the closing phase to
// shorten the settled volume, then release all remaining liquid.
fn surface(
    pack: Inventory,
    start: f64,
    settle: Depth,
    snow: Depth,
    rain: Depth,
    met: Forcing,
) -> Flux {
    let mut out = Flux::default();
    let p = &mut out.phase;
    p.ice = pack.ice as f64 + snow as f64;
    p.liquid = rain as f64;
    if p.ice == 0. {
        p.excess = met.rain_heat;
        return out;
    }
    let mixing =
        CP_OVER_L * (pack.ice as f64 * start + snow as f64 * met.air.min(0.)) + met.rain_heat;
    p.transfer(mixing);
    p.excess = (mixing - p.melt).max(0.);
    let cold = (-(mixing + p.freeze)).max(0.);
    let (q, k) = (met.dry, met.slope);
    if p.ice == 0. {
        p.unused = q;
        return out;
    }
    let mut duration = 1.;
    if q < 0. && p.liquid > 0. {
        let freeze = p.liquid.min(-q);
        p.transfer(-freeze);
        out.contact = -freeze;
        duration -= freeze / -q;
        if duration == 0. {
            return out;
        }
    }
    let mass = CP_OVER_L * p.ice;
    let initial = -cold / mass;
    // Use settled, mixed geometry after precipitation and any initial freeze.
    let depth = pack
        .update(*p, snow, snow * FRESH_VOLUME, rain, settle, 0.)
        .pack
        .depth;
    let g = conductance(p.ice, depth as f64);
    out.g = g;
    let tau = mass * (1. / k + 1. / g);
    // Below freezing the zero-mass surface balances atmospheric and
    // conductive heat. It reaches 0 C when the interior reaches -q/g.
    let warm = if q <= 0. {
        duration
    } else {
        let target = -q / g;
        if initial >= target {
            0.
        } else {
            (tau * ((target - initial) / (q / k - target)).ln_1p()).min(duration)
        }
    };
    p.cold_h = warm;
    let at_surface = duration - warm;
    let middle = if warm == 0. {
        initial
    } else if at_surface > 0. {
        -q / g
    } else {
        (initial + (q / k - initial) * -(-warm / tau).exp_m1()).min(0.)
    };
    // Surface at 0 C. The remaining bulk warms exponentially. Sensible
    // heat for the mass removed at its final bulk temperature must also
    // be paid before exporting liquid at the reference temperature.
    let rise = -middle * -(-g * at_surface / mass).exp_m1();
    let temp = (middle + rise).min(0.);
    let supplied = q * at_surface;
    let for_melt = (supplied - mass * rise).max(0.);
    let cost = 1. - CP_OVER_L * temp;
    let limit = p.ice * cost;
    p.unused = (for_melt - limit).max(0.);
    let m = if for_melt >= limit {
        p.ice
    } else {
        for_melt / cost
    };
    p.transfer(m);
    p.temp = if p.ice > 0. { temp } else { 0. };
    out.inner = p.temp;
    out.skin = if at_surface > 0. {
        0.
    } else {
        ((q + g * temp) / (k + g)).min(0.)
    };
    out.ripe = if q > 0. {
        (at_surface - p.unused / q).max(0.)
    } else {
        0.
    };
    out.contact += mass * (middle - initial) + supplied - p.unused;
    out
}

impl Flux {
    fn equilibrate(mut self) -> Self {
        let p = &mut self.phase;
        let debt = -CP_OVER_L * p.ice * p.temp;
        let freeze = p.liquid.min(debt);
        if freeze > 0. {
            p.transfer(-freeze);
            p.temp = -(debt - freeze) / (CP_OVER_L * p.ice);
            self.returned = freeze;
        }
        self
    }
}

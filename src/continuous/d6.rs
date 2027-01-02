//! D6 competing drainage. See docs/work-packages/20261227_subsurface_hydrology/
//! d4 (time integration), d5_integrated (face bound) and d6 (field geometry).
//! Depths are metres over local OFE area. Only volumes cross OFE boundaries.
use super::Flow;

// The first 200 mm cell is split in two. Profile depth is capped at 1,800 mm.
pub(super) const MAX_LAYERS: usize = 10;
pub(super) type Layers = [f64; MAX_LAYERS];
// First tested resolution meeting the 0.01 mm six-hour pulse budget.
const STEPS: usize = 8;

// W is signed liquid relative to the mobile threshold. Negative W must
// fill before either loss starts. Input and capacities are depths/hour.
pub(super) fn losses(
    mut w: f64,
    input: f64,
    mut dt: f64,
    kv: f64,
    kh: f64,
    v_max: f64,
    h_max: f64,
) -> (f64, f64) {
    if w < 0.0 {
        if w + input * dt <= 0.0 {
            return (0., 0.);
        }
        dt += w / input;
        w = 0.;
    }
    let mut v = 0.;
    let mut h = 0.;
    let cut = |k: f64, c: f64| if k > 0. { c / k } else { f64::INFINITY };
    let a = cut(kv, v_max);
    let b = cut(kh, h_max);
    let rising = input > (kv * w).min(v_max) + (kh * w).min(h_max);
    // Monotone trajectory. Each cap can be crossed at most once.
    for _ in 0..3 {
        let capped = |x: f64| w > x || (w == x && rising);
        let (dv, cv) = if capped(a) { (0., v_max) } else { (kv, 0.) };
        let (dh, ch) = if capped(b) { (0., h_max) } else { (kh, 0.) };
        let slope = dv + dh;
        let net = input - cv - ch;
        let speed = net - slope * w;
        let mut boundary = if rising {
            f64::INFINITY
        } else {
            f64::NEG_INFINITY
        };
        for x in [a, b] {
            if rising && x > w {
                boundary = boundary.min(x)
            }
            if !rising && x < w {
                boundary = boundary.max(x)
            }
        }
        let mut t = dt;
        if boundary.is_finite() && speed != 0. {
            let tangent = (boundary - w) / speed;
            if tangent >= 0. && tangent < dt && slope * tangent < 1. {
                t = if slope == 0. {
                    tangent
                } else {
                    -(-slope * tangent).ln_1p() / slope
                }
                .min(dt);
            }
        }
        if slope > 0. {
            let x = slope * t;
            let removed = -(-x).exp_m1();
            // Terms through x^3. First omitted term <= x^4/120.
            static SERIES_LIMIT: std::sync::LazyLock<f64> =
                std::sync::LazyLock::new(|| (60. * f64::EPSILON).cbrt());
            let from_input = if x < *SERIES_LIMIT {
                x * (0.5 + x * (-1. / 6. + x / 24.))
            } else {
                1. - removed / x
            };
            let loss = w * removed + net * t * from_input;
            v += loss * (dv / slope);
            h += loss * (dh / slope);
        }
        v += cv * t;
        h += ch * t;
        if t == dt {
            break;
        }
        dt -= t;
        w = boundary;
    }
    (v, h)
}

// Matrix rows give received fractions of one donor volume.
pub(super) type Overlap = [Layers; MAX_LAYERS];
pub(super) fn overlap(src: Layers, dst: Layers) -> Overlap {
    let mut map = [[0.; MAX_LAYERS]; MAX_LAYERS];
    let last = dst.iter().rposition(|&z| z > 0.).unwrap();
    let mut a = 0.;
    for (i, d) in src.into_iter().enumerate() {
        if d == 0. {
            break;
        }
        let mut b = 0.;
        let mut left = 1_f64;
        for (j, e) in dst.into_iter().enumerate().take(last) {
            let f = (((a + d).min(b + e) - a.max(b)) / d).clamp(0., left);
            map[i][j] = f;
            left -= f;
            b += e;
        }
        map[i][last] = left;
        a += d;
    }
    map
}
pub(super) fn credit(volumes: Layers, map: &Overlap, area: f64) -> Layers {
    let mut result = [0.; MAX_LAYERS];
    for (v, row) in volumes.into_iter().zip(map) {
        if v != 0. {
            for (x, f) in result.iter_mut().zip(row) {
                *x += v / area * f;
            }
        }
    }
    result
}

// The D4 base and hypothetical solutions only predict a shape.
// Only the last returned pair participates in the volume ledger.
#[derive(Clone, Copy)]
struct BinLaw {
    dt: f64,
    kv: f64,
    kh: f64,
    vertical: f64,
    horizontal: f64,
}
impl BinLaw {
    fn solve(self, w: f64, input: f64, kh: f64) -> (f64, f64) {
        losses(
            w,
            input,
            self.dt,
            self.kv,
            kh,
            self.vertical,
            self.horizontal,
        )
    }
    fn integrated(self, [l, w, r]: [f64; 3], input: f64, room: f64) -> (f64, f64) {
        let k = self.kh;
        let base = self.solve(w, input, k);
        if base.1 == 0. || !((l < w && w < r) || (r < w && w < l)) {
            return base;
        }
        let a = base.1 - self.solve(l, input, k).1;
        let b = self.solve(r, input, k).1 - base.1;
        if !(a > 0. && b > 0. || a < 0. && b < 0.) {
            return base;
        }
        let mut size = ((a + b).abs() / 4.).min(a.abs()).min(b.abs());
        // With the same input, the two D4 solutions retain at least
        // this much of their opening difference, even across caps.
        let decay = k + if self.vertical > 0. { self.kv } else { 0. };
        size = size.min((w - l).abs() * (-decay * self.dt).exp());
        let g = size.copysign(a);
        let mut rate = k * ((base.1 + g) / base.1);
        if rate < k && w > 0. {
            // Honour the opening discharge used to credit throughflow.
            let required = (input - room / self.dt - (self.kv * w).min(self.vertical)).max(0.);
            rate = rate.max((required / w).min(k));
        }
        self.solve(w, input, rate)
    }
}

// Liquid thresholds in m, local loss coefficients in 1/h and flux caps in m/h.
#[derive(Clone, Copy, Default, PartialEq)]
pub(super) struct Rates {
    pub guard: f64,
    pub limit: f64,
    pub kv: f64,
    pub kh: f64,
    pub vertical: f64,
    pub horizontal: f64,
}

#[derive(Default)]
pub(super) struct Batch {
    n: usize,
    area: f64,
    pub length: f64,
    pub sin_i: f64,
    pub cos_i: f64,
    pub bed_thick_m: f64,
    pub free_bottom: bool,
    pub dz: Layers,
    pub span: Layers,
    pub kh_m_h: Layers,
    pub rates: [Rates; MAX_LAYERS],
    pub state: Layers,
    pub opening: Layers,
    pub flows: Option<Vec<Flow>>,
    pub deep: f64,
    source: Layers,
    pub carry: Layers,
    pub diverted: f64, // m³ returned from a receiver without soil
    total: Layers,
    smooth: [bool; MAX_LAYERS],
    pub map: Overlap,
    map_down: Overlap,
}

impl Batch {
    pub fn new(n: usize, area: f64, flows: Option<Vec<Flow>>) -> Self {
        Self {
            n,
            area,
            flows,
            ..Self::default()
        }
    }
    pub fn set_input(&mut self, input: f64) {
        debug_assert!(
            self.state.iter().all(|s| *s >= 0.) && input >= 0.,
            "input={input:e} state={:?}",
            self.state
        );
        self.opening = self.state;
        // Keep even a subnormal input from overdrawing the second cell.
        self.source[0] = (input * self.dz[0] / (self.dz[0] + self.dz[1])).min(input);
        self.source[1] = input - self.source[0];
    }
    // Reuse the prepared layer laws and overlap map within this day.
    pub fn reset_fluxes(&mut self) {
        self.deep = 0.;
        self.diverted = 0.;
        self.total.fill(0.);
    }
    pub fn lateral(&self) -> f64 {
        self.total[..self.n].iter().sum()
    }
}

// Integrated face eligibility depends on dt. Revisit it when the clock
// changes, even though the layer geometry is constant for the day.
fn prepare_faces(line: &mut [Batch], dt: f64) {
    let count = line.len();
    for x in 0..count {
        let (left, rest) = line.split_at_mut(x);
        let (c, right) = rest.split_first_mut().unwrap();
        if x > 0 && c.n > 0 {
            c.map = overlap(left[x - 1].dz, c.dz);
        }
        if x + 1 < count && c.n > 0 && right[0].n > 0 {
            c.map_down = overlap(right[0].dz, c.dz);
        }
        for i in 0..c.n {
            // The integrated face bound requires identical local laws
            // and lateral Courant number <= 1/2. Otherwise use the cascade.
            let same = |b: &Batch| b.dz == c.dz && b.area == c.area && b.rates[i] == c.rates[i];
            c.smooth[i] = c.rates[i].kh * dt <= 0.5
                && x > 0
                && x + 1 < count
                && same(&left[x - 1])
                && same(&right[0]);
        }
    }
}

#[cfg(test)]
pub(super) fn sweep(line: &mut [Batch]) {
    let dt = 1. / STEPS as f64;
    prepare_faces(line, dt);
    integrate(line, STEPS, dt);
}

fn integrate(line: &mut [Batch], steps: usize, dt: f64) {
    let count = line.len();
    if line
        .iter()
        .all(|c| (0..c.n).all(|i| c.source[i] == 0. && c.state[i] <= c.rates[i].guard))
    {
        return;
    }
    for _ in 0..steps {
        let mut upstream = [0.; MAX_LAYERS];
        let mut volume = [0.; MAX_LAYERS];
        for x in 0..count {
            // Save the unmodified left value before advancing this column.
            // The right column has yet to advance. Inflow alone is causal.
            let (c, right) = line[x..].split_first_mut().unwrap();
            let opening = c.state;
            let mut supply = c.source;
            if x > 0 && c.n == 0 {
                c.diverted += volume.iter().sum::<f64>();
            } else if x > 0 {
                let add = credit(volume, &c.map, c.area);
                for i in 0..c.n {
                    supply[i] += add[i] / dt;
                }
            }
            // A full receiver can still accept water as it drains. Estimate
            // the available rate from the bottom up before moving any water.
            let mut allowed = f64::INFINITY;
            let mut caps = [0.; MAX_LAYERS];
            for i in (0..c.n).rev() {
                let Rates {
                    guard,
                    limit,
                    kv,
                    kh,
                    vertical: v,
                    horizontal: h,
                } = c.rates[i];
                let w = (opening[i] - guard).max(0.);
                caps[i] = v.min(allowed);
                allowed = ((limit - opening[i]) / dt + (kv * w).min(caps[i]) + (kh * w).min(h)
                    - supply[i])
                    .max(0.);
            }
            // Supply each layer with the actual percolation from above.
            let mut down = 0.;
            volume = [0.; MAX_LAYERS];
            for i in 0..c.n {
                let Rates {
                    guard,
                    limit,
                    kv,
                    kh,
                    horizontal: h,
                    ..
                } = c.rates[i];
                let recharge = supply[i] + down / dt;
                let w = opening[i] - guard;
                let (q, r) = if c.smooth[i] {
                    let stencil = [upstream[i] - guard, w, right[0].state[i] - guard];
                    BinLaw {
                        dt,
                        kv,
                        kh,
                        vertical: caps[i],
                        horizontal: h,
                    }
                    .integrated(stencil, recharge, limit - opening[i])
                } else {
                    losses(w, recharge, dt, kv, kh, caps[i], h)
                };
                let down_in = down;
                let before = opening[i] + supply[i] * dt + down;
                let side = r.min(before);
                down = q.min(before - side);
                // Compensated addition preserves small repeated transfers.
                let change = (supply[i] * dt + down_in - side - down) - c.carry[i];
                let next = opening[i] + change;
                c.carry[i] = (next - opening[i]) - change;
                debug_assert!(next >= 0. && side >= 0. && down >= 0.);
                c.state[i] = next;
                if let Some(log) = &mut c.flows {
                    if down > 0. {
                        log.push(Flow::Down(i, down));
                    }
                    if side > 0. {
                        log.push(Flow::Lateral(i, side));
                    }
                }
                c.total[i] += side;
                volume[i] = side * c.area;
            }
            c.deep += down;
            upstream = opening;
        }
    }
}

use super::hourly;
use std::cell::{Cell, RefCell};
use std::task::{Context, Poll, Waker};

/// All connected elements share one exchange schedule. Bits 24 and 25
/// hold the next day's selections on rectangles. Mapped widths retain
/// their daily reset. See docs/work-packages/20270101_synthetic_hillslopes/transition.
pub(super) struct Refinement {
    hours: Cell<u32>,
    rectangular: bool,
}

impl Refinement {
    fn begin_day(&self) {
        self.hours.set(if self.rectangular {
            self.hours.get() >> 24
        } else {
            0
        });
    }

    pub fn trigger(&self, hour: usize) {
        self.hours.set(self.hours.get() | (0b11 << hour));
    }

    pub fn active(&self, hour: usize) -> bool {
        self.hours.get() & (1 << hour) != 0
    }

    pub fn finish_hour(&self, hour: usize, previous: f64, direct: f64, mineral: f64) {
        if direct > previous {
            self.trigger(hour + 1);
        } else if self.rectangular && direct > 0. && mineral > 0. && self.active(hour) {
            // Keep crediting space freed by drainage while a soil surface
            // still sheds water. Reconsider after just one more hour.
            self.hours.set(self.hours.get() | (1 << (hour + 1)));
        }
    }
}

/// Each task yields once per soil exchange. The extra initial yield on
/// connected slopes lets all elements register their net liquid forcing.
pub(super) async fn synchronize() {
    let mut first = true;
    std::future::poll_fn(|_| {
        if std::mem::take(&mut first) {
            Poll::Pending
        } else {
            Poll::Ready(())
        }
    })
    .await
}

pub(super) struct Line {
    pub batches: RefCell<Vec<Batch>>,
    arrivals: Vec<hourly::Arrivals>,
    refinement: Option<Refinement>,
    use_hsb: bool,
    hsb_ws: RefCell<HsbScratch>,
}

#[derive(Default)]
struct HsbScratch {
    z_bed: Vec<f64>,
    width: Vec<f64>,
    depth: Vec<f64>,
    h_old: Vec<f64>,
    h: Vec<f64>,
    h_next: Vec<f64>,
    t_col: Vec<f64>,
    k_adv: Vec<f64>,
    f_eff: Vec<f64>,
    frozen: Vec<bool>,
    pinned: Vec<bool>,
    a: Vec<f64>,
    b: Vec<f64>,
    c: Vec<f64>,
    d: Vec<f64>,
    flux_m3: Vec<f64>,
    layer_t: Vec<Layers>,
    in_vol: Vec<Layers>,
    out_vol: Vec<Layers>,
}

impl HsbScratch {
    fn ensure(&mut self, n: usize) {
        if self.h.len() < n {
            self.z_bed.resize(n, 0.0);
            self.width.resize(n, 0.0);
            self.depth.resize(n, 0.0);
            self.h_old.resize(n, 0.0);
            self.h.resize(n, 0.0);
            self.h_next.resize(n, 0.0);
            self.t_col.resize(n, 0.0);
            self.k_adv.resize(n, 0.0);
            self.f_eff.resize(n, 0.0);
            self.frozen.resize(n, false);
            self.pinned.resize(n, false);
            self.a.resize(n, 0.0);
            self.b.resize(n, 0.0);
            self.c.resize(n, 0.0);
            self.d.resize(n, 0.0);
            self.flux_m3.resize(n, 0.0);
            self.layer_t.resize(n, [0.0; MAX_LAYERS]);
            self.in_vol.resize(n, [0.0; MAX_LAYERS]);
            self.out_vol.resize(n, [0.0; MAX_LAYERS]);
        }
    }
}

fn kahan_add(state: &mut f64, carry: &mut f64, delta: f64) {
    if delta == 0.0 {
        return;
    }
    let before = *state;
    let change = delta - *carry;
    let next = before + change;
    let mut new_carry = (next - before) - change;
    if next < 0.0 {
        // Keep `state >= 0` while preserving the exact compensated sum `state - carry`.
        new_carry -= next;
        *state = 0.0;
    } else {
        *state = next;
    }
    *carry = new_carry;
}

fn batch_vertical_gradients(b: &Batch, opening: &Layers) -> Layers {
    let mut jz = [1.0; MAX_LAYERS];
    let mut psi_face = [0.0; MAX_LAYERS];
    let mut head_above = 0.0;
    for i in 0..b.n {
        let span = b.span[i].max(1e-12);
        let theta = ((opening[i] - b.rates[i].guard) / span).clamp(0.0, 1.0);
        if theta >= 0.999 {
            head_above += b.dz[i] * b.cos_i;
            psi_face[i] = head_above;
        } else if theta > 0.0 {
            head_above = theta * b.dz[i] * b.cos_i;
            psi_face[i] = head_above;
        } else {
            head_above = 0.0;
            psi_face[i] = 0.0;
        }
    }
    for i in 0..b.n {
        if i + 1 < b.n {
            let below_span = b.span[i + 1].max(1e-12);
            let below_theta =
                ((opening[i + 1] - b.rates[i + 1].guard) / below_span).clamp(0.0, 1.0);
            if below_theta < 0.999 && psi_face[i] > 0.0 {
                let d_eff = 0.5 * (b.dz[i] + b.dz[i + 1]);
                let psi_below = below_theta * b.dz[i + 1] * b.cos_i;
                jz[i] = (1.0 + (psi_face[i] - psi_below) / d_eff).max(1.0);
            }
        } else if !b.free_bottom && psi_face[i] > 0.0 {
            jz[i] = 1.0 + psi_face[i] / b.bed_thick_m.max(0.01);
        }
    }
    jz
}

fn batch_step_vertical(b: &mut Batch, dt: f64, include_source: bool, include_basal: bool) {
    let opening = b.state;
    let jz = batch_vertical_gradients(b, &opening);
    let mut v_cap = [0.0; MAX_LAYERS];
    let mut kv_arr = [0.0; MAX_LAYERS];
    for i in 0..b.n {
        let span = b.span[i].max(1e-12);
        let is_bot = i + 1 == b.n;
        let vc = if is_bot && !include_basal {
            0.0
        } else {
            b.rates[i].vertical * jz[i]
        };
        v_cap[i] = vc;
        // Preserve full Darcy seepage across a saturated restrictive bed while
        // removing the legacy `1/24 h^-1` ceiling on freely draining / high-K soils.
        kv_arr[i] = if is_bot {
            (vc / span).max(1.0 / 24.0)
        } else {
            vc / span
        };
    }
    let mut allowed = f64::INFINITY;
    let mut caps = [0.0; MAX_LAYERS];
    for i in (0..b.n).rev() {
        let src = if include_source { b.source[i] } else { 0.0 };
        let w = (opening[i] - b.rates[i].guard).max(0.0);
        caps[i] = v_cap[i].min(allowed);
        allowed =
            ((b.rates[i].limit - opening[i]) / dt + (kv_arr[i] * w).min(caps[i]) - src).max(0.0);
    }
    let mut down = 0.0;
    for i in 0..b.n {
        let src = if include_source { b.source[i] } else { 0.0 };
        let recharge = src + down / dt;
        let w = opening[i] - b.rates[i].guard;
        let (q, _) = losses(w, recharge, dt, kv_arr[i], 0.0, caps[i], 0.0);
        let down_in = down;
        let before = opening[i] + src * dt + down_in;
        down = q.min(before.max(0.0)).max(0.0);
        debug_assert!(down.is_finite() && down >= 0.0);
        kahan_add(&mut b.state[i], &mut b.carry[i], src * dt + down_in - down);
        if let Some(log) = &mut b.flows
            && down > 0.0
        {
            log.push(Flow::Down(i, down));
        }
    }
    if include_basal {
        b.deep += down;
    }
}

fn batch_head_from_mobile(b: &Batch, mobile_depth: f64, total_depth: f64) -> (f64, f64, f64) {
    let mut rem = mobile_depth.max(0.0);
    let mut h = 0.0;
    let mut f_wt = 0.0;
    let mut total_cap = 0.0;
    for i in (0..b.n).rev() {
        let avail_cap = (b.rates[i].limit - b.rates[i].guard).max(0.0);
        total_cap += avail_cap;
        let dz = b.dz[i];
        if avail_cap > 0.0 {
            f_wt = avail_cap / dz;
        }
    }
    if total_cap <= 0.0 {
        return (0.0, 0.0, 0.0);
    }
    for i in (0..b.n).rev() {
        let avail_cap = (b.rates[i].limit - b.rates[i].guard).max(0.0);
        let dz = b.dz[i];
        let f = if avail_cap > 0.0 { avail_cap / dz } else { 0.0 };
        if rem <= avail_cap {
            if f > 0.0 {
                h += rem / f;
                f_wt = f;
            }
            return (h.min(total_depth), f_wt, total_cap);
        }
        h += dz;
        rem -= avail_cap;
    }
    (total_depth, f_wt, total_cap)
}

fn batch_transmissivity_at_head(b: &Batch, h: f64, total_depth: f64) -> f64 {
    let mut rem_h = h.clamp(0.0, total_depth);
    let mut t = 0.0;
    for i in (0..b.n).rev() {
        let dz = b.dz[i];
        if rem_h <= dz {
            t += b.kh_m_h[i] * rem_h;
            return t;
        }
        t += b.kh_m_h[i] * dz;
        rem_h -= dz;
    }
    t
}

fn batch_split_by_transmissivity(
    b: &Batch,
    vol_m3: f64,
    t_lay: &Layers,
    total_depth: f64,
) -> Layers {
    let mut out = [0.0; MAX_LAYERS];
    let t_sum: f64 = t_lay[..b.n].iter().sum();
    if t_sum > 0.0 {
        for i in 0..b.n {
            out[i] = vol_m3 * (t_lay[i] / t_sum);
        }
    } else if total_depth > 0.0 {
        for i in 0..b.n {
            out[i] = vol_m3 * (b.dz[i] / total_depth);
        }
    }
    out
}

/// 1D semi-implicit HSB integration over `line`, handling rock-outcrop breaks (`c.n == 0`)
/// as seepage-face discharges into `diverted`.
fn integrate_hsb(line: &mut [Batch], steps: usize, dt: f64, ws: &mut HsbScratch) {
    let count = line.len();
    if line
        .iter()
        .all(|c| (0..c.n).all(|i| c.source[i] == 0. && c.state[i] <= c.rates[i].guard))
    {
        return;
    }
    for _ in 0..steps {
        let mut start = 0;
        while start < count {
            if line[start].n == 0 {
                start += 1;
                continue;
            }
            let mut end = start + 1;
            while end < count && line[end].n > 0 {
                end += 1;
            }
            let seg = &mut line[start..end];
            let n = seg.len();
            ws.ensure(n);

            // Phase 1: Vertical recharge & basal drainage.
            for b in seg.iter_mut() {
                batch_step_vertical(b, dt, true, true);
            }

            // Build segment geometry (relative bedrock datum) and opening heads.
            let mut z_surf_top = 0.0;
            let mut any_mobile = false;
            for x in 0..n {
                let b = &seg[x];
                let d_tot: f64 = b.dz[..b.n].iter().sum();
                let drop = b.length * b.sin_i;
                ws.depth[x] = d_tot;
                ws.z_bed[x] = (z_surf_top - 0.5 * drop) - d_tot;
                ws.width[x] = if b.length > 0.0 {
                    b.area / b.length
                } else {
                    0.0
                };
                z_surf_top -= drop;

                let mut mob = 0.0;
                let mut t_tot = 0.0;
                let mut t_lay = [0.0; MAX_LAYERS];
                for i in 0..b.n {
                    let w = (b.state[i] - b.rates[i].guard).max(0.0);
                    mob += w;
                    let theta = (w / b.span[i].max(1e-12)).clamp(0.0, 1.0);
                    let t = b.kh_m_h[i] * b.dz[i] * theta;
                    t_lay[i] = t;
                    t_tot += t;
                }
                if mob > 0.0 {
                    any_mobile = true;
                }
                let (h0, f_wt, total_cap) = batch_head_from_mobile(b, mob, d_tot);
                ws.h_old[x] = h0;
                ws.h[x] = h0;
                ws.frozen[x] = total_cap <= 0.0 || b.area <= 0.0 || b.length <= 0.0;
                ws.f_eff[x] = if ws.frozen[x] {
                    0.0
                } else if h0 > 1e-12 {
                    mob.min(total_cap) / h0
                } else {
                    f_wt
                };
                if ws.f_eff[x] <= 0.0 {
                    ws.frozen[x] = true;
                }
                ws.t_col[x] = t_tot;
                ws.layer_t[x] = t_lay;
                ws.pinned[x] = false;
            }

            if !any_mobile {
                start = end;
                continue;
            }

            // Phase 2: Semi-implicit tridiagonal HSB solve with active-set obstacle `h <= D`.
            for _iter in 0..4 {
                for x in 0..n {
                    let t = if ws.frozen[x] {
                        0.0
                    } else {
                        batch_transmissivity_at_head(&seg[x], ws.h[x], ws.depth[x])
                    };
                    ws.t_col[x] = t;
                    ws.k_adv[x] = if ws.frozen[x] {
                        0.0
                    } else if ws.h[x] > 1e-12 {
                        t / ws.h[x]
                    } else {
                        seg[x].kh_m_h[seg[x].n - 1]
                    };
                }

                for x in 0..n {
                    let cap_rate = seg[x].area * ws.f_eff[x] / dt;
                    ws.a[x] = 0.0;
                    ws.b[x] = cap_rate;
                    ws.c[x] = 0.0;
                    ws.d[x] = cap_rate * ws.h_old[x];
                }

                for x in 0..(n - 1) {
                    let ds = 0.5 * (seg[x].length + seg[x + 1].length);
                    let wf = 0.5 * (ws.width[x] + ws.width[x + 1]);
                    let dz_bed = ws.z_bed[x] - ws.z_bed[x + 1];
                    let slope_bed = dz_bed / ds;

                    if slope_bed >= 0.0 {
                        let g_adv = wf * ws.k_adv[x] * slope_bed;
                        ws.b[x] += g_adv;
                        ws.a[x + 1] -= g_adv;
                    } else {
                        let g_adv = wf * ws.k_adv[x + 1] * (-slope_bed);
                        ws.c[x] -= g_adv;
                        ws.b[x + 1] += g_adv;
                    }

                    let t_face = 0.5 * (ws.t_col[x] + ws.t_col[x + 1]);
                    let g_diff = wf * t_face / ds;
                    let g_l = g_diff * seg[x].cos_i;
                    let g_r = g_diff * seg[x + 1].cos_i;
                    ws.b[x] += g_l;
                    ws.c[x] -= g_r;
                    ws.a[x + 1] -= g_l;
                    ws.b[x + 1] += g_r;
                }

                // Seepage-face Dirichlet BC `h_out = 0` at segment toe (or rock-outcrop cliff).
                {
                    let x = n - 1;
                    let wf = ws.width[x];
                    let g_adv = wf * ws.k_adv[x] * seg[x].sin_i;
                    let g_diff = if seg[x].length > 0.0 {
                        wf * (0.5 * ws.t_col[x]) * seg[x].cos_i / (0.5 * seg[x].length)
                    } else {
                        0.0
                    };
                    ws.b[x] += g_adv + g_diff;
                }

                for x in 0..n {
                    if ws.frozen[x] {
                        ws.a[x] = 0.0;
                        ws.b[x] = 1.0;
                        ws.c[x] = 0.0;
                        ws.d[x] = 0.0;
                    } else if ws.pinned[x] {
                        ws.a[x] = 0.0;
                        ws.b[x] = 1.0;
                        ws.c[x] = 0.0;
                        ws.d[x] = ws.depth[x];
                    }
                }

                // Thomas solve (O(N), zero allocation).
                for x in 1..n {
                    let m = ws.a[x] / ws.b[x - 1];
                    ws.b[x] -= m * ws.c[x - 1];
                    ws.d[x] -= m * ws.d[x - 1];
                }
                ws.h_next[n - 1] = (ws.d[n - 1] / ws.b[n - 1]).max(0.0);
                for x in (0..(n - 1)).rev() {
                    ws.h_next[x] = ((ws.d[x] - ws.c[x] * ws.h_next[x + 1]) / ws.b[x]).max(0.0);
                }

                // Exact conservative face volumes for this linear solve.
                for x in 0..(n - 1) {
                    let ds = 0.5 * (seg[x].length + seg[x + 1].length);
                    let wf = 0.5 * (ws.width[x] + ws.width[x + 1]);
                    let dz_bed = ws.z_bed[x] - ws.z_bed[x + 1];
                    let slope_bed = dz_bed / ds;
                    let q_adv = if slope_bed >= 0.0 {
                        wf * ws.k_adv[x] * slope_bed * ws.h_next[x]
                    } else {
                        -wf * ws.k_adv[x + 1] * (-slope_bed) * ws.h_next[x + 1]
                    };
                    let t_face = 0.5 * (ws.t_col[x] + ws.t_col[x + 1]);
                    let q_diff = wf * t_face / ds
                        * (ws.h_next[x] * seg[x].cos_i - ws.h_next[x + 1] * seg[x + 1].cos_i);
                    ws.flux_m3[x] = (q_adv + q_diff) * dt;
                }
                {
                    let x = n - 1;
                    let wf = ws.width[x];
                    let mut q = wf * ws.k_adv[x] * seg[x].sin_i * ws.h_next[x];
                    if seg[x].length > 0.0 {
                        q += wf * (0.5 * ws.t_col[x]) * seg[x].cos_i * ws.h_next[x]
                            / (0.5 * seg[x].length);
                    }
                    ws.flux_m3[x] = q * dt;
                }

                let mut active_changed = false;
                let mut max_diff = 0.0_f64;
                for x in 0..n {
                    if ws.frozen[x] {
                        ws.h[x] = 0.0;
                        continue;
                    }
                    let d_max = ws.depth[x];
                    if ws.h_next[x] > d_max + 1e-12 {
                        ws.h_next[x] = d_max;
                        if !ws.pinned[x] {
                            ws.pinned[x] = true;
                            active_changed = true;
                        }
                    } else if ws.pinned[x] {
                        let q_in = if x > 0 { ws.flux_m3[x - 1] } else { 0.0 };
                        let q_out = ws.flux_m3[x];
                        let excess =
                            seg[x].area * ws.f_eff[x] * (ws.h_old[x] - d_max) + q_in - q_out;
                        if excess < -1e-12 {
                            ws.pinned[x] = false;
                            active_changed = true;
                        }
                    }
                    max_diff = max_diff.max((ws.h_next[x] - ws.h[x]).abs());
                    ws.h[x] = ws.h_next[x];
                }
                if !active_changed && max_diff < 1e-11 {
                    break;
                }
            }

            // Exact pre-transfer positivity safeguard: ensure every column satisfies
            // `avail_mob_m3 + in_m3 >= out_m3` before committing face volumes so
            // layer rebalancing never creates or destroys mass.
            for _ in 0..n.min(8) {
                let mut adjusted = false;
                for x in 0..n {
                    let mut avail_m3 = 0.0;
                    for i in 0..seg[x].n {
                        avail_m3 +=
                            (seg[x].state[i] - seg[x].rates[i].guard).max(0.0) * seg[x].area;
                    }
                    let in_up = if x > 0 {
                        ws.flux_m3[x - 1].max(0.0)
                    } else {
                        0.0
                    };
                    let in_down = (-ws.flux_m3[x]).max(0.0);
                    let out_down = ws.flux_m3[x].max(0.0);
                    let out_up = if x > 0 {
                        (-ws.flux_m3[x - 1]).max(0.0)
                    } else {
                        0.0
                    };
                    let supply_m3 = avail_m3 + in_up + in_down;
                    let demand_m3 = out_down + out_up;
                    if demand_m3 > supply_m3 && demand_m3 > 0.0 {
                        let s = (supply_m3 / demand_m3).clamp(0.0, 1.0);
                        if out_down > 0.0 {
                            ws.flux_m3[x] *= s;
                        }
                        if out_up > 0.0 {
                            ws.flux_m3[x - 1] *= s;
                        }
                        adjusted = true;
                    }
                }
                if !adjusted {
                    break;
                }
            }

            // Phase 3: Apply exact conservative face transfers across layers.
            for x in 0..n {
                ws.in_vol[x] = [0.0; MAX_LAYERS];
                ws.out_vol[x] = [0.0; MAX_LAYERS];
            }
            let mut seg_outlet_m3 = 0.0;
            for x in 0..n {
                let f_m3 = ws.flux_m3[x];
                if f_m3.abs() < 1e-18 {
                    continue;
                }
                if f_m3 > 0.0 {
                    let debits =
                        batch_split_by_transmissivity(&seg[x], f_m3, &ws.layer_t[x], ws.depth[x]);
                    for i in 0..seg[x].n {
                        let side = debits[i] / seg[x].area;
                        ws.out_vol[x][i] += debits[i];
                        seg[x].total[i] += side;
                        if x + 1 == n {
                            seg_outlet_m3 += side * seg[x].area;
                        }
                        if let Some(log) = &mut seg[x].flows
                            && side > 0.0
                        {
                            log.push(Flow::Lateral(i, side));
                        }
                    }
                    if x + 1 < n {
                        for (i, &v) in debits.iter().enumerate() {
                            if v != 0.0 {
                                for j in 0..seg[x + 1].n {
                                    ws.in_vol[x + 1][j] += v * seg[x + 1].map[i][j];
                                }
                            }
                        }
                    }
                } else {
                    let rev_m3 = -f_m3;
                    let debits = batch_split_by_transmissivity(
                        &seg[x + 1],
                        rev_m3,
                        &ws.layer_t[x + 1],
                        ws.depth[x + 1],
                    );
                    for i in 0..seg[x + 1].n {
                        ws.out_vol[x + 1][i] += debits[i];
                    }
                    for (i, &v) in debits.iter().enumerate() {
                        if v != 0.0 {
                            for j in 0..seg[x].n {
                                let credit_v = v * seg[x].map_down[i][j];
                                ws.in_vol[x][j] += credit_v;
                                // Net downslope export across face x decreases by reverse volume.
                                seg[x].total[j] -= credit_v / seg[x].area;
                            }
                        }
                    }
                }
            }

            for x in 0..n {
                let b = &mut seg[x];
                let mut net_vol = [0.0; MAX_LAYERS];
                let mut floor = [0.0; MAX_LAYERS];
                let mut deficit_m3 = 0.0;
                for i in 0..b.n {
                    let before = b.state[i];
                    net_vol[i] = ws.in_vol[x][i] - ws.out_vol[x][i];
                    floor[i] = b.rates[i].guard.min(before);
                    let after = before + net_vol[i] / b.area;
                    if after < floor[i] {
                        let fix_m3 = (floor[i] - after) * b.area;
                        net_vol[i] += fix_m3;
                        deficit_m3 += fix_m3;
                    }
                }
                if deficit_m3 > 0.0 {
                    // First draw from layers remaining above field capacity.
                    for i in 0..b.n {
                        let after = b.state[i] + net_vol[i] / b.area;
                        let avail_m3 = (after - b.rates[i].guard).max(0.0) * b.area;
                        let take_m3 = deficit_m3.min(avail_m3);
                        net_vol[i] -= take_m3;
                        deficit_m3 -= take_m3;
                        if deficit_m3 <= 0.0 {
                            break;
                        }
                    }
                }
                if deficit_m3 > 0.0 {
                    // Next draw from freshly arrived inflow that landed in a layer below guard.
                    for i in 0..b.n {
                        let after = b.state[i] + net_vol[i] / b.area;
                        let avail_m3 = (after - floor[i]).max(0.0) * b.area;
                        let take_m3 = deficit_m3.min(avail_m3);
                        net_vol[i] -= take_m3;
                        deficit_m3 -= take_m3;
                        if deficit_m3 <= 0.0 {
                            break;
                        }
                    }
                }
                debug_assert!(
                    deficit_m3 <= 1e-16,
                    "unabsorbed HSB deficit_m3={deficit_m3:e} at seg col {x}"
                );
                for i in 0..b.n {
                    kahan_add(&mut b.state[i], &mut b.carry[i], net_vol[i] / b.area);
                }
            }

            // Phase 4: Vertical hydrostatic equilibration (excess stays in state for
            // `close_footprint` -> `redistribute_excess` + `surface_return` at exchange close).
            for b in seg.iter_mut() {
                batch_step_vertical(b, dt, false, false);
            }

            // If this soil segment terminates against a rock outcrop (`n == 0`),
            // divert its lateral seepage directly into the outcrop's `diverted` ledger.
            if end < count && line[end].n == 0 {
                line[end].diverted += seg_outlet_m3;
            }
            start = end;
        }
    }
}

impl Line {
    #[cfg(test)]
    pub fn new(count: usize, variable_width: bool) -> Self {
        Self::new_with_solver(count, variable_width, false)
    }

    pub fn new_with_solver(count: usize, variable_width: bool, use_hsb: bool) -> Self {
        Self {
            batches: RefCell::new((0..count).map(|_| Batch::default()).collect()),
            arrivals: (0..count).map(|_| hourly::Arrivals::default()).collect(),
            refinement: (count > 1).then(|| Refinement {
                hours: Cell::new(0),
                rectangular: !variable_width,
            }),
            use_hsb,
            hsb_ws: RefCell::new(HsbScratch::default()),
        }
    }

    pub fn adaptive(&self) -> bool {
        self.refinement.is_some()
    }

    pub fn exchanges(&self, hour: usize) -> usize {
        if self.refinement.as_ref().is_some_and(|r| r.active(hour)) {
            crate::pass_day::PER_HOUR
        } else {
            1
        }
    }

    pub fn link(&self, index: usize) -> Option<hourly::SurfaceLink<'_>> {
        (self.arrivals.len() > 1).then(|| hourly::SurfaceLink {
            inbox: &self.arrivals[index],
            outlet: self.arrivals.get(index + 1),
            refinement: self.refinement.as_ref(),
        })
    }
    // Soil overflow becomes available after the synchronized sweep.
    // Its timestamp opens a full receiving hour, including at midnight.
    pub fn send_return(&self, index: usize, h: usize, return_m3: f64) {
        if return_m3 > 0.
            && let Some(next) = self.arrivals.get(index + 1)
        {
            next.borrow_mut().push_back(super::wave::Arrival {
                at_s: (h + 1) as f64 * hourly::HOUR,
                direct_m3: 0.,
                return_m3,
            });
        }
    }
    pub fn advance_day<T, E, F: Future<Output = Result<T, E>> + Unpin>(
        &self,
        tasks: &mut [F],
    ) -> Result<(), E> {
        let mut ctx = Context::from_waker(Waker::noop());
        let mut resume = || {
            for task in tasks.iter_mut() {
                if let Poll::Ready(result) = std::pin::Pin::new(task).poll(&mut ctx) {
                    result?;
                    unreachable!("distributed day closed before its last soil exchange");
                }
            }
            Ok(())
        };
        if let Some(r) = &self.refinement {
            r.begin_day();
            resume()?;
        }
        let mut previous = 0;
        for hour in 0..24 {
            let exchanges = self.exchanges(hour);
            // Two five-minute D6 steps per ten-minute exchange. Ordinary
            // hours keep the eight-step distributed drainage calculation.
            let steps = if exchanges == 1 { STEPS } else { 2 };
            let per_hour = steps * exchanges;
            let dt = 1. / per_hour as f64;
            for b in self.batches.borrow_mut().iter_mut() {
                b.carry.fill(0.);
            }
            for _ in 0..exchanges {
                resume()?;
                let mut batches = self.batches.borrow_mut();
                if per_hour != previous {
                    prepare_faces(&mut batches, dt);
                    previous = per_hour;
                }
                if self.use_hsb {
                    integrate_hsb(&mut batches, steps, dt, &mut self.hsb_ws.borrow_mut());
                } else {
                    integrate(&mut batches, steps, dt);
                }
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_connected_rectangles_extend_falling_direct_flow() {
        for use_hsb in [false, true] {
            assert!(!Line::new_with_solver(1, false, use_hsb).adaptive());
            for variable_width in [false, true] {
                let line = Line::new_with_solver(2, variable_width, use_hsb);
                let clock = line.refinement.as_ref().unwrap();
                clock.trigger(20);
                // A falling hydrograph on a partly mineral section keeps the
                // rectangle selected one hour at a time, including midnight.
                for h in 21..24 {
                    clock.finish_hour(h, 0.002, 0.001, 0.5);
                    assert_eq!(clock.active(h + 1), !variable_width);
                    assert!(!clock.active(h + 2));
                }
                clock.begin_day();
                assert_eq!(clock.active(0), !variable_width);
                clock.finish_hour(0, 0.001, 0., 1.);
                assert!(!clock.active(1));

                // An increase in the last hour still selects two hours.
                clock.finish_hour(23, 0., 0.003, 1.);
                clock.begin_day();
                assert_eq!(clock.active(0), !variable_width);
                assert_eq!(clock.active(1), !variable_width);
                clock.finish_hour(1, 0.003, 0.002, 0.);
                assert!(!clock.active(2)); // no soil to refill
                clock.finish_hour(2, 0.002, 0.001, 1.);
                assert!(!clock.active(3)); // falling flow alone cannot start refinement
                clock.begin_day();
                assert!((0..24).all(|h| !clock.active(h)));
            }
        }
    }

    #[test]
    fn competing_losses_are_continuous_through_legacy_switch() {
        let capacity = 0.04;
        let field_capacity = 0.02;
        for fraction in [0.949999, 0.95, 0.950001] {
            let w = fraction * capacity - field_capacity;
            let (vertical, lateral) = losses(w, 0., 1., 2., 1., 0.1, 0.1);
            let expected = w * (1. - (-3_f64).exp());
            assert!((vertical + lateral - expected).abs() < 1e-16);
            assert_eq!(vertical, 2. * lateral);
        }
        // First half hour fills a 4 mm deficit. Only the remaining
        // half hour of uniform supply can feed drainage.
        assert_eq!(losses(-0.004, 0.008, 0.5, 2., 1., 1., 1.), (0., 0.));
        assert_eq!(
            losses(-0.004, 0.008, 1., 2., 1., 1., 1.),
            losses(0., 0.008, 0.5, 2., 1., 1., 1.)
        );
    }

    #[test]
    fn both_caps_cross_in_recharge_and_recession() {
        for (opening, input) in [(0., 0.04), (0.012, 0.)] {
            let (v, h) = losses(opening, input, 1., 2., 1., 0.006, 0.005);
            // Independent midpoint integration of dW/dt = I - V - H.
            let (mut w, mut vertical, mut lateral) = (opening, 0., 0.);
            let dt = 1. / 100_000.;
            let rates = |w: f64| ((2. * w).min(0.006), w.min(0.005));
            for _ in 0..100_000 {
                let (a, b) = rates(w);
                let (a, b) = rates(w + (input - a - b) * dt / 2.);
                w += (input - a - b) * dt;
                vertical += a * dt;
                lateral += b * dt;
            }
            assert!((v - vertical).abs() < 1e-12 && (h - lateral).abs() < 1e-12);
        }
    }

    #[test]
    fn deep_water_follows_depth_across_unequal_areas() {
        let mut a = Batch::new(4, 20., None);
        a.dz[..4].copy_from_slice(&[0.1, 0.1, 0.2, 0.2]);
        a.state[3] = 0.02;
        a.rates[3] = Rates {
            limit: 0.1,
            kh: 1.,
            horizontal: 0.1,
            ..Rates::default()
        };
        let mut b = Batch::new(3, 10., None);
        b.dz[..3].copy_from_slice(&[0.1, 0.1, 0.1]);
        let mut line = [a, b];
        sweep(&mut line);
        let [a, b] = line;
        let lateral = 0.02 * (1. - (-1_f64).exp());
        assert!((a.lateral() - lateral).abs() < 1e-16);
        assert_eq!(b.state[..2], [0., 0.]);
        assert!((b.state[2] - 2. * lateral).abs() < 1e-16);
        assert!((a.state[3] * 20. + b.state[2] * 10. - 0.4).abs() < 1e-15);
        let split = overlap(b.dz, [0.05, 0.05, 0.2, 0., 0., 0., 0., 0., 0., 0.]);
        assert_eq!(split[0][..2], [0.5, 0.5]);
    }

    #[test]
    fn empty_receiver_returns_once_without_passing_lateral_water_on() {
        let mut donor = Batch::new(2, 20., None);
        donor.dz[..2].fill(0.1);
        donor.state[1] = 0.02;
        donor.rates[1] = Rates {
            limit: 0.1,
            kh: 1.,
            horizontal: 0.1,
            ..Rates::default()
        };
        let mut soil = Batch::new(2, 75., None);
        soil.dz[..2].fill(0.1);
        let mut line = [donor, Batch::default(), soil];
        sweep(&mut line);
        let [a, b, c] = line;
        assert!((b.diverted - 0.4 * (1. - (-1_f64).exp())).abs() < 1e-15);
        assert!((a.state[1] * 20. + b.diverted - 0.4).abs() < 1e-15);
        assert_eq!(b.lateral(), 0.);
        assert_eq!(c.state, [0.; MAX_LAYERS]);
    }

    #[test]
    fn face_bound_requires_compatible_neighbors_and_clock() {
        let mut line = std::array::from_fn::<_, 3, _>(|_| Batch::new(2, 1., None));
        for c in &mut line {
            c.dz[..2].fill(0.1);
            c.rates[0].kh = 4.;
        }
        sweep(&mut line);
        assert_eq!(line.each_ref().map(|c| c.smooth[0]), [false, true, false]);
        line[2].rates[0].kh = 4_f64.next_down();
        sweep(&mut line);
        assert!(!line[1].smooth[0]);
        for c in &mut line {
            c.rates[0].kh = 4_f64.next_up();
        }
        sweep(&mut line);
        assert!(!line[1].smooth[0]);
    }

    #[test]
    fn hsb_splits_soil_segments_across_rock_outcrop_conservatively() {
        let mut donor = Batch::new(2, 20., None);
        donor.length = 10.;
        donor.sin_i = 0.05_f64.atan().sin();
        donor.cos_i = 0.05_f64.atan().cos();
        donor.bed_thick_m = 10.;
        donor.dz[..2].fill(0.1);
        donor.span[..2].fill(0.03);
        donor.kh_m_h[..2].fill(2.0);
        donor.state[..2].fill(0.03);
        for i in 0..2 {
            donor.rates[i] = Rates {
                guard: 0.0,
                limit: 0.03,
                vertical: if i == 0 { 0.2 } else { 0.0 },
                ..Rates::default()
            };
        }
        let mut soil = Batch::new(2, 75., None);
        soil.length = 15.;
        soil.sin_i = donor.sin_i;
        soil.cos_i = donor.cos_i;
        soil.bed_thick_m = 10.;
        soil.dz[..2].fill(0.1);
        soil.span[..2].fill(0.03);
        soil.kh_m_h[..2].fill(2.0);
        for i in 0..2 {
            soil.rates[i] = Rates {
                guard: 0.0,
                limit: 0.03,
                vertical: if i == 0 { 0.2 } else { 0.0 },
                ..Rates::default()
            };
        }
        let opening_m3 = donor.state[..2].iter().sum::<f64>() * donor.area;
        let mut line = [donor, Batch::default(), soil];
        let mut ws = HsbScratch::default();
        let dt = 1. / STEPS as f64;
        prepare_faces(&mut line, dt);
        integrate_hsb(&mut line, STEPS, dt, &mut ws);
        let [a, rock, c] = line;
        assert!(rock.diverted > 0.);
        assert!((a.lateral() * a.area - rock.diverted).abs() < 1e-15);
        let closing_m3 = a.state[..2].iter().sum::<f64>() * a.area;
        assert!((opening_m3 - closing_m3 - rock.diverted).abs() < 1e-14);
        assert_eq!(rock.lateral(), 0.);
        assert_eq!(c.state, [0.; MAX_LAYERS]);
    }

    #[test]
    fn kahan_add_preserves_nonnegativity_and_exact_sum() {
        let mut state = 0.0_f64;
        let mut carry = 1.0e-16_f64;
        // Zero delta must leave dry state nonnegative and untouched.
        kahan_add(&mut state, &mut carry, 0.0);
        assert_eq!(state, 0.0);
        assert_eq!(carry, 1.0e-16);
        // Tiny positive delta smaller than positive carry clamps state to 0
        // while preserving exact compensated sum `state - carry`.
        let expected_true = (state - carry) + 4.0e-17;
        kahan_add(&mut state, &mut carry, 4.0e-17);
        assert!(state >= 0.0);
        assert!(((state - carry) - expected_true).abs() < 1e-31);
    }
}

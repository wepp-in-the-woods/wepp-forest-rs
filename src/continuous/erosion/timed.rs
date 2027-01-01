//! Timed water crossings shared by the standard strip transport and
//! the distributed Wave-1 solver. Forest PARAM, SHEARS, YALIN and ENRICH
//! (b96bfced). Only the strip solver keeps mobile mineral in each cell.
mod distributed;
use super::*;
use crate::continuous::{
    Daily,
    furrow::Interval,
    hourly::History,
    wave::{CELLS, Step, Strip},
};
use distributed::{Ledger, Link, Stations};

pub(crate) type Classes = [f64; 5]; // kg, in PRTCMP order
pub(crate) type Source = (usize, usize); // generating OFE and simulation day

fn total(x: Classes) -> f64 {
    x.into_iter().sum()
}
fn add(x: &mut Classes, y: Classes) {
    for (a, b) in x.iter_mut().zip(y) {
        *a += b;
    }
}

// Preserve the origin through mixing and selective deposition. Day is
// part of the key because WQ evaluates soil concentrations once per day.
#[derive(Default, Debug, Clone, PartialEq)]
pub(crate) struct Load(pub Vec<(Source, Classes)>);

impl Load {
    fn insert(&mut self, key: Source, mass: Classes) {
        if mass == [0.; 5] {
            return;
        }
        if let Some((_, x)) = self.0.iter_mut().find(|(k, _)| *k == key) {
            add(x, mass)
        } else {
            self.0.push((key, mass));
        }
    }
    fn mix(&mut self, other: &Self) {
        // Adjacent strips often carry the same sources in the same
        // order. Keep first-seen order even when withdrawals differ.
        for (i, &(key, x)) in other.0.iter().enumerate() {
            if let Some((current, mass)) = self.0.get_mut(i)
                && *current == key
            {
                add(mass, x);
            } else {
                self.insert(key, x);
            }
        }
    }
    pub fn classes(&self) -> Classes {
        let mut sum = [0.; 5];
        for &(_, x) in &self.0 {
            add(&mut sum, x);
        }
        sum
    }
    // Subtract exactly the mass delivered, including a complete withdrawal.
    fn withdraw(&mut self, fractions: Classes) -> Self {
        let mut out = Self::default();
        for (key, mass) in &mut self.0 {
            let taken = std::array::from_fn(|k| mass[k] * fractions[k]);
            for (m, x) in mass.iter_mut().zip(taken) {
                *m -= x;
            }
            // Each input key occurs once. The output is its subsequence.
            if taken != [0.; 5] {
                out.0.push((*key, taken));
            }
        }
        self.0.retain(|(_, m)| *m != [0.; 5]);
        out
    }
}

#[derive(Clone, Debug, PartialEq)]
struct Crossing {
    at_s: f64,
    volume: f64,
    duration: f64,
    slope: f64,
    load: Load,
}

#[derive(Default, Clone, Debug, PartialEq)]
struct FurrowProfile {
    water: [f64; CELLS], // retained volume / total plane area (m)
    loads: [Load; CELLS],
}
impl FurrowProfile {
    fn inventory(&self) -> Classes {
        let mut mass = [0.; 5];
        for load in &self.loads {
            add(&mut mass, load.classes());
        }
        mass
    }
}

#[derive(Clone, Debug, PartialEq)]
pub(crate) struct State {
    mobile: Vec<Load>,
    // Distinct hydraulic advances can overlap. Never flush material from
    // a later application before that advance reaches the toe.
    furrows: std::collections::BTreeMap<usize, FurrowProfile>,
    // Deposits are final soil additions as in hillslope SLOSS. There is
    // no separate erodible channel bed or remobilization debit here.
    bed: Classes,
    transit: Vec<Crossing>,
    pending: Option<Link>,
}

impl State {
    pub fn new(cells: usize) -> Self {
        Self {
            mobile: vec![Load::default(); cells],
            furrows: Default::default(),
            bed: [0.; 5],
            transit: Vec::new(),
            pending: None,
        }
    }

    // A per-step mineral check needs class totals only. Grouping
    // across all strips by chemistry origin at each endpoint is
    // quadratic on long recessions (Hangman P181). Keep that work
    // at the daily exchange where the source keys are actually read.
    fn class_stock(&self) -> (Classes, usize) {
        let mut mass = [0.; 5];
        let mut terms = 0;
        for load in &self.mobile {
            add(&mut mass, load.classes());
            terms += load.0.len();
        }
        (mass, terms)
    }

    fn inventory(&self) -> Load {
        let mut sum = Load::default();
        for x in self
            .mobile
            .iter()
            .chain(self.furrows.values().flat_map(|r| &r.loads))
        {
            sum.mix(x);
        }
        sum
    }
    pub fn unfinished(&self) -> bool {
        !self.furrows.is_empty()
            || !self.transit.is_empty()
            || self.mobile.iter().any(|x| !x.0.is_empty())
    }
    pub fn deposits(&self) -> Classes {
        self.bed
    }
    pub fn stocks(&self) -> (Classes, Classes, Classes) {
        let mut pending = [0.; 5];
        for x in &self.transit {
            add(&mut pending, x.load.classes());
        }
        if let Some(link) = &self.pending {
            add(&mut pending, link.kg);
        }
        (self.inventory().classes(), pending, self.bed)
    }
}

// The daily WQ exchange uses the same source-resolved transfers as the
// mineral balance, including material that settles after the report.
#[derive(Default)]
pub(crate) struct Exchange {
    pub accepted: Load,
    pub deposited: Load,
    pub exported: Load,
    pub opening: Load,
    pub closing: Load,
    pub pending: Load,
    pub closing_water_m3: f64,
}

#[derive(Default, Debug, PartialEq)]
struct Budget {
    accepted: Classes,
    interrill: Classes,
    rill: Classes,
    deposited: Classes,
    exported: Classes,
    shear: f64,
    capacity: f64,
}

impl Budget {
    fn check(&self, opening: Classes, closing: Classes, terms: usize) -> Result<(), String> {
        for k in 0..5 {
            let supply = opening[k] + self.accepted[k] + self.interrill[k] + self.rill[k];
            let spent = closing[k] + self.deposited[k] + self.exported[k];
            // Per strip and source: two mixes, settling, advection, and
            // the independent sums over the five stocks and fluxes.
            let tol = (16 * terms) as f64 * f64::EPSILON * supply.max(spent);
            if !spent.is_finite() || !supply.is_finite() || (supply - spent).abs() > tol {
                return Err(format!(
                    "sediment class {}: supply {supply} kg, accounted {spent} kg",
                    k + 1
                ));
            }
        }
        Ok(())
    }
    fn accumulate(&mut self, b: &Budget) {
        add(&mut self.accepted, b.accepted);
        add(&mut self.interrill, b.interrill);
        add(&mut self.rill, b.rill);
        add(&mut self.deposited, b.deposited);
        add(&mut self.exported, b.exported);
        self.shear = self.shear.max(b.shear);
        self.capacity = self.capacity.max(b.capacity);
    }
}

// Effective wetted area, discharge for shear, and the separate fraction
// of mixed suspension actually leaving this control volume.
struct Contact {
    area: f64,
    slope: f64,
    q: f64,
    dt: f64,
    rain_rate: f64,
    interrill_runoff_m: f64,
    water: Strip,
    volume: f64,
}

struct Physics {
    particles: [ErosionParticleClass; 5],
    cover: ErosionRillCoverInputs,
    delivery: InterrillDelivery,
    slopes: Vec<f64>,
    sand: f64,
    spacing: f64,
    width: f64,
    area: f64,
    critical: f64,
    kr: f64,
    ki: f64,
    temporary: bool,
}

// Sample at each physical strip center on the OFE's own profile.
// Input distances may be absolute or normalized.
fn strip_slope(
    points: &[openwepp_input_contract::parsers::slope::SlopePoint],
    i: usize,
    cells: usize,
) -> f64 {
    let x = (i as f64 + 0.5) / cells as f64 * points.last().unwrap().xinput;
    let j = points
        .partition_point(|p| p.xinput < x)
        .clamp(1, points.len() - 1);
    let (a, b) = (&points[j - 1], &points[j]);
    a.slpinp + (b.slpinp - a.slpinp) * (x - a.xinput) / (b.xinput - a.xinput)
}

impl Physics {
    fn new(
        plane: &SlopeOfe,
        soil: &SoilOfe,
        ini: &InitialCroplandData,
        day: &Daily,
        cells: usize,
    ) -> Result<Self, DirectRuntimeError> {
        let s = &day.surface;
        let particles = particles(&day.top)?;
        let adj = factors(day, soil)?;
        let slopes = (0..cells)
            .map(|i| {
                if day.contour.is_some() {
                    return f64::from(s.slope);
                }
                strip_slope(&plane.points, i, cells)
            })
            .collect();
        Ok(Self {
            particles,
            cover: ErosionRillCoverInputs {
                rilcov: s.rill_cover.into(),
                canhgt_m: day.post_growth_canopy_height_m.into(),
                hmax_m: s.max_height_m.into(),
                flivmx: s.max_live_friction.into(),
            },
            delivery: erosion_interrill_delivery(true, s.roughness_m.into(), &particles)?,
            slopes,
            sand: day.top.sand.into(),
            spacing: day.contour.map_or(s.rill_spacing_m, |c| c.spacing).into(),
            width: plane.fwidth,
            area: f64::from(plane.fwidth as f32 * plane.slplen as f32),
            critical: soil.shcrit * adj.tcadjf,
            kr: if day.surface_frozen {
                0.
            } else {
                soil.kr * adj.kradjf
            },
            ki: soil.ki * adj.kiadjf * f64::from(day.nozzle_energy),
            temporary: ini.rtyp == 1,
        })
    }

    fn accept(&self, packet: &Crossing, top: &mut f64) -> Result<(), String> {
        // SHEART sees discharge per receiving rill, even for unequal widths.
        erosion_sheart(
            packet.volume / packet.duration / self.width * self.spacing,
            packet.slope,
            &self.cover,
            top,
            self.spacing,
            self.temporary,
        )
        .map(|_| ())
        .map_err(|e| e.to_string())
    }

    // Integrate Kr (tau - tau_c) (1 - G/Tc) over a mixed volume with
    // constant hydraulics. Capacity here is kg suspended at Tc/Q.
    fn rill(&self, tau: f64, capacity: f64, load: f64, wetted: f64, dt: f64) -> f64 {
        if tau <= self.critical || load >= capacity {
            return 0.;
        }
        let potential = self.kr * (tau - self.critical) * wetted * dt;
        (capacity - load) * -(-potential / capacity).exp_m1()
    }

    fn cell(
        &self,
        contact: Contact,
        width: f64,
        stock: &mut Load,
        source: Source,
        budget: &mut Budget,
        exchange: &mut Exchange,
        gross: &mut [f64; 2],
    ) -> Result<Load, DirectRuntimeError> {
        let Contact {
            area,
            slope,
            q,
            dt,
            rain_rate,
            interrill_runoff_m,
            water,
            volume,
        } = contact;
        let mut capacity = 0.;
        let mut shares = [0.; 5];
        let mut tau = 0.;
        let mut wetted = 0.;
        let mut inter = 0.;
        if q > 0. {
            let h = erosion_rill_hydraulics(
                q / self.width * self.spacing,
                &ErosionShearSlopes {
                    cnslp: slope,
                    slpend: slope,
                },
                &self.cover,
                width,
                self.spacing,
                self.temporary && width == 0.,
            )?;
            tau = h.shrsol_pa;
            let (tc, mix) = erosion_yalin_with_class_shares(tau, &self.particles, self.sand)?;
            let fraction = h.width_m / self.spacing;
            wetted = area * fraction;
            let rate = tc * self.width * fraction;
            capacity = rate / q * volume;
            shares = mix;
            budget.shear = budget.shear.max(tau);
            budget.capacity = budget.capacity.max(rate);
            if rain_rate > 0. && interrill_runoff_m > 0. {
                inter = erosion_detinr(
                    self.ki,
                    1.,
                    rain_rate,
                    interrill_runoff_m,
                    dt,
                    self.delivery.ratio,
                    self.spacing,
                    h.width_m,
                )? * wetted
                    * dt;
            }
        }
        let splash = self.delivery.fractions.map(|f| f * inter);
        add(&mut budget.interrill, splash);
        stock.insert(source, splash);
        let available = stock.classes();
        let rill = self.rill(tau, capacity, total(available), wetted, dt);
        let detached = self.particles.map(|p| p.frac * rill);
        add(&mut budget.rill, detached);
        gross[0] += (inter + rill) / self.width;

        // ENRICH uses class settling speed and capacity shares. Relax
        // overloaded suspension over the actual wet depth V/A. Infiltration
        // removes no minerals. A stranded load deposits in its own strip.
        let fraction = if volume == 0. {
            [1.; 5]
        } else if total(available) > capacity {
            let beta = if rain_rate > 0. { 0.5 } else { 1. };
            std::array::from_fn(|k| {
                if available[k] == 0. {
                    return 0.;
                }
                let surplus = (1. - capacity * shares[k] / available[k]).max(0.);
                surplus * -(-beta * self.particles[k].fall_m_s * wetted * dt / volume).exp_m1()
            })
        } else {
            [0.; 5]
        };
        let deposit = stock.withdraw(fraction);
        exchange.deposited.mix(&deposit);
        let settled = deposit.classes();
        add(&mut budget.deposited, settled);
        gross[1] -= total(settled) / self.width;
        stock.insert(source, detached);
        Ok(if water.out > 0. {
            stock.withdraw([water.out / water.mobile; 5])
        } else {
            Load::default()
        })
    }
}

impl State {
    // A neighbor's discharge enters *after* this strip advances. The
    // receiving OFE, by contrast, accepts a shared-face crossing at start.
    fn advance(
        &mut self,
        physics: &Physics,
        step: &Step,
        source: Source,
        widths: (f64, f64),
        arrivals: &[Crossing],
        exchange: &mut Exchange,
        gross: &mut [[f64; 2]],
    ) -> Result<(Budget, Load), String> {
        let cells = self.mobile.len();
        debug_assert_eq!(cells, step.strips.len());
        let (opening, before) = self.class_stock();
        let mut budget = Budget::default();
        for a in arrivals {
            self.mobile[0].mix(&a.load);
            exchange.accepted.mix(&a.load);
            add(&mut budget.accepted, a.load.classes());
        }
        let mut moving = Load::default();
        for (i, (cell, water)) in self
            .mobile
            .iter_mut()
            .zip(step.strips.iter().copied())
            .enumerate()
        {
            let out = physics
                .cell(
                    Contact {
                        area: physics.area / cells as f64,
                        slope: physics.slopes[i],
                        q: water.out * (physics.area / cells as f64) / step.dt,
                        dt: step.dt,
                        rain_rate: step.rain_rate,
                        interrill_runoff_m: water.spill,
                        water,
                        volume: (physics.area / cells as f64) * water.mobile,
                    },
                    if i == 0 && source.0 > 1 && widths.1 > 0. {
                        widths.1
                    } else {
                        widths.0
                    },
                    cell,
                    source,
                    &mut budget,
                    exchange,
                    &mut gross[i],
                )
                .map_err(|e| format!("{e} at strip {}, time {} s", i + 1, step.end))?;
            cell.mix(&moving);
            moving = out;
        }
        budget.exported = moving.classes();
        exchange.exported.mix(&moving);
        let (closing, after) = self.class_stock();
        let terms = cells + before + after + arrivals.iter().map(|a| a.load.0.len()).sum::<usize>();
        budget.check(opening, closing, terms)?;
        add(&mut self.bed, budget.deposited);
        Ok((budget, moving))
    }

    fn mixed_furrow(
        &mut self,
        p: &Physics,
        s: &Interval,
        source: Source,
        width: f64,
        exchange: &mut Exchange,
        gross: &mut [f64; 2],
    ) -> Result<Budget, String> {
        let stock = &mut self.furrows.entry(s.source_day).or_default().loads[0];
        let opening = stock.classes();
        let mut b = Budget::default();
        // FURRUN supplies only the end discharges. Integrate a linear
        // discharge profile over the wetted length. Inlet shuts off at
        // cutoff, toe shear persists. No splash or extra hydraulic delay.
        let mobile = s.outlet + s.closing;
        let contact = Contact {
            area: p.area * s.wetted_fraction,
            slope: p.slopes.iter().sum::<f64>() / CELLS as f64,
            q: 0.5 * (s.head + s.outlet) * p.area / s.dt,
            dt: s.dt,
            rain_rate: 0.,
            interrill_runoff_m: 0.,
            water: Strip {
                spill: 0.,
                mobile,
                out: s.outlet,
            },
            volume: mobile * p.area,
        };
        let out = p
            .cell(contact, width, stock, source, &mut b, exchange, gross)
            .map_err(|e| e.to_string())?;
        b.exported = out.classes();
        b.check(opening, stock.classes(), 2 + stock.0.len() + out.0.len())?;
        if stock.0.is_empty() {
            self.furrows.remove(&s.source_day);
        }
        exchange.exported.mix(&out);
        add(&mut self.bed, b.deposited);
        Ok(b)
    }

    fn spatial_furrow(
        &mut self,
        p: &Physics,
        s: &Interval,
        source: Source,
        width: f64,
        exchange: &mut Exchange,
        gross: &mut [[f64; 2]],
    ) -> Result<Budget, String> {
        let profile = self.furrows.entry(s.source_day).or_default();
        let opening = profile.inventory();
        let mut b = Budget::default();
        let mut out = Load::default();
        // Allocate infiltration and closing water by wet area. Each
        // withdrawal is limited by the water reaching that strip. Pass
        // unmet demand down the profile, never borrow from the toe.
        let mut remaining = s.entry + s.closing;
        let retained = if remaining > 0. {
            s.closing / remaining
        } else {
            0.
        };
        let area = s.wet.iter().sum::<f64>();
        if area == 0. && (s.closing > 0. || s.outlet > 0.) {
            return Err("mobile furrow water outside the wetted profile".into());
        }
        let mut face = s.head;
        let mut carry = 0.;
        let last = (0..CELLS)
            .rfind(|&i| s.wet[i] > 0. || profile.water[i] > 0.)
            .unwrap_or(0);
        for i in 0..=last {
            let supply = face + profile.water[i];
            let demand = if i == last {
                remaining
            } else {
                carry + (s.entry + s.closing) * s.wet[i] / area
            };
            let used = demand.min(supply).min(remaining);
            carry = demand - used;
            remaining -= used;
            profile.water[i] = used * retained;
            let leaving = if i == last { s.outlet } else { supply - used };
            let mobile = leaving + profile.water[i];
            let stock = &mut profile.loads[i];
            stock.mix(&out);
            let contact = Contact {
                area: p.area * s.wet[i],
                slope: p.slopes[i],
                q: 0.5 * (face + leaving) * p.area / s.dt,
                dt: s.dt,
                rain_rate: 0.,
                interrill_runoff_m: 0.,
                water: Strip {
                    spill: 0.,
                    mobile,
                    out: leaving,
                },
                volume: mobile * p.area,
            };
            out = p
                .cell(
                    contact,
                    width,
                    stock,
                    source,
                    &mut b,
                    exchange,
                    &mut gross[i],
                )
                .map_err(|e| e.to_string())?;
            face = leaving;
        }
        b.exported = out.classes();
        b.check(opening, profile.inventory(), CELLS + out.0.len())?;
        if s.closing == 0. {
            self.furrows.remove(&s.source_day);
        }
        exchange.exported.mix(&out);
        add(&mut self.bed, b.deposited);
        Ok(b)
    }

    fn receive(&mut self, incoming: Vec<Crossing>) -> Vec<Crossing> {
        let mut due = std::mem::take(&mut self.transit);
        for mut packet in incoming {
            if packet.at_s == 24. * HOUR {
                packet.at_s = 0.;
                self.transit.push(packet);
            } else {
                due.push(packet);
            }
        }
        due
    }
}

#[derive(Default)]
pub(crate) struct Chain {
    durations: [usize; 24],
    bins: Ledger,
    departing: Vec<Crossing>,
    pub exchange: Exchange,
    pub arrivals: Option<Box<crate::pass_day::Arrivals>>,
    pub hourly_kg: [f64; 24],
    opening_kg: f64,
    closing_kg: f64,
    updates: usize,
}

// Intersect each accepted flux interval with the receiving clock. The
// furrow and direct fluxes can straddle adjacent steps.
fn record_departure(
    rows: &mut crate::pass_day::Arrivals,
    start: f64,
    end: f64,
    dt: f64,
    v: f64,
    kg: Classes,
) {
    const STEP: f64 = crate::pass_day::STEP_SECONDS as f64;
    let last = (end / STEP).ceil() as usize;
    let mut remaining = dt;
    for i in (0..last).rev() {
        // The absolute end time can round down when adding dt. Give the
        // opening bin the remainder so nothing leaks before the start.
        let left = i as f64 * STEP;
        let overlap = if start >= left {
            remaining
        } else {
            remaining.min(end.min(left + STEP) - left)
        };
        let share = overlap / dt;
        rows[i][0] += v * share;
        for (x, m) in rows[i][1..].iter_mut().zip(kg) {
            *x += m * share;
        }
        remaining -= overlap;
        if remaining <= 0. {
            break;
        }
    }
}

impl Chain {
    // Paired HBP requires det - dep = export and has no mobile-stock
    // field. Recognize detachment there when material finishes its trip
    // (deposits or exits). Parquet retains the daily station totals.
    pub fn completed(&self, det: f64, dep: f64) -> Result<f64, String> {
        let recognized = det + self.opening_kg - self.closing_kg;
        let completed = dep + self.hourly_kg.iter().sum::<f64>();
        let scale = det + self.opening_kg + self.closing_kg + completed;
        let bound = (16 * self.updates + 24) as f64 * f64::EPSILON * scale;
        if (recognized - completed).abs() > bound {
            return Err(format!(
                "timed hillslope mass imbalance: {recognized} vs {completed} kg"
            ));
        }
        // Sum the two nonnegative fates to avoid cancellation on days
        // when virtually all newly detached material remains suspended.
        Ok(completed)
    }

    #[allow(clippy::too_many_arguments)]
    pub fn route<const DISTRIBUTED: bool>(
        &mut self,
        source: Source,
        state: &mut State,
        plane: &SlopeOfe,
        soil: &SoilOfe,
        ini: &InitialCroplandData,
        day: &Daily,
        flow: &Flow,
        history: &History,
        top_width: &mut f64,
        trace: bool,
    ) -> Result<(f32, f64, Option<Boundary>), String> {
        let cells = state.mobile.len();
        let mut p = Physics::new(plane, soil, ini, day, cells).map_err(|e| e.to_string())?;
        if !history.furrow.is_empty() && day.water[0] == 0. {
            // CONTIN evaluates dry irrigation before WATBAL growth.
            p.cover.canhgt_m = day.surface.canopy_height_m.into();
        }
        let (mobile, pending, _) = state.stocks();
        self.opening_kg += total(mobile) + total(pending);
        self.updates += cells * (1 + history.steps.len())
            + history.furrow.len() * if history.spatial_furrow { CELLS } else { 1 };
        let due = state.receive(std::mem::take(&mut self.departing));
        // The water solver combines simultaneous midnight direct and
        // return volumes into one opening intake. Check every subsequent
        // acceptance at its exact endpoint too, before processing any load.
        let mut packets = due.iter().peekable();
        for water in &history.intake {
            let volume = if !history.connected && water.at_s == 0. {
                let mut opening = 0.;
                while let Some(a) = packets.next_if(|a| a.at_s == 0.) {
                    opening += a.volume;
                }
                opening
            } else {
                packets
                    .next_if(|a| a.at_s == water.at_s)
                    .map_or(0., |a| a.volume)
            };
            if volume != water.volume() {
                return Err(format!(
                    "sediment intake {volume} m³ differs from water {} m³ at {} s",
                    water.volume(),
                    water.at_s
                ));
            }
        }
        if packets.next().is_some() {
            return Err("sediment crossing without accepted water".into());
        }
        self.hourly_kg = [0.; 24];
        let arrivals = self
            .arrivals
            .insert(Box::new([[0.; 6]; crate::pass_day::INTERVALS]));
        self.exchange = Exchange {
            opening: state.inventory(),
            ..Default::default()
        };
        let mut gross = if DISTRIBUTED {
            Vec::new()
        } else {
            vec![[0.; 2]; cells]
        };
        let mut daily_inputs = None;
        let mut bins = std::mem::take(&mut self.bins);
        if DISTRIBUTED {
            distributed::begin_day(&mut bins, &mut state.pending);
        }
        let mut stations = Stations::default();
        let mut interrill_kg = 0.;
        let mut width = day.surface.rill_width_m;
        let mut next = 0;
        let mut clocked_rock = history.rock_intervals.iter().peekable();
        let mut steps = history.steps.replay().peekable();
        let mut tails = history.furrow.iter().peekable();

        let mut mixed_gross = [0.; 2];
        let mut daily = Budget::default();
        let mut peak_shear = 0_f64;
        let mut intensity = 0.;
        let mut wet_hours = 0;
        let grade = f64::from(day.surface.slope);
        let slopes = ErosionShearSlopes {
            cnslp: grade,
            slpend: if day.contour.is_some() {
                grade
            } else {
                plane.points.last().unwrap().slpinp
            },
        };
        for h in 0..24 {
            let end = (h + 1) as f64 * HOUR;
            let rock = history.rock_m[h] * history.area_m2;
            if rock > 0. {
                let start = end - HOUR;
                if !clocked_rock.peek().is_some_and(|a| a.at_s < end) {
                    record_departure(arrivals, start, end, HOUR, rock, [0.; 5]);
                    self.departing.push(Crossing {
                        at_s: start,
                        volume: rock,
                        duration: HOUR,
                        slope: slopes.slpend,
                        load: Load::default(),
                    });
                }
                self.bins
                    .entry(h * 60)
                    .or_default()
                    .append(0., rock, [0.; 5], None);
            }
            let begin_hour = self.departing.len();
            let opening = if trace && !DISTRIBUTED {
                state.inventory().classes()
            } else {
                [0.; 5]
            };
            let first = next;
            let mut hour = Budget::default();
            let mut count = 0;
            let mut accepted = 0.;
            let mut volume = rock;
            let prior = (width, *top_width);
            while let Some((step, full)) = steps.next_if(|(s, _)| s.end <= end) {
                count += 1;
                let begin = next;
                while let Some(a) = due.get(next).filter(|a| a.at_s <= step.start) {
                    if a.at_s != step.start {
                        return Err(format!(
                            "missed crossing at {} s before {} s",
                            a.at_s, step.start
                        ));
                    }
                    accepted += a.volume;
                    if DISTRIBUTED {
                        // Incoming shear is evaluated by PARAM at the interval rate.
                        // Only Gilley width carries forward from each water packet.
                        let q = a.volume / a.duration / p.width * p.spacing;
                        *top_width = gilley_width(q.abs(), *top_width, p.spacing, p.temporary);
                    } else {
                        p.accept(a, top_width)?;
                    }
                    next += 1;
                }
                let (exported, load) = if DISTRIBUTED {
                    ([0.; 5], Load::default())
                } else {
                    let (balance, load) = state.advance(
                        &p,
                        &full.expect("strip sediment needs full steps"),
                        source,
                        (width.into(), *top_width),
                        &due[begin..next],
                        &mut self.exchange,
                        &mut gross,
                    )?;
                    hour.accumulate(&balance);
                    (balance.exported, load)
                };
                let direct = step.depth * p.area;
                if direct > 0. {
                    record_departure(arrivals, step.start, step.end, step.dt, direct, exported);
                    volume += direct;
                    self.departing.push(Crossing {
                        at_s: if history.connected {
                            step.start
                        } else {
                            step.end
                        },
                        volume: direct,
                        duration: step.dt,
                        slope: slopes.slpend,
                        load,
                    });
                }
            }
            while let Some(step) = tails.next_if(|s| s.end <= end) {
                count += 1;
                let b = if history.spatial_furrow {
                    state.spatial_furrow(
                        &p,
                        step,
                        source,
                        width.into(),
                        &mut self.exchange,
                        &mut gross,
                    )?
                } else {
                    state.mixed_furrow(
                        &p,
                        step,
                        source,
                        width.into(),
                        &mut self.exchange,
                        &mut mixed_gross,
                    )?
                };
                record_departure(
                    arrivals,
                    step.end - step.dt,
                    step.end,
                    step.dt,
                    step.outlet * p.area,
                    b.exported,
                );
                volume += step.outlet * p.area;
                if trace {
                    eprintln!(
                        "furrow_interval={step:?} detached_kg={:?} deposited_kg={:?} exported_kg={:?} mobile_kg={:?}",
                        b.rill,
                        b.deposited,
                        b.exported,
                        state.inventory().classes()
                    );
                }
                hour.accumulate(&b);
            }
            // Retain the hourly Gilley width clock used by the water
            // calculation. Update at hour close so no earlier
            // strip uses the width from a later discharge.
            let hydraulic_length = day.contour.map_or(plane.slplen, |c| f64::from(c.length));
            let q = flow.water[h] * hydraulic_length / HOUR;
            if q > 0. {
                let r = erosion_rill_hydraulics(
                    q * p.spacing,
                    &slopes,
                    &p.cover,
                    width.into(),
                    p.spacing,
                    p.temporary,
                )
                .map_err(|e| e.to_string())?;
                width = r.width_m as f32;
                peak_shear = peak_shear.max(r.shrsol_pa);
            }
            // WATBAL saturation return originates at the toe. It has
            // traversed no erodible strip on this OFE. Its first erosive
            // contact is the next OFE after the hour closes.
            let returned = history.returns_m3[h];
            if DISTRIBUTED {
                let interval = flow.interval(h);
                stations.interrill = 0.;
                distributed::Hour {
                    physics: &p,
                    source,
                    h,
                    plane,
                    soil,
                    ini,
                    day,
                    width: prior.0,
                    top: *top_width,
                    dt: self.durations[h],
                }
                .sweep(
                    &mut daily_inputs,
                    &mut self.exchange,
                    &mut hour.exported,
                    &mut gross,
                    &mut stations,
                    arrivals,
                    &mut state.bed,
                    if history.connected {
                        std::slice::from_ref(&interval)
                    } else {
                        &history.minute[h * 60..(h + 1) * 60]
                    },
                    &mut bins,
                    &due[first..next],
                    &self.departing[begin_hour..],
                    returned,
                    &mut self.bins,
                )?;
                // Match SLOSS's hourly accumulation for interrill delivery.
                interrill_kg += stations.interrill;
                if trace && (first < next || volume + returned > 0.) {
                    eprintln!(
                        "sediment ofe={} hour={} minutes={} accepted_m3={accepted} outlet_m3={} interrill_kg={:?} exported_kg={:?}",
                        source.0,
                        h + 1,
                        self.durations[h],
                        volume + returned,
                        p.delivery
                            .fractions
                            .map(|fraction| fraction * stations.interrill),
                        hour.exported
                    );
                }
            }
            // Dated rock crosses with its supplying interval. Insert it
            // after the donor erosion solve so it carries no detached load.
            while let Some(a) = clocked_rock.next_if(|a| a.at_s < end) {
                let dt = crate::pass_day::STEP_SECONDS as f64;
                record_departure(arrivals, a.at_s, a.at_s + dt, dt, a.direct_m3, [0.; 5]);
                let i = self.departing[begin_hour..].partition_point(|p| p.at_s < a.at_s);
                self.departing.insert(
                    begin_hour + i,
                    Crossing {
                        at_s: a.at_s,
                        volume: a.direct_m3,
                        duration: dt,
                        slope: slopes.slpend,
                        load: Load::default(),
                    },
                );
            }
            if returned > 0. {
                // The terminal pass represents the source hour. At internal
                // boundaries the completed soil volume feeds the next hour.
                record_departure(arrivals, end - HOUR, end, HOUR, returned, [0.; 5]);
                volume += returned;
                self.departing.push(Crossing {
                    at_s: end,
                    volume: returned,
                    duration: HOUR,
                    slope: slopes.slpend,
                    load: Load::default(),
                });
            }
            if (volume - flow.water[h] * p.area).abs()
                > (self.departing.len() + cells + 2 * count) as f64 * f64::EPSILON * volume
            {
                return Err(format!(
                    "hour {} sediment carrier differs from water",
                    h + 1
                ));
            }
            self.hourly_kg[h] = total(hour.exported);
            if flow.excess[h] > 0. {
                wet_hours += 1;
                intensity += flow.rain[h] / HOUR;
            }
            if trace
                && !DISTRIBUTED
                && (first < next
                    || volume > 0.
                    || total(opening) > 0.
                    || total(hour.interrill) > 0.)
            {
                let closing = state.inventory().classes();
                eprintln!(
                    "sediment ofe={} hour={} accepted_m3={accepted} outlet_m3={volume} steps={count} first_in_s={:?} opening_kg={opening:?} accepted_kg={:?} interrill_kg={:?} rill_kg={:?} deposited_kg={:?} exported_kg={:?} closing_kg={closing:?} max_shear_pa={} critical_pa={} max_capacity_kg_s={} initial_rill_m={} initial_top_m={} rill_m={width} top_m={top_width}",
                    source.0,
                    h + 1,
                    due[first..next].first().map(|a| a.at_s),
                    hour.accepted,
                    hour.interrill,
                    hour.rill,
                    hour.deposited,
                    hour.exported,
                    hour.shear,
                    p.critical,
                    hour.capacity,
                    prior.0,
                    prior.1
                );
            }
            daily.accumulate(&hour);
        }
        if !bins.is_empty() || next != due.len() || steps.next().is_some() || tails.next().is_some()
        {
            return Err("unconsumed sediment interval".into());
        }
        if !history.furrow.is_empty() && !history.spatial_furrow {
            for x in &mut gross {
                x[0] += mixed_gross[0] / CELLS as f64;
                x[1] += mixed_gross[1] / CELLS as f64;
            }
        }
        if let Some(link) = &state.pending {
            self.exchange.pending.mix(&link.origins);
        }
        self.exchange.closing = state.inventory();
        for crossing in &state.transit {
            self.exchange.pending.mix(&crossing.load);
        }
        let (mobile, pending, _) = state.stocks();
        self.closing_kg += total(mobile) + total(pending);
        let kg = total(daily.exported);
        let (det, dep, interrill) = if DISTRIBUTED {
            (stations.det, stations.dep, interrill_kg)
        } else {
            (
                total(daily.interrill) + total(daily.rill),
                total(daily.deposited),
                total(daily.interrill),
            )
        };
        if peak_shear == 0. && det + dep + kg == 0. {
            return Ok((width, 0., None));
        }
        let fractions = if kg > 0. {
            daily.exported.map(|m| m / kg)
        } else {
            [0.; 5]
        };
        let enrichment = if kg > 0. {
            let clay = f64::from(day.top.clay);
            let input = Wave1EnrichmentInputs {
                classes: p.particles,
                fidel: p.delivery.fractions,
                tcf1: [0.; 5],
                ssasol: erosion_surface_soil_ssa(
                    p.sand,
                    1. - p.sand - clay,
                    clay,
                    day.top.organic.into(),
                )
                .map_err(|e| e.to_string())?,
                inflow_fractions: Some(fractions),
            };
            // The blend is already resolved by source and class. Use the
            // terminal ENRICH evaluation with no further detachment.
            let mut e = Wave1EnrichmentState::initialize(&input, true, true, 1.);
            e.terminal(&input, 0., 1., true)
                .map_err(|e| e.to_string())?;
            e.enrichment_ratio.unwrap()
        } else {
            0.
        };
        let friction = f64::from(crate::event::rill_friction(&day.surface));
        let boundary = Boundary {
            composition: None,
            fractions,
            det,
            dep,
            gross,
            slopes,
            friction,
            enrichment,
            radius: peak_shear * friction / (1.11 * 9810. * grade),
            intensity_m_s: intensity / f64::from(wet_hours.max(1)),
            interrill_kg_m2: interrill / p.area,
            // Only the legacy steady route reads the polynomials.
            loads: vec![],
            load_scale_kg_m: 0.,
            shear: (0., 0., 0.),
            transport: (0., 0., 0.),
        };
        Ok((width, kg / p.width, Some(boundary)))
    }
}

#[cfg(test)]
mod tests;

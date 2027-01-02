//! Wave-1 on accepted distributed water. The whole hill shares one
//! interval clock. Direct water carries a constant class concentration
//! until the next solve. Rock supplies the current hour, soil the next.
use super::*;
use crate::continuous::hourly::Minute;

#[derive(Default)]
pub(super) struct Stations {
    pub det: f64,
    pub dep: f64,
    pub interrill: f64,
}

// The ledger owns one ordered chain. A direct packet moves it to the
// next OFE. Only an actual split needs to copy pending work.
#[derive(Debug, Clone, PartialEq)]
struct Carry {
    inlet: Inlet,
    pending: Vec<Pending>,
}

#[derive(Debug, Clone, PartialEq)]
struct Pending {
    profile: TransportProfile,
    upper: (f64, f64),
    hydro: ErosionRillHydraulics,
    classes: Arc<[ErosionParticleClass; 5]>,
    sand: f64,
}

impl Carry {
    fn resolve(&self) -> Result<Inlet, DirectRuntimeError> {
        // Until the chain is evaluated, inlet.transport is its starting
        // polynomial. Every other field describes the current outlet.
        let mut inlet = self.inlet;
        for p in &self.pending {
            let h = p.hydro;
            let t = erosion_transport_coefficients(h.shrsol_pa, h.shrend_pa, &p.classes, p.sand)?;
            let (tcprev, ktrprv) = upper_transport(p.upper.0, p.upper.1, &p.classes, p.sand)?;
            inlet.transport =
                p.profile
                    .finish(inlet.transport, tcprev, ktrprv, t.tcend_kg_s_m, t.ktrato);
        }
        Ok(inlet)
    }
}

#[derive(Clone, Default, Debug, PartialEq)]
pub(super) struct Link {
    pub origins: Load,
    direct: f64,
    returned: f64,
    pub kg: Classes,
    boundary: Option<Box<Carry>>,
}

impl Link {
    pub(super) fn add_clean_return(&mut self, water: f64) {
        self.returned += water;
    }

    // Rock and soil supply clean water. Only a direct packet conveys
    // the upstream sediment solution to the receiving interval.
    fn append(&mut self, direct: f64, returned: f64, kg: Classes, b: Option<Box<Carry>>) {
        self.direct += direct;
        self.returned += returned;
        add(&mut self.kg, kg);
        if direct > 0. {
            self.boundary = b;
        }
    }
}

type Minutes = [Minute];

// Use the five-minute hydrograph clock for rainfall, excess, changing
// flow or a wet outlet. Resolve short direct pulses on the minute grid
// even when a pulse crosses an hourly soil update (S4, 1641).
fn schedule(series: &[&Minutes], h: usize) -> usize {
    let mut outlet = 60;

    let start = h * 60;
    for (k, data) in series.iter().enumerate() {
        if data.is_empty() {
            continue;
        }
        let hour = &data[start..start + 60];
        let wet = |x: &Minute| x.direct > 0.;
        if hour.iter().any(|x| x.rain > 0. || x.excess > 0.) {
            outlet = outlet.min(5);
        }
        if !hour.iter().any(wet) {
            continue;
        }
        let mixed = !hour.iter().all(wet);
        if mixed || k + 1 == series.len() {
            outlet = outlet.min(5);
        }
        if !mixed {
            continue;
        }
        let mut j = start;
        while j < start + 60 {
            if !wet(&data[j]) {
                j += 1;
                continue;
            }
            // A run shorter than one soil hour can fit inside the S3
            // test. Treat unknown support beyond the day conservatively.
            let before = data[..j]
                .iter()
                .rev()
                .take(60)
                .take_while(|x| wet(x))
                .count();
            let count = data[j..].iter().take(60).take_while(|x| wet(x)).count();
            if before + count < 60 {
                return 1;
            }
            j += count;
        }
    }
    outlet
}

impl Chain {
    pub(crate) fn prepare(&mut self, days: &[Daily]) {
        if days.len() > 1 {
            self.durations = [60; 24];
            return;
        }
        let series: Vec<&Minutes> = days
            .iter()
            .map(|d| d.history.as_ref().map_or(&[][..], |x| x.minute.as_slice()))
            .collect();
        self.durations = std::array::from_fn(|h| schedule(&series, h));
    }
}

// Minute of acceptance on the receiver, including 1440 for tomorrow.
pub(super) type Ledger = std::collections::BTreeMap<usize, Link>;

pub(super) struct Hour<'a> {
    pub physics: &'a Physics,
    pub source: Source,
    pub h: usize,
    pub plane: &'a SlopeOfe,
    pub soil: &'a SoilOfe,
    pub ini: &'a InitialCroplandData,
    pub day: &'a Daily,
    pub width: f32,
    pub top: f64,
    pub dt: usize,
}

// At a dry toe the distributed sweep always uses the full OFE (or
// contour) length. XINFLO then gives qostar = -1 and maps each linear
// slope a*x+b to (1-x)*(a*x+b). Check the interior as well as both ends.
fn dry_below_critical(segments: &[DirectWave1SlopeSegment], critical: f64) -> bool {
    critical.is_finite()
        && critical >= 0.
        && segments.iter().all(|s| {
            wave1_xcrit(-s.a, s.a - s.b, s.b, critical, s.xu, s.xl)
                .is_ok_and(|c| c.regime == Wave1ShearRegime::BelowCritical)
        })
}

impl Hour<'_> {
    // The connected sweep supplies full-length intervals. With no
    // incoming load, PARAM can still supply interrill sediment when
    // discharge increases during rainfall excess.
    fn wet_zero(
        &self,
        step: &Quantum<'_>,
        qin: f64,
        previous: &mut Option<Box<Carry>>,
        c: &DailyInputs,
    ) -> Result<bool, DirectRuntimeError> {
        if self.day.contour.is_some()
            || !step.peak.is_normal()
            || !self.day.history.as_ref().is_some_and(|h| h.connected)
        {
            return Ok(false);
        }
        let qout = f64::from(step.peak) * f64::from(step.length);
        let q = step.peak * step.length;
        if !q.is_normal()
            || q <= 0.
            || (qout > qin && step.rows[0].rainfall_rate > 0. && step.rows[1].excess > 0.)
        {
            return Ok(false);
        }
        let p = self.physics;
        let slopes = ErosionShearSlopes {
            cnslp: self.day.surface.slope.into(),
            slpend: self.plane.points.last().unwrap().slpinp,
        };
        let hydro = erosion_rill_hydraulics(
            f64::from(q) * p.spacing,
            &slopes,
            &p.cover,
            self.width.into(),
            p.spacing,
            p.temporary,
        )?;
        let prior = previous.as_ref().filter(|_| qin > 0.);
        let upper = if let Some(old) = prior {
            let mut width = self.top;
            Some(upper_shears(
                qin * p.spacing,
                old.inlet.slopes,
                &p.cover,
                &mut width,
                p.spacing,
                p.temporary,
            )?)
        } else {
            None
        };
        let donor = prior.zip(upper).map(|(b, (_, avg))| (b.inlet.shear, avg));
        let Some(profile) =
            clean_profile(&c.segments, qout, qin, p.critical, hydro.shrsol_pa, donor)
        else {
            return Ok(false);
        };
        let fractions = prior.map_or_else(|| c.classes.map(|x| x.frac), |old| old.inlet.fractions);
        match profile.transport {
            CleanTransport::Ready(transport) => {
                *previous = Some(Box::new(Carry {
                    inlet: Inlet {
                        slopes,
                        shear: profile.shear,
                        transport,
                        fractions,
                    },
                    pending: Vec::new(),
                }));
            }
            CleanTransport::Deferred(profile_data) => {
                let out = previous
                    .as_mut()
                    .expect("continuity requires a direct donor");
                out.inlet.slopes = slopes;
                out.inlet.shear = profile.shear;
                out.pending.push(Pending {
                    profile: profile_data,
                    upper: upper.unwrap(),
                    hydro,
                    classes: Arc::clone(&c.classes),
                    sand: p.sand,
                });
            }
        }
        Ok(true)
    }

    // Only clean, fully absorbed water is eligible. A dry toe suppresses
    // interrill delivery, but rill detachment and redeposition can coexist.
    // Reuse the first successful solution's validated profile for this day.
    fn dry_zero(&self, qin: f64, cache: Option<&DailyInputs>) -> bool {
        let Some(c) = cache else {
            return false;
        };
        let p = self.physics;
        let slope = f64::from(self.day.surface.slope);
        let contour = self.day.contour.is_some();
        let slopes = ErosionShearSlopes {
            cnslp: slope,
            slpend: if contour {
                slope
            } else {
                self.plane.points[0].slpinp
            },
        };
        let width = f64::from(self.width);
        erosion_rill_mean(
            qin * p.spacing,
            &slopes,
            &p.cover,
            if contour { width.min(p.spacing) } else { width },
            p.spacing,
            p.temporary,
        )
        .is_ok_and(|h| dry_below_critical(&c.segments, p.critical / h.shrsol_pa))
    }

    #[allow(clippy::too_many_arguments)]
    pub(super) fn sweep(
        self,
        daily_inputs: &mut Option<Box<DailyInputs>>,
        exchange: &mut Exchange,
        hour_export: &mut Classes,
        gross: &mut Vec<[f64; 2]>,
        station: &mut Stations,
        arrivals: &mut crate::pass_day::Arrivals,
        bed: &mut Classes,
        minute: &Minutes,
        incoming: &mut Ledger,
        due: &[Crossing],
        packets: &[Crossing],
        returned: f64,
        out: &mut Ledger,
    ) -> Result<(), String> {
        if packets.is_empty() && due.is_empty() && returned == 0. {
            return Ok(());
        }
        let Self {
            physics: _,
            source,
            h,
            plane,
            soil,
            ini,
            day,
            width,
            top,
            dt,
        } = self;
        let seconds = (dt * 60) as f64;
        let (mut left, mut right) = (due, packets);
        for (idx, chunk) in minute.chunks(dt).enumerate() {
            let start = h * 60 + idx * dt;
            let end = (start + dt) as f64 * 60.;
            let (inlet, tail) = left.split_at(left.partition_point(|a| a.at_s < end));
            left = tail;
            let (departure, tail) = right.split_at(right.partition_point(|a| a.at_s <= end));
            right = tail;
            let mut link = incoming.remove(&start).unwrap_or_default();
            let accepted = inlet.iter().map(|a| a.volume).sum::<f64>();
            if (link.direct + link.returned - accepted).abs()
                > (inlet.len() + 3) as f64 * f64::EPSILON * accepted
            {
                return Err(format!(
                    "Wave-1 inlet differs from accepted water at minute {start}"
                ));
            }
            let ret = if (idx + 1) * dt == 60 { returned } else { 0. };
            let direct = chunk.iter().map(|a| a.direct).sum::<f64>();
            debug_assert_eq!(direct > 0., !departure.is_empty());
            if departure.is_empty() && inlet.is_empty() && ret == 0. {
                continue;
            }
            let face = departure.iter().map(|a| a.volume).sum::<f64>();
            let early = departure
                .iter()
                .filter(|a| a.at_s < end)
                .map(|a| a.volume)
                .sum::<f64>();
            let last = departure
                .iter()
                .filter(|a| a.at_s == end)
                .map(|a| a.volume)
                .sum::<f64>();
            let mut origins = Load::default();
            let load = total(link.kg);
            let mut b = link.boundary.take();
            let mut exported = [0.; 5];
            let (mut det, mut dep) = (0., 0.);
            let qin = accepted / plane.fwidth / seconds;
            if direct == 0. && load == 0. && qin > 0. && self.dry_zero(qin, daily_inputs.as_deref())
            {
                // Preserve existing gross changes and the normal station grid.
                // There is no direct carrier. Clean return still crosses below.
                gross.resize(DIRECT_WAVE1_GRID_POINTS - 1, [0.; 2]);
                b = None;
            } else if direct == 0. && qin == 0. {
                // Subnormal accepted volume underflowed qin to zero. With no
                // runoff and no shear, any incoming load deposits immediately.
                gross.resize(DIRECT_WAVE1_GRID_POINTS - 1, [0.; 2]);
                if load > 0. {
                    dep = load;
                    add(bed, link.kg);
                    exchange.accepted.mix(&link.origins);
                    exchange.deposited.mix(&link.origins);
                    gross[0][1] -= dep / plane.fwidth;
                    station.dep += dep;
                }
                b = None;
            } else if direct > 0. || accepted > 0. {
                let rain = chunk.iter().map(|a| a.rain).sum::<f64>();
                let excess = chunk.iter().map(|a| a.excess).sum::<f64>();
                let runoff = direct as f32;
                let peak = runoff / seconds as f32;
                let tail = (direct > 0. && !peak.is_normal()).then_some(direct);
                let mut rows = [crate::event::Row::default(); 2];
                rows[0].rainfall_rate = if day.melt {
                    0.
                } else {
                    (rain / seconds) as f32
                };
                rows[1].time = seconds as f32;
                rows[1].excess = excess as f32;
                if load > 0. {
                    b.as_mut().unwrap().inlet.fractions = link.kg.map(|m| m / load);
                }
                let mut top = top;
                let quantum = Quantum {
                    tail,
                    runoff,
                    peak,
                    duration: seconds as f32,
                    rows: &rows,
                    width,
                    length: plane.slplen as f32,
                };
                let context = |e: DirectRuntimeError| {
                    format!(
                        "Wave-1 minute {start}, duration {dt} min, inflow {qin} m²/s, runoff {direct} m, load {load} kg. {e}"
                    )
                };
                if load == 0.
                    && direct > 0.
                    && let Some(c) = daily_inputs.as_deref()
                    && self.wet_zero(&quantum, qin, &mut b, c).map_err(context)?
                {
                    gross.resize(DIRECT_WAVE1_GRID_POINTS - 1, [0.; 2]);
                } else {
                    // A dry receiver consumes the mixture but never uses
                    // the donor's capacity (PARAM requires both flows).
                    let prior = match b.as_deref() {
                        Some(previous) if direct > 0. && qin > 0. => {
                            Some(previous.resolve().map_err(context)?)
                        }
                        _ => b.as_deref().map(|v| v.inlet),
                    };
                    let (_, mass, mut solved) = solve::<true>(
                        plane,
                        soil,
                        ini,
                        day,
                        qin,
                        load / plane.fwidth,
                        &mut top,
                        prior,
                        quantum,
                        daily_inputs,
                    )
                    .map_err(context)?;

                    let boundary = solved.as_mut().ok_or_else(|| {
                        format!("missing active Wave-1 solution at minute {start}")
                    })?;
                    det = boundary.det;
                    dep = boundary.dep;
                    let splash = boundary.interrill_kg_m2 * plane.slplen * plane.fwidth;

                    if mass > 0. {
                        if face <= 0. {
                            return Err(format!("Wave-1 load without carrier at minute {start}"));
                        }
                        let sum = total(boundary.fractions);
                        exported = boundary.fractions.map(|x| mass * plane.fwidth * (x / sum));
                        if !exported.iter().all(|&v| v.is_finite() && v >= 0.) {
                            return Err(format!("invalid Wave-1 class export at minute {start}"));
                        }
                    }
                    let composition = boundary.composition.take().unwrap();
                    if load + det + dep + splash + mass > 0. {
                        let scale = boundary.load_scale_kg_m * plane.fwidth;
                        origins = account(
                            source,
                            &link.origins,
                            scale,
                            boundary,
                            direct == 0.,
                            composition,
                            bed,
                            exchange,
                        );
                    }
                    // Keep WEPP station increases and decreases in the report. Integrate
                    // the two signs separately if spatial retry subdivided a report cell.
                    let cells = DIRECT_WAVE1_GRID_POINTS - 1;
                    let n = boundary.loads.len() - 1;
                    debug_assert_eq!(n % cells, 0);
                    if n == cells {
                        accumulate_cells(gross, &boundary.loads, boundary.load_scale_kg_m);
                    } else {
                        gross.resize(cells, [0.; 2]);
                        for (i, pair) in boundary.loads.windows(2).enumerate() {
                            let change = (pair[1] - pair[0]) * boundary.load_scale_kg_m;
                            gross[i / (n / cells)][usize::from(change < 0.)] += change;
                        }
                    }
                    station.det += det;
                    station.dep += dep;
                    station.interrill += splash;
                    add(hour_export, exported);
                    if mass > 0. {
                        if day.history.as_ref().is_some_and(|h| h.connected) {
                            // Each face is one complete reporting interval.
                            for p in departure {
                                record_departure(
                                    arrivals,
                                    p.at_s,
                                    p.at_s + p.duration,
                                    p.duration,
                                    0.,
                                    exported.map(|m| m * (p.volume / face)),
                                );
                            }
                        } else {
                            record_classes(arrivals, departure, face, exported);
                        }
                    }

                    b = Some(Box::new(Carry {
                        inlet: boundary.inlet(),
                        pending: Vec::new(),
                    }));
                }
            }
            let part = |v: f64| {
                if v > 0. {
                    exported.map(|m| m * (v / face))
                } else {
                    [0.; 5]
                }
            };
            let late = part(last);
            // Crossings exactly on the end time enter the next interval.
            if early > 0. {
                let dst = out.entry(start).or_default();
                transfer(dst, &origins, early / face);
                dst.append(
                    early,
                    0.,
                    part(early),
                    if last > 0. { b.clone() } else { b.take() },
                );
            }
            if last + ret > 0. {
                let dst = out.entry(start + dt).or_default();
                if last > 0. {
                    transfer(dst, &origins, last / face);
                }
                dst.append(last, ret, late, b);
            }
            let supply = load + det;
            let spent = total(exported) + dep;
            if !mass_balanced(supply, spent, plane.fwidth) {
                return Err(format!(
                    "Wave-1 mass imbalance at minute {start}, supplied {supply}, spent {spent} kg"
                ));
            }
        }
        debug_assert!(left.is_empty() && right.is_empty());
        Ok(())
    }
}

fn mass_balanced(supply: f64, spent: f64, width_m: f64) -> bool {
    // Four operations per station and eight per class for the independent
    // scalar sum and class conversion (S1). Near zero each rounding can
    // instead cost half the smallest subnormal, in kg or in kg/m before
    // conversion back to kg. Scale before rounding that bound to binary64.
    let nu = ((DIRECT_WAVE1_GRID_POINTS - 1) * 4 + 5 * 8) as f64 * f64::EPSILON / 2.;
    let gamma = nu / (1. - nu);
    let error = (supply - spent).abs();
    let relative = gamma * (supply + spent);
    error.is_finite()
        && (error <= relative || error <= relative + gamma * (f64::MIN_POSITIVE * width_m.max(1.)))
}

fn record_classes(
    arrivals: &mut crate::pass_day::Arrivals,
    departure: &[Crossing],
    face: f64,
    exported: Classes,
) {
    let bin = |p: &Crossing| (p.at_s / crate::pass_day::STEP_SECONDS as f64).ceil() as usize - 1;
    // The direct packets are chronological. A subnormal load split across
    // packets loses up to half a quantum per share. When every packet lands
    // in the same reporting bin, the class totals already are its allocation.
    // This leaves the downstream link, hourly balance and clean toe return alone.
    if exported.iter().any(|x| x.is_subnormal()) {
        let first = bin(&departure[0]);
        if first == bin(departure.last().unwrap()) {
            for (row, m) in arrivals[first][1..].iter_mut().zip(exported) {
                *row += m;
            }
            return;
        }
    }
    for p in departure {
        for (row, m) in arrivals[bin(p)][1..].iter_mut().zip(exported) {
            *row += m * (p.volume / face);
        }
    }
}

pub(super) fn begin_day(bins: &mut Ledger, pending: &mut Option<Link>) {
    let opening = std::mem::replace(pending, bins.remove(&(24 * 60)));
    if let Some(mut opening) = opening {
        if let Some(now) = bins.remove(&0) {
            opening.origins.mix(&now.origins);
            opening.append(now.direct, now.returned, now.kg, now.boundary);
        }
        bins.insert(0, opening);
    }
}

fn transfer(dst: &mut Link, load: &Load, fraction: f64) {
    for &(key, x) in &load.0 {
        dst.origins.insert(key, x.map(|m| m * fraction));
    }
}

#[allow(clippy::too_many_arguments)]
fn account(
    source: Source,
    incoming: &Load,
    scale: f64,
    boundary: &Boundary,
    dry: bool,
    composition: Composition,
    bed: &mut Classes,
    exchange: &mut Exchange,
) -> Load {
    let Composition {
        soil: frac,
        interrill: fidel,
        theta,
        regions,
    } = composition;
    let mut start = boundary.loads[0];
    let end = *boundary.loads.last().unwrap();
    let mut stock = incoming.clone();
    let mut deposit = Load::default();
    let local = |rill: f64, splash: f64| -> Classes {
        std::array::from_fn(|k| rill * frac[k] + splash * fidel[k])
    };
    if dry {
        // PARAM suppresses theta here. Every grain stops on this OFE.
        debug_assert_eq!((theta, end), (0., 0.));
        stock.insert(source, local(boundary.det, 0.));
        deposit = std::mem::take(&mut stock);
    } else {
        let mut top = 0.;
        for DepositRegion {
            top: x,
            bottom: y,
            inlet: ldtop,
            outlet: ldbot,
            fractions,
        } in regions
        {
            let rill = (ldtop - start - theta * (x - top)).max(0.);
            stock.insert(source, local(rill * scale, theta * (y - top) * scale));
            let supply = stock.classes();
            let bottom = fractions.map(|v| v * ldbot * scale);
            // Withdraw the survivors directly. Subtracting a nearly
            // complete deposit from the supply loses the small transfer.
            // A class at its supply limit travels in full. Independently
            // check each signed excess against roundoff in the readback.
            let travel = std::array::from_fn(|k| {
                if bottom[k] < supply[k] {
                    bottom[k] / supply[k]
                } else {
                    1.
                }
            });
            let survivors = stock.withdraw(travel);
            deposit.mix(&stock);
            stock = survivors;
            top = y;
            start = ldbot;
        }
        let splash = theta * (1. - top);
        stock.insert(
            source,
            local((end - start - splash).max(0.) * scale, splash * scale),
        );
    }
    add(bed, deposit.classes());
    exchange.accepted.mix(incoming);
    exchange.deposited.mix(&deposit);
    exchange.exported.mix(&stock);
    stock
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn flowing_screen_uses_rewritten_inlet_shear_and_full_support() {
        let flat = [DirectWave1SlopeSegment {
            xu: 0.,
            xl: 1.,
            a: 0.,
            b: 1.,
        }];
        for critical in [1_f64.next_down(), 1., 1_f64.next_up()] {
            let result = clean_profile(&flat, 0.002, 0., critical, 1., None);
            assert_eq!(result.is_some(), critical >= 1.);
        }
        // Donor shear doubles the inlet stress. Raw XINFLO alone
        // would miss the local detachment on this clean receiver.
        let donor = Some(((0., 1., 0.), 2.));
        assert!(clean_profile(&flat, 0.002, 0.001, 1.5, 1., None).is_some());
        assert!(clean_profile(&flat, 0.002, 0.001, 1.5, 1., donor).is_none());
        assert!(clean_profile(&flat, 0.002, 0.001, 2.5, 1., donor).is_some());
        // Near-zero decreasing flow can put the flow end inside the reach.
        assert!(clean_profile(&flat, 1e-20, 2e-20, 2.5, 1., donor).is_none());
    }

    #[test]
    fn deferred_capacity_follows_a_long_chain_in_flow_order() {
        let sand = 0.4;
        let classes = Arc::new(
            erosion_particle_composition(&ErosionTextureInputs {
                sand,
                clay: 0.2,
                silt: 0.4,
                orgmat: 0.03,
            })
            .unwrap(),
        );
        let mut carry = Carry {
            inlet: Inlet {
                fractions: classes.map(|c| c.frac),
                slopes: ErosionShearSlopes {
                    cnslp: 0.1,
                    slpend: 0.1,
                },
                shear: (0., 1., 0.),
                transport: (0., 0.75, 0.25),
            },
            pending: Vec::new(),
        };
        let mut expected = carry.inlet;
        let segments =
            derive_wave1_slope_segments(&[(0., 0.12), (5., 0.07), (10., 0.14)], 10., 0.1).unwrap();
        for i in 0..1024 {
            let hydro = ErosionRillHydraulics {
                shrsol_pa: 1.,
                shrend_pa: if i % 2 == 0 { 0.75 } else { 1.5 },
                width_m: 0.1,
            };
            let upper = (hydro.shrend_pa, 0.8);
            let z = clean_profile(
                &segments,
                0.002,
                0.001,
                5.,
                1.,
                Some((carry.inlet.shear, upper.1)),
            )
            .unwrap();
            let CleanTransport::Deferred(profile) = z.transport else {
                panic!("expected continuity")
            };
            carry.inlet.shear = z.shear;
            carry.pending.push(Pending {
                profile,
                upper,
                hydro,
                classes: classes.clone(),
                sand,
            });

            let t = erosion_transport_coefficients(1., hydro.shrend_pa, &classes, sand).unwrap();
            let (tcprev_kg_s_m, ktrprv) =
                upper_transport(upper.0, upper.1, &classes, sand).unwrap();
            let r = distributed_quantum(&DirectWave1ContinuityInputs {
                enabled: true,
                segments: segments.clone(),
                inter_ofe: Some(Wave1InterOfeContinuity {
                    shrspv_pa: upper.1,
                    tcprev_kg_s_m,
                    ktrprv,
                    prior_shear_last: expected.shear,
                    prior_transport_last: expected.transport,
                }),
                peakro_m_s: 0.0002,
                runoff_depth_m: 0.72,
                qin_m2_s: 0.001,
                slplen_m: 10.,
                efflen_m: 10.,
                cntlen_m: 10.,
                field_width_m: 1.,
                rspace_m: 1.,
                width_m: 0.1,
                effdrn_s: 3600.,
                effdrr_s: 3600.,
                kr_s_m: 0.0001,
                kradjf: 1.,
                shcrit_pa: 5.,
                tcadjf: 1.,
                shrsol_pa: 1.,
                tcend_kg_s_m: t.tcend_kg_s_m,
                ktrato: t.ktrato,
                veleff_m_s: 0.001,
                beta: 1.,
                ..DirectWave1ContinuityInputs::zero()
            })
            .unwrap();
            assert!(r.load.iter().all(|&v| v == 0.));
            expected.shear = r.end_shear_coefficients;
            expected.transport = r.end_transport_coefficients;
            if i < 3 || i == 1023 {
                assert_eq!(carry.resolve().unwrap(), expected);
            }
        }
    }

    #[test]
    fn dry_screen_follows_critical_shear_across_the_full_reach() {
        let flat = DirectWave1SlopeSegment {
            xu: 0.,
            xl: 1.,
            a: 0.,
            b: 1.,
        };
        // On a uniform slope the normalized shear is greatest at the inlet.
        for critical in [1_f64.next_down(), 1., 1_f64.next_up()] {
            assert_eq!(dry_below_critical(&[flat], critical), critical >= 1.);
        }
        assert!(!dry_below_critical(&[flat], f64::NAN));

        // On the second segment (1-x)*(4x+0.1) reaches 1.050625
        // inside the reach even though both ends fall below one.
        let rising = [
            DirectWave1SlopeSegment {
                xu: 0.,
                xl: 0.2,
                a: 0.,
                b: 0.9,
            },
            DirectWave1SlopeSegment {
                xu: 0.2,
                xl: 1.,
                a: 4.,
                b: 0.1,
            },
        ];
        // Compare with the unscreened distributed solve. The dry toe
        // exports nothing in either case, even when the interior erodes.
        for critical in [1., 1.1] {
            let inputs = DirectWave1ContinuityInputs {
                enabled: true,
                segments: rising.to_vec(),
                qin_m2_s: 0.001,
                slplen_m: 10.,
                efflen_m: 10.,
                cntlen_m: 10.,
                field_width_m: 1.,
                rspace_m: 1.,
                width_m: 0.1,
                effdrn_s: 3600.,
                kr_s_m: 0.0001,
                kradjf: 1.,
                shcrit_pa: critical,
                tcadjf: 1.,
                shrsol_pa: 1.,
                tcend_kg_s_m: 0.01,
                ktrato: 1.,
                veleff_m_s: 0.001,
                beta: 1.,
                ..DirectWave1ContinuityInputs::zero()
            };
            let r = distributed_quantum(&inputs).unwrap();
            assert_eq!(r.exported_sediment_kg_m, 0.);
            assert_eq!(r.total_detachment_kg > 0., critical == 1.);
            assert_eq!(r.total_deposition_kg > 0., critical == 1.);
            assert_eq!(
                dry_below_critical(&rising, critical),
                r.total_detachment_kg == 0.
            );
        }
    }

    #[test]
    fn wave1_subnormal_budget_is_bounded_in_kg() {
        // Blackwood 61, January 14 1980 and November 13–14 1981.
        for (a, b) in [
            (5.22327931095e-313, 5.22327930754e-313),
            (2.4153054720452e-310, 2.4153054720483e-310),
            (2.2358301574495e-310, 2.23583015744783e-310),
        ] {
            assert!(mass_balanced(a, b, 187.3));
        }
        // 440 rounded operations, each at most half a subnormal step.
        let unit = f64::from_bits(1);
        for (width, limit) in [(0.5, 220), (1., 220), (187.3, 41206)] {
            let stock = f64::from_bits(1 << 32);
            for gap in [limit - 1, limit, limit + 1] {
                let other = stock + gap as f64 * unit;
                assert_eq!(mass_balanced(stock, other, width), gap <= limit);
                assert_eq!(mass_balanced(other, stock, width), gap <= limit);
            }
        }
        assert!(!mass_balanced(1., 1. + 1e-10, 187.3));
        assert!(!mass_balanced(f64::NAN, 1., 1.));
        assert!(!mass_balanced(1., f64::INFINITY, 1.));
    }

    #[test]
    fn wave1_subnormal_class_totals_keep_the_water_clock() {
        let packet = |at_s| Crossing {
            at_s,
            volume: 1.,
            duration: 1.,
            slope: 0.1,
            load: Load::default(),
        };
        let mut rows = [[0.; 6]; crate::pass_day::INTERVALS];
        let kg = [1, 3, 5, 7, 9].map(f64::from_bits);
        // Independent halves of an odd number of subnormal units lose or gain one.
        let end = crate::pass_day::STEP_SECONDS as f64;
        rows[0][0] = 2.;
        record_classes(&mut rows, &[packet(end - 1.), packet(end)], 2., kg);
        assert_eq!(rows[0][0], 2.);
        assert_eq!(rows[0][1..], kg);
        assert_eq!(rows[1], [0.; 6]);
        let mut split = [[0.; 6]; crate::pass_day::INTERVALS];
        let even = kg.map(|x| 2. * x);
        record_classes(&mut split, &[packet(end), packet(end + 1.)], 2., even);
        assert_eq!(split[0][1..], kg);
        assert_eq!(split[1][1..], kg);
    }

    #[test]
    fn distributed_clock_retains_short_pulses_across_hours() {
        let mut m = [Minute::default(); 180];
        let dry = m;
        assert_eq!(schedule(&[&m], 0), 60);
        m[0].rain = 0.001;
        assert_eq!(schedule(&[&m], 0), 5);
        for length in [59, 60, 61] {
            m = dry;
            for row in &mut m[30..30 + length] {
                row.direct = 1.;
            }
            for h in 0..2 {
                assert_eq!(schedule(&[&m, &dry], h), if length < 60 { 1 } else { 5 });
            }
        }
        for shift in 0..60 {
            m = dry;
            for row in &mut m[shift + 12..shift + 18] {
                row.direct = f64::from_bits(1);
            }
            for j in shift + 12..shift + 18 {
                assert_eq!(schedule(&[&m, &dry], j / 60), 1);
            }
        }
        for row in &mut m {
            row.direct = 1.;
        }
        assert_eq!(schedule(&[&m, &dry], 0), 60);
        assert_eq!(schedule(&[&dry, &m], 0), 5);
    }

    #[test]
    fn distributed_midnight_accepts_each_source_once() {
        let packet = |day, kg| Link {
            direct: kg,
            returned: 1.,
            kg: [kg; 5],
            origins: Load(vec![((1, day), [kg; 5])]),
            boundary: None,
        };
        let mut pending = Some(packet(1, 2.));
        let mut bins = Ledger::from([(0, packet(2, 3.)), (1440, packet(2, 4.))]);
        begin_day(&mut bins, &mut pending);
        let opening = bins.remove(&0).unwrap();
        assert_eq!((opening.direct, opening.returned), (5., 2.));
        assert_eq!(opening.kg, [5.; 5]);
        assert_eq!(
            opening.origins.0,
            vec![((1, 1), [2.; 5]), ((1, 2), [3.; 5])]
        );
        assert!(bins.is_empty());
        begin_day(&mut bins, &mut pending);
        assert_eq!(bins.remove(&0), Some(packet(2, 4.)));
        assert!(pending.is_none());
    }
}

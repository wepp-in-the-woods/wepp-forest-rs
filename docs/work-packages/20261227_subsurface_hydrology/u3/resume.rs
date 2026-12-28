// D6 ef7d1509, hourly::Timed::synchronized. Keep its arithmetic, order of
// operations and f32 consumer rows. Only the scheduler can commit an hour.
use super::*;

const MINUTE: f64 = 60.;
const DAY: f64 = N as f64 * HOUR;

struct Source {
    windows: Vec<(f64, f64)>,
    last_wet: f64,
    bypass: f64,
}

#[derive(Clone, serde::Serialize)]
struct State {
    hour: usize,
    window: usize,
    net: f64,
    loss: f64,
    surface: Wave,
    pending: Vec<Arrival>,
    accepted_m3: f64,
    settling: bool,
    // The rate on a row belongs to the next interval. Hold one unsealed
    // endpoint, even across pauses, so no published row is ever edited.
    row: Row,
    rain: f64,
    entry: f64,
    excess: f64,
    runoff: f64,
    periods: usize,
    reinfiltration: f64,
    capture: f64,
}

struct SurfaceDay {
    plane: Plane,
    area: f64,
    storage: f64,
    recording: Recording,
    source: Source,
    state: State,
}

#[derive(Default)]
struct Hour {
    history: History,
    rows: Vec<Row>,
    departures: Vec<Arrival>,
    room: Vec<f64>,
    supply: f64,
    infiltration: f64,
    entry_m3: f64,
    excess: f64,
    direct: f64,
}

// A trial has exclusive use of the owner, but all mutations are private.
// Dropping a failed trial discards even the forcing cursor and the queue.
struct Trial<'a> {
    owner: &'a mut SurfaceDay,
    next: State,
    output: Hour,
}

impl Trial<'_> {
    fn commit(self) -> Hour {
        self.owner.state = self.next;
        self.output
    }
}

impl SurfaceDay {
    fn begin(
        surface: Wave,
        plane: Plane,
        storage: f64,
        forcing: Forcing<'_>,
        throughfall: f64,
        area: f64,
        carry: Arrival,
        recording: Recording,
    ) -> Self {
        let mut windows = Vec::new();
        match forcing {
            Forcing::Rain(origin, shape) => {
                let start = f64::from(origin);
                windows.push((start, 0.));
                windows.extend(
                    shape
                        .iter()
                        .map(|&(end, rate)| ((start + f64::from(end)).min(DAY), f64::from(rate))),
                );
            }
            Forcing::MeltRates(rates) => {
                windows.extend(
                    rates
                        .iter()
                        .enumerate()
                        .map(|(h, &rate)| ((h + 1) as f64 * HOUR, rate)),
                );
            }
        }
        windows.push((DAY, 0.));
        let (mut last, mut gross, mut last_wet) = (0., 0., 0.);
        for &(stop, rate) in &windows {
            gross += (stop - last) * rate;
            if rate > 0. {
                last_wet = stop;
            }
            last = stop;
        }
        let net = throughfall.max(0.);
        let bypass = if gross == 0. { net / N as f64 } else { 0. };
        let periods = usize::from(surface.mean().ponded);
        // Carry has its own timestamp in the archive. Admit it in the
        // first trial, before processing any time-zero arrivals.
        let pending = if carry.volume() > 0. {
            vec![carry]
        } else {
            vec![]
        };
        Self {
            plane,
            area,
            storage,
            recording,
            source: Source {
                windows,
                last_wet,
                bypass,
            },
            state: State {
                hour: 0,
                window: 0,
                net,
                loss: (gross - net).max(0.),
                surface,
                pending,
                accepted_m3: 0.,
                settling: true,
                row: Row::default(),
                rain: 0.,
                entry: 0.,
                excess: 0.,
                runoff: 0.,
                periods,
                reinfiltration: 0.,
                capture: 0.,
            },
        }
    }

    fn trial(&mut self, room: f64, arrivals: &[Arrival]) -> Trial<'_> {
        let mut s = self.state.clone();
        assert!(s.hour < N);
        let mut t = s.hour as f64 * HOUR;
        let boundary = t + HOUR;
        let plane = self.plane;
        let area = self.area;
        let recording = self.recording;
        let mut work = Workspace::new(vec![room; s.surface.len()]);
        let mut out = Hour::default();
        let history = &mut out.history;
        history.area_m2 = area;
        if matches!(recording, Recording::Sparse) {
            history.minute = vec![Minute::default(); 60];
        }
        if s.hour == 0 {
            for a in s.pending.drain(..) {
                s.surface.accept(a.volume(), area);
                s.accepted_m3 += a.volume();
                history.intake.push(a);
            }
        }
        // The previous batch may end with direct water exactly on the hour.
        // Keep it ahead of the newly available return at the same instant.
        let mut incoming = std::mem::take(&mut s.pending)
            .into_iter()
            .chain(arrivals.iter().copied())
            .peekable();
        while t < boundary {
            while self.source.windows[s.window].0 <= t {
                s.window += 1;
            }
            let (stop, rate) = self.source.windows[s.window];
            let end = if rate == 0. && !s.surface.active() {
                stop.min(
                    incoming
                        .peek()
                        .map_or(boundary, |a| boundary.min(a.at_s.max(t))),
                )
            } else {
                t
            };
            let end = if end > t {
                end
            } else {
                stop.min(((t / MINUTE).floor() + 1.) * MINUTE)
            };
            let dt = end - t;
            let raw = rate * dt;
            let take = raw.min(s.loss);
            s.loss -= take;
            let water = if end == self.source.last_wet {
                s.net
            } else {
                (raw - take).min(s.net)
            };
            s.net -= water;
            let ponded = s.surface.mean().ponded;
            let active =
                s.surface.active() || rate > 0. || incoming.peek().is_some_and(|a| a.at_s < end);
            let mut now = t;
            while now < end {
                while let Some(a) = incoming.next_if(|a| a.at_s <= now) {
                    s.surface.accept(a.volume(), area);
                    s.accepted_m3 += a.volume();
                    history.intake.push(a);
                }
                let next = incoming.peek().map_or(end, |a| end.min(a.at_s));
                let seconds = next - now;
                let intercepted = rate > 0.
                    && water == 0.
                    && plane.percolation == 0.
                    && matches!(recording, Recording::Sparse)
                    && !s.settling
                    && !history.intake.last().is_some_and(|a| a.at_s == now);
                if s.surface.active() || (rate > 0. && !intercepted) {
                    let flux = s.surface.advance_observed(
                        plane,
                        seconds,
                        water * (seconds / dt),
                        rate == 0.,
                        &mut work,
                        |offset, elapsed, step, strips, mixing, depth| {
                            let at_s = if elapsed == seconds {
                                next
                            } else {
                                now + elapsed
                            };
                            if depth > 0. {
                                out.departures.push(Arrival {
                                    at_s,
                                    direct_m3: depth * area,
                                    return_m3: 0.,
                                });
                            }
                            if history.record(
                                recording,
                                &mut s.settling,
                                now + offset,
                                strips,
                                mixing,
                            ) {
                                history.steps.push(Step {
                                    start: now + offset,
                                    end: at_s,
                                    dt: step,
                                    rain_rate: water / dt,
                                    strips,
                                    mixing,
                                });
                            }
                        },
                    );
                    out.infiltration += flux.entry;
                    if !history.minute.is_empty() {
                        let m = &mut history.minute[(now / MINUTE) as usize - s.hour * 60];
                        m.direct += flux.runoff;
                        m.excess += flux.excess;
                    }
                    out.direct += flux.runoff;
                    out.excess += flux.excess;
                    s.entry += flux.entry;
                    s.excess += flux.excess;
                    s.runoff += flux.runoff;
                    s.reinfiltration += flux.reinfiltration;
                    s.capture += flux.capture;
                } else if plane.percolation != 0. {
                    for r in &mut work.room {
                        if *r < self.storage {
                            *r = (*r + plane.percolation * seconds).min(self.storage);
                        }
                    }
                }
                now = next;
            }
            if water > 0. && !history.minute.is_empty() {
                history.minute[(t / MINUTE) as usize - s.hour * 60].rain += water;
            }
            out.supply += water;
            s.rain += water;
            if active {
                s.periods += usize::from(!ponded && s.surface.mean().ponded);
                if s.row.time < (t as f32) {
                    out.rows.push(s.row);
                    s.row.time = t as f32;
                }
                s.row.rainfall_rate = (water / dt) as f32;
                out.rows.push(s.row);
                s.row = Row {
                    time: end as f32,
                    liquid: s.rain as f32,
                    infiltration: s.entry as f32,
                    excess: s.excess as f32,
                    ponding_periods: s.periods,
                    ..Default::default()
                };
            }
            t = end;
        }
        s.pending = incoming.collect();
        assert!(s.pending.iter().all(|a| a.at_s == boundary));
        out.room = work.room;
        out.infiltration += self.source.bypass;
        out.supply += self.source.bypass;
        out.entry_m3 = out.infiltration * self.area;
        if self.source.bypass > 0. {
            for minute in &mut history.minute {
                minute.rain += self.source.bypass / 60.;
            }
        }
        s.hour += 1;
        if s.hour == N {
            out.rows.push(s.row);
        }
        Trial {
            owner: self,
            next: s,
            output: out,
        }
    }

    fn finish(self, tail: &[Arrival]) -> (State, Arrival) {
        assert_eq!(self.state.hour, N);
        let mut transit = Arrival::default();
        for a in self.state.pending.iter().chain(tail) {
            assert_eq!(a.at_s, DAY);
            transit.direct_m3 += a.direct_m3;
            transit.return_m3 += a.return_m3;
        }
        (self.state, transit)
    }
}

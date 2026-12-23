// Included inside continuous::erosion::timed in an archived model only.
use super::*;
use crate::continuous::wave::{Wave, Workspace};
use crate::event::ponding::Plane;

const WINDOW: f64 = 60.;
const RETURN: f64 = 0.03514451137581325; // 1617 fixed, day 714, verified below

fn scaled(a: &Crossing, fraction: f64, at_s: f64) -> Crossing {
    let mut b = a.clone();
    b.at_s = at_s;
    b.volume *= fraction;
    for (_, x) in &mut b.load.0 {
        *x = x.map(|m| m * fraction);
    }
    b
}

fn stored(w: &Wave, area: f64) -> f64 {
    let m = w.mean();
    (m.mobile_m + m.retained_m) * area
}

// Uniform recession with no soil sink. The measured release controls the
// initial rate. Recompute residence time after casting length to Plane units.
struct Donor {
    wave: Wave,
    work: Workspace,
    plane: Plane,
    area: f64,
    time: f64,
    error: f64,
    volume: f64,
}
impl Donor {
    fn new(mut plane: Plane, n: usize, width: f64, volume: f64, duration: f64) -> Self {
        plane.ks = 0.;
        plane.depression = 0.;
        plane.percolation = 0.;
        let alpha = f64::from(plane.alpha);
        let depth = (volume / duration / width / alpha).powf(2. / 3.);
        plane.length = (volume / width / depth) as f32;
        let area = width * f64::from(plane.length);
        let mut wave = Wave::new(n);
        for c in &mut wave.cells {
            c.mobile_m = volume / area;
            c.ponded = true;
        }
        let time = f64::from(plane.length) / (alpha * (volume / area).sqrt());
        Self {
            wave,
            work: Workspace::new(vec![0.; n]),
            plane,
            area,
            time,
            error: 0.,
            volume,
        }
    }

    fn release(&mut self, dt: f64, end: f64) -> f64 {
        let b = self.wave.advance_observed(
            self.plane,
            dt,
            0.,
            true,
            &mut self.work,
            |_, _, s, _, _, _| assert_eq!(dt, s),
        );
        let t = end / self.time;
        let exact = if t <= 2. / 3. {
            1. - t
        } else {
            4. / (27. * t * t)
        };
        self.error = self
            .error
            .max((stored(&self.wave, self.area) / self.volume - exact).abs());
        b.runoff * self.area
    }
}

// Measured upstream time interval, 1641 profile, day 1328. Never infer
// a delivery duration from the hour-long bookkeeping slot on return.
const DURATION: f64 = 29.30675417834724;

pub(super) fn run(
    history: &History,
    p: &Physics,
    state: &State,
    source: Source,
    widths: (f64, f64),
    packets: &[Crossing],
    step: Step,
    make: impl Fn() -> Physics,
) {
    let (surface, plane, room, start, span) = history.capture.as_ref().unwrap();
    assert_eq!(*start, step.start);
    assert_eq!(surface.len(), p.slopes.len());
    assert!(history.weather.last().unwrap().0 >= WINDOW);
    assert!(state.furrows.is_empty());
    let direct = source.0 == 2;
    let packet = packets.last().unwrap();
    if direct {
        assert_eq!(packet.duration, DURATION);
        assert_eq!(packets.len(), 1);
    } else {
        assert_eq!(packets.len(), 2);
        assert_eq!(packet.volume, RETURN);
        assert!(packet.load.0.is_empty());
    }
    let mut copy = surface.clone();
    for a in packets {
        copy.accept(a.volume, p.area);
    }
    let mut check = state.clone();
    let n = copy.len();
    let mut work = Workspace::new(room.clone());
    let (_, rate, dry) = history.weather[0];
    copy.advance_observed(*plane,*span,rate*span,dry,&mut work,|offset,_,dt,strips,_,_| {
        if offset==0. {
            assert_eq!(dt,step.dt);
            assert_eq!(strips,step.strips);
            let (b,_)=check.advance(p,&step,source,widths,packets,&mut Exchange::default(),&mut vec![[0.;2];n]).unwrap();
            let a=surface.cells[0];
            let q=strips[0].out*(p.area/n as f64)/dt;
            eprintln!("ANCHOR {} {start} {dt} {n} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
                source.1,p.area,f64::from(plane.length),f64::from(plane.alpha),plane.ks,plane.depression,a.front_m,a.retained_m,a.mobile_m,room[0],
                widths.0,widths.1,p.slopes[0],p.critical,rate,packet.volume,packet.duration,total(packet.load.classes()),
                packets[..packets.len()-1].iter().map(|a|a.volume).sum::<f64>(),strips[0].mobile,q,b.first,total(b.rill),total(b.interrill));
        }
    });

    let mut fixtures = vec![(
        if direct { "direct" } else { "return" },
        packet.clone(),
        false,
    )];
    if direct {
        fixtures.push(("dry_load", packet.clone(), true));
        let mut clear = packet.clone();
        clear.load = Load::default();
        fixtures.push(("dry_clear", clear.clone(), true));
        clear.volume = RETURN;
        fixtures.push(("dry_return", clear, true));
    }
    std::thread::scope(|scope| {
        for factor in [1, 2, 4, 8] {
            for hz in [32, 64] {
                let mut physics = make();
                physics.slopes = expand(&p.slopes, factor);
                let fixtures = &fixtures;
                scope.spawn(move || {
                    for (label, a, bare) in fixtures {
                        let mut wave = surface.clone();
                        let mut local = *plane;
                        let mut opening = State::new(n * factor);
                        let mut space = expand(room, factor);
                        let mut rain = history.weather.clone();
                        let mut background = &packets[..packets.len() - 1];
                        if *bare {
                            wave = Wave::new(n * factor);
                            local.ks = 0.;
                            local.depression = 0.;
                            local.percolation = 0.;
                            space.fill(0.);
                            rain = vec![(10. * WINDOW, 0., true)];
                            background = &[];
                        } else {
                            wave.cells = expand(&surface.cells, factor);
                            opening.mobile = expand(&state.mobile, factor);
                            for load in &mut opening.mobile {
                                for (_, x) in &mut load.0 {
                                    *x = x.map(|v| v / factor as f64);
                                }
                            }
                        }
                        let trial = Trial {
                            label,
                            physics: &physics,
                            source,
                            widths,
                            wave,
                            local,
                            opening,
                            space,
                            rain,
                            background,
                            packet: a,
                            hz,
                        };
                        for mode in [
                            "base",
                            "pulse",
                            "sixteenth",
                            "eighth",
                            "quarter",
                            "half",
                            "rect",
                            "double",
                            "d3",
                            "d6",
                            "d12",
                            "d24",
                            "fast3",
                            "fast6",
                            "fast12",
                            "fast24",
                        ] {
                            trial.solve(mode, WINDOW);
                        }
                        if *label == "dry_load" {
                            for mode in ["pulse", "eighth", "rect"] {
                                trial.solve(mode, 10. * WINDOW);
                            }
                        }
                        if *bare && factor == 1 && hz == 64 && *label != "dry_clear" {
                            trial.solve("midnight", WINDOW);
                        }
                    }
                });
            }
        }
    });
}

fn expand<T: Clone>(v: &[T], factor: usize) -> Vec<T> {
    v.iter()
        .flat_map(|x| std::iter::repeat_n(x.clone(), factor))
        .collect()
}

struct Trial<'a> {
    label: &'a str,
    physics: &'a Physics,
    source: Source,
    widths: (f64, f64),
    wave: Wave,
    local: Plane,
    opening: State,
    space: Vec<f64>,
    rain: Vec<(f64, f64, bool)>,
    background: &'a [Crossing],
    packet: &'a Crossing,
    hz: usize,
}

impl Trial<'_> {
    fn solve(&self, mode: &str, window: f64) {
        let p = self.physics;
        let mut wave = self.wave.clone();
        let n = wave.len();
        let mut work = Workspace::new(self.space.clone());
        let mut state = self.opening.clone();
        let mut gross = vec![[0.; 2]; n];
        let mut exchange = Exchange::default();
        let mut generation = Load::default();
        let mut rill = 0.;
        let mut inter = 0.;
        let mut rain = 0.;
        let mut soil = 0.;
        let mut runoff = 0.;
        let mut wet = 0.;
        let mut above = 0.;
        let mut seconds = 0.;
        let mut first = 0_f64;
        let mut peak = 0_f64;
        let mut h = 0_f64;
        let mut q = 0_f64;
        let mut peak_time = 0.;
        let mut peak_area = 0_f64;
        let mut source = self.source;
        let a = self.packet;
        let volume = if mode == "base" { 0. } else { a.volume };
        let donor_n = match mode {
            "d3" | "fast3" => 3,
            "d6" | "fast6" => 6,
            "d12" | "fast12" => 12,
            "d24" | "fast24" => 24,
            _ => 0,
        };

        let duration = match mode {
            "sixteenth" => DURATION / 16.,
            "eighth" | "midnight" | "fast3" | "fast6" | "fast12" | "fast24" => DURATION / 8.,
            "quarter" => DURATION / 4.,
            "half" => DURATION / 2.,
            "double" => 2. * DURATION,
            _ => DURATION,
        };
        let mut donor =
            (donor_n > 0).then(|| Donor::new(self.local, donor_n, p.width, volume, duration));
        let midnight = duration / 2.;
        let mut arrivals = self.background.to_vec();
        let background = arrivals.iter().map(|a| a.volume).sum::<f64>();
        if mode == "pulse" {
            arrivals.push(scaled(a, 1., 0.));
        }
        for b in &mut arrivals {
            b.at_s = 0.;
        }
        let label = if window > WINDOW { "tail" } else { self.label };
        let key = format!("{label} {mode} {n} {}", self.hz);
        let mut accepted = 0.;
        let mut now = 0.;
        let mut tick = 1;
        let mut steps = 0;
        let mut next = 0;
        let mut sent = if mode == "pulse" { volume } else { 0. };

        while now < window {
            if mode == "midnight" && now == midnight {
                // Right-edge receipt belongs to the new day. Keep the
                // original generating OFE and date on both pending portions.
                let carried = arrivals[0].volume;
                let future = volume - sent;
                let in_flight = total(arrivals[0].load.classes())
                    + total(scaled(a, future / volume, now).load.classes());
                eprintln!(
                    "DAY {} {accepted} {carried} {future} {} {in_flight} {}",
                    self.label,
                    total(exchange.accepted.classes()),
                    total(a.load.classes())
                );
                source.1 += 1;
            }
            for b in &arrivals {
                assert_eq!(now, b.at_s);
                wave.accept(b.volume, p.area);
                accepted += b.volume;
            }
            let (stop, rate, dry) = self.rain[next];
            let edge = tick as f64 / self.hz as f64;
            let mut end = edge.min(stop);
            for t in [
                DURATION / 16.,
                DURATION / 8.,
                DURATION / 4.,
                DURATION / 2.,
                DURATION,
                DURATION * 2.,
            ] {
                if now < t {
                    end = end.min(t);
                }
            }
            if end == stop {
                next += 1;
            }
            if end == edge {
                tick += 1;
            }
            let dt = end - now;
            assert!(dt > 0.);
            steps += 1;
            rain += rate * dt * p.area;
            let flux = wave.advance_observed(
                self.local,
                dt,
                rate * dt,
                dry,
                &mut work,
                |_, _, s, strips, mixing, _| {
                    assert_eq!(dt, s, "CFL split in {key}");
                    let step = Step {
                        start: now,
                        end,
                        dt,
                        rain_rate: rate,
                        strips,
                        mixing,
                    };
                    let (b, _) = state
                        .advance(
                            p,
                            &step,
                            source,
                            self.widths,
                            &arrivals,
                            &mut exchange,
                            &mut gross,
                        )
                        .unwrap();
                    generation.insert(source, b.interrill);
                    generation.insert(source, b.rill);
                    inter += total(b.interrill);
                    rill += total(b.rill);
                    wet += b.wet;
                    above += b.above;
                    peak_area = peak_area.max(b.above / dt);
                    if b.first > p.critical {
                        seconds += dt;
                    }
                    if b.first > first {
                        peak_time = now;
                    }
                    first = first.max(b.first);
                    peak = peak.max(b.shear);
                    h = h.max(strips[0].mobile);
                    q = q.max(strips[0].out * (p.area / n as f64) / dt);
                },
            );
            soil += flux.entry * p.area;
            runoff += flux.runoff * p.area;
            arrivals.clear();
            let amount = if let Some(d) = &mut donor {
                d.release(dt, end)
            } else if mode == "pulse" {
                0.
            } else {
                volume * (end.min(duration) / duration) - sent
            };
            assert!(amount >= 0.);
            sent += amount;
            if amount > 0. {
                arrivals.push(scaled(a, amount / volume, end));
            }
            now = end;
        }
        let pending = donor.as_ref().map_or(0., |d| stored(&d.wave, d.area));
        let due = arrivals.iter().map(|b| b.volume).sum::<f64>();
        let mut incoming = Load::default();
        for b in self.background {
            incoming.mix(&b.load);
        }
        if volume > 0. {
            incoming.mix(&a.load);
        }
        let mut transit = scaled(a, pending / a.volume, window).load;
        for b in &arrivals {
            transit.mix(&b.load);
        }
        let loads = [
            self.opening.inventory(),
            incoming,
            exchange.accepted,
            generation,
            exchange.deposited,
            exchange.exported,
            state.inventory(),
            transit,
        ];
        let mut keys = std::collections::BTreeSet::new();
        for load in &loads {
            for (src, _) in &load.0 {
                keys.insert(*src);
            }
        }
        for src in keys {
            let mut line = format!("CLASS {key} {} {}", src.0, src.1);
            for load in &loads {
                let x = load
                    .0
                    .iter()
                    .find(|(k, _)| *k == src)
                    .map_or([0.; 5], |x| x.1);
                for m in x {
                    line.push_str(&format!(" {m:e}"));
                }
            }
            eprintln!("{line}");
        }
        eprintln!(
            "TRIAL {key} {steps} {} {volume} {background} {accepted} {pending} {due} {rain} {soil} {runoff} {} {} {} {h} {q} {first} {peak_time} {peak} {seconds} {wet} {above} {peak_area} {inter} {rill} {} {}",
            stored(&self.wave, p.area),
            stored(&wave, p.area),
            p.critical,
            f64::from(self.local.length) / n as f64,
            donor.as_ref().map_or(0., |d| d.error),
            donor.as_ref().map_or(0., |d| d.time)
        );
    }
}

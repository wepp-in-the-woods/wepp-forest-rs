// Largest received depth in the accepted short-mask replay, cell 17 hour 8.
// Exercise representable f32 depths through the legacy per-width and volume paths.
fn pulses() -> [f32; 7] {
    let peak = 0.0023246817_f32;
    [
        0.,
        peak,
        peak / 16.,
        peak / 65536.,
        peak * f32::EPSILON,
        f32::MIN_POSITIVE,
        f32::from_bits(1),
    ]
}

// Shadow the allocation only. Prescribe infiltration of direct runon, with
// returns still separate. Hold the fitted isolated storm and daily local FIN.
pub(super) fn standard_probe(
    i: usize,
    rows: &[Row],
    shape: &[(f32, f32)],
    duration: f32,
    loss: f32,
    fin: f32,
    hours: &[f32; N],
    rates: Bins,
    net: f32,
    length: f32,
    area: f32,
) {
    let cold = || Partition::new(rows, shape, duration, loss, fin, 0., Clock::Melt(hours)).unwrap();
    let fixed = || local_winter(rates, net.into());
    for h in [6, 23] {
        for kind in ["direct", "return", "both"] {
            for (n, pulse) in pulses().into_iter().enumerate() {
                let q = if kind == "return" { 0. } else { pulse };
                let r = if kind == "direct" { 0. } else { pulse };
                let volume = (q * length) + (r * length);
                let connected = volume > 0.;
                let mut entering = [0.; N];
                entering[h] = f64::from(q * length) / f64::from(length);
                let ret = (r * area) / area;
                let fitted = |local: Partition| {
                    local
                        .connected(
                            rows,
                            duration,
                            Clock::Melt(hours),
                            entering,
                            [0.; N],
                            0.,
                            fin + q,
                            0.,
                        )
                        .unwrap()
                };
                let old = if connected {
                    fitted(Partition::melt(hours, net).unwrap())
                } else {
                    cold()
                };
                let new = fitted(fixed());
                assert_eq!(new.rain, fixed().rain);
                let diff = |a: &Partition, b: &Partition| {
                    (0..h)
                        .map(|j| f64::from((a.soil[j] - b.soil[j]).abs()))
                        .fold(0., f64::max)
                };
                let base = fixed()
                    .connected(
                        rows,
                        duration,
                        Clock::Melt(hours),
                        [0.; N],
                        [0.; N],
                        0.,
                        fin,
                        0.,
                    )
                    .unwrap();
                eprintln!(
                    "STD,{i},{},{kind},{n},{pulse},{volume},{connected},{},{ret},{},{},{},{}",
                    h + 1,
                    entering[h],
                    old.soil[0],
                    new.soil[0],
                    diff(&old, &cold()),
                    diff(&new, &base)
                );
            }
        }
    }
}

struct Replay {
    wave: Timed,
    entry: Bins,
    residual: f64,
}

async fn replay(
    surface: Wave,
    plane: Plane,
    room: f64,
    rates: &Bins,
    net: f64,
    area: f64,
    rooms: &Bins,
    rain: bool,
    opening: Arrival,
    pulse: Arrival,
    raw: bool,
) -> Replay {
    use std::cell::RefCell;
    let store = |w: &Wave| w.mean().retained_m + w.mean().mobile_m;
    let initial = store(&surface);
    let inbox = RefCell::new(Vec::new());
    let outlet = RefCell::new(Vec::new());
    let enqueue = |h: usize| {
        // The producer sends a face crossing at hour close before accepting the
        // following interval. An empty transfer normally emits no queue entry.
        if (raw || pulse.volume() > 0.)
            && h < N
            && (pulse.at_s / HOUR).ceil().max(1.) as usize == h + 1
        {
            inbox.borrow_mut().push(pulse);
        }
    };
    enqueue(0);
    let shape = [(3600., (net / HOUR) as f32)];
    let forcing = if rain {
        Forcing::Rain(0., &shape)
    } else {
        Forcing::MeltRates(rates)
    };
    let mut entry = [0.; N];
    let wave = Timed::synchronized(
        surface,
        plane,
        room,
        forcing,
        net,
        area,
        opening,
        &inbox,
        &outlet,
        Recording::Full,
        async |h, v| {
            entry[h] = v;
            enqueue(h + 1);
            rooms[h]
        },
    )
    .await
    .unwrap()
    .0;
    assert_eq!(outlet.take(), wave.departures);
    assert!(inbox.take().is_empty());
    assert_eq!(
        wave.accepted_m3 + wave.transit.volume(),
        opening.volume() + pulse.volume()
    );
    if !rain {
        assert_eq!(wave.partition.rain, local_winter(*rates, net).rain);
    }
    let exits = wave.departures.iter().map(|a| a.volume()).sum::<f64>();
    let residual = area * (initial + net - store(&wave.closing) - entry.iter().sum::<f64>())
        + wave.accepted_m3
        - exits;
    let scale = area * (initial + net) + wave.accepted_m3;
    assert!(
        residual.abs() <= scale * f64::EPSILON * (wave.history.water_steps + N * 60 + N) as f64,
        "{residual} {scale}"
    );
    Replay {
        wave,
        entry,
        residual,
    }
}

fn prefix(a: &Replay, b: &Replay, t: f64) -> bool {
    let h = (t / HOUR) as usize;
    let x = &a.wave;
    let y = &b.wave;
    assert_eq!(x.partition.rain, y.partition.rain);
    let mut left = x.history.steps.iter().take_while(|s| s.end <= t);
    let mut right = y.history.steps.iter().take_while(|s| s.end <= t);
    // Test the prefix of already closed steps, including within the last hour.
    // A pulse inside an open step can itself introduce a new endpoint.
    for s in &mut left {
        let Some(r) = right.next() else {
            return false;
        };
        if (s.start, s.end, s.dt, s.rain_rate, s.mixing)
            != (r.start, r.end, r.dt, r.rain_rate, r.mixing)
            || !s
                .strips
                .iter()
                .map(|x| (x.probe_entry, x.spill, x.mobile, x.out))
                .eq(r
                    .strips
                    .iter()
                    .map(|x| (x.probe_entry, x.spill, x.mobile, x.out)))
        {
            return false;
        }
    }
    a.entry[..h] == b.entry[..h] && x.partition.direct[..h] == y.partition.direct[..h]
}

pub(super) async fn probe(
    i: usize,
    surface: Wave,
    plane: Plane,
    room: f64,
    rates: Bins,
    net: f64,
    area: f64,
    rooms: Bins,
) {
    eprintln!(
        "FIXED,{i},{area},{room},{net},{},{},{},{},{},{surface:?},{rates:?},{rooms:?}",
        plane.ks, plane.suction, plane.depression, plane.length, plane.alpha
    );
    let zero = Arrival::default();
    for case in [
        "event",
        "melt",
        "rain_on_snow",
        "bare",
        "carry",
        "retained",
        "saturated",
        "frozen",
    ] {
        let mut init = surface.clone();
        let mut p = plane;
        let mut capacity = room;
        let mut reply = rooms;
        let mut supply = rates;
        let mut local = net;
        match case {
            "melt" | "rain_on_snow" => {
                // At the surface both are already pack release. Include a dry gap
                // and a 1 mm effective interception debit. Never add rain twice.
                supply = [0.; N];
                supply[0] = 0.004 / HOUR;
                supply[23] = 0.003 / HOUR;
                if case == "rain_on_snow" {
                    supply[0] += 0.005 / HOUR;
                }
                local = supply.iter().sum::<f64>() * HOUR - 0.001;
            }
            "bare" => {
                local = 0.012;
            }
            "carry" => {
                supply = [0.; N];
                local = 0.001;
            }
            "saturated" | "frozen" => {
                capacity = 0.;
                reply = [0.; N];
                if case == "frozen" {
                    p.ks = 0.;
                }
            }
            "retained" => {
                init = Wave::u12_retained(surface.len(), 0.0005);
                p.depression = 0.001;
            }
            _ => {}
        }
        let run = |pulse, raw| {
            replay(
                init.clone(),
                p,
                capacity,
                &supply,
                local,
                area,
                &reply,
                case == "bare",
                zero,
                pulse,
                raw,
            )
        };
        let baseline = run(zero, false).await;
        // The daily sealing accumulator reads the bare shape before routing.
        let mut energy = 0.;
        if case == "bare" {
            super::soil::accumulate_rain_energy(&mut energy, &[(3600., (local / HOUR) as f32)]);
        }
        eprintln!(
            "SOURCE,{i},{case},{local},{energy},{},{}",
            baseline.wave.partition.rain[0], baseline.wave.partition.rain[23]
        );
        let nextday = |w: Wave, opening, pulse| {
            replay(
                w, p, capacity, &[0.; N], 0., area, &reply, false, opening, pulse, false,
            )
        };
        let tomorrow = nextday(baseline.wave.closing.clone(), zero, zero).await;
        for sec in [3599, 3600, 3601, 82800, 86399, 86400, 86401] {
            for kind in ["direct", "return", "both"] {
                for (n, depth) in pulses().into_iter().enumerate() {
                    let vol = area * f64::from(depth);
                    let pulse = Arrival {
                        at_s: sec as f64,
                        direct_m3: if kind == "return" { 0. } else { vol },
                        return_m3: if kind == "direct" { 0. } else { vol },
                    };
                    let today = if sec <= 86400 { pulse } else { zero };
                    let a = run(today, false).await;
                    let t = (sec as f64).min(86400.);
                    let old = prefix(&baseline, &a, t);
                    let boundary = (t / 60.).floor() * 60.;
                    assert!(prefix(&baseline, &a, boundary));
                    let empty = run(
                        Arrival {
                            at_s: today.at_s,
                            ..zero
                        },
                        true,
                    )
                    .await;
                    if n > 0 && sec <= 86400 {
                        assert!(prefix(&empty, &a, t));
                    }
                    let diff = baseline
                        .wave
                        .history
                        .steps
                        .iter()
                        .zip(a.wave.history.steps.iter())
                        .find(|(s, r)| {
                            s.end <= t && (s.start, s.dt, s.end) != (r.start, r.dt, r.end)
                        })
                        .map_or((0., 0., 0.), |(s, r)| (s.start, s.end, r.end));
                    assert_eq!(baseline.wave.partition.rain, a.wave.partition.rain);
                    let whole = |x: &Replay, y: &Replay| {
                        x.entry == y.entry
                            && x.wave.closing == y.wave.closing
                            && x.wave.departures == y.wave.departures
                    };
                    if sec >= 86400 || n == 0 {
                        assert!(whole(&baseline, &a));
                    }
                    let mut residual = a.residual;
                    let mut after_midnight = 0.;
                    if sec >= 86400 {
                        let later = if sec == 86401 {
                            Arrival { at_s: 1., ..pulse }
                        } else {
                            zero
                        };
                        let b = nextday(a.wave.closing.clone(), a.wave.transit, later).await;
                        assert_eq!(b.wave.accepted_m3, pulse.volume());
                        assert_eq!(b.wave.transit.volume(), 0.);
                        assert!(prefix(&tomorrow, &b, (sec - 86400) as f64));
                        residual += b.residual;
                        after_midnight = b.wave.accepted_m3;
                    }
                    let raw_changed = sec <= 86400 && !whole(&baseline, &empty);
                    let max = |x: &Bins, y: &Bins| {
                        x.iter()
                            .zip(y)
                            .map(|(a, b)| (a - b).abs())
                            .fold(0., f64::max)
                    };
                    eprintln!(
                        "WAVE,{i},{case},{sec},{kind},{n},{},{},{},{},{},{residual},{raw_changed},{old},{after_midnight},{},{},{},{},{},{},{}",
                        diff.0,
                        diff.1,
                        diff.2,
                        max(&empty.entry, &baseline.entry),
                        max(
                            &empty.wave.partition.direct,
                            &baseline.wave.partition.direct
                        ),
                        max(&empty.entry, &a.entry),
                        max(&empty.wave.partition.direct, &a.wave.partition.direct),
                        pulse.volume() / area,
                        a.wave.accepted_m3,
                        a.wave.transit.volume(),
                        max(&a.entry, &baseline.entry),
                        max(&a.wave.partition.direct, &baseline.wave.partition.direct)
                    );
                }
            }
        }
    }
}

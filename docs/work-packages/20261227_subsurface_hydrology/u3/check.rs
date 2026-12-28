fn bytes(x: impl serde::Serialize) -> Vec<u8> {
    bincode::serde::encode_to_vec(x, bincode::config::standard()).unwrap()
}

fn same<T: serde::Serialize>(x: T, y: T, field: &str, h: usize) {
    assert!(bytes(x) == bytes(y), "hour {} {field}", h + 1);
}

fn stock(surface: &Wave) -> f64 {
    let m = surface.mean();
    m.mobile_m + m.retained_m
}

fn balance(inputs: f64, outputs: f64, terms: usize) -> f64 {
    let residual = inputs - outputs;
    // Forward-error allowance per strip update and volume summation,
    // scaled by the actual throughflow including opening storage.
    let bound = (terms + 1) as f64 * f64::EPSILON * (inputs + outputs);
    assert!(
        residual.abs() <= bound,
        "balance {inputs} - {outputs}, allowed {bound}"
    );
    residual
}

// Reconstruct the debit from each strip independently of Hour totals.
// D6 sets surface percolation to zero between room publications.
fn strip_budget(out: &Hour, room: f64, bypass: f64) {
    let hist = &out.history;
    let n = out.room.len();
    let mut debits = vec![0.; n];
    let mut last = 0.;
    for step in hist.observed.iter() {
        for (debit, strip) in debits.iter_mut().zip(step.strips) {
            assert!(strip.probe_entry >= 0. && strip.out >= 0. && strip.out <= strip.mobile);
            *debit += strip.probe_entry;
        }
        last += step.strips[n - 1].out;
    }
    for (&remaining, &debit) in out.room.iter().zip(&debits) {
        assert!(remaining >= 0.);
        balance(room, remaining + debit, hist.water_steps);
    }
    let count = n * (hist.water_steps + 1);
    balance(
        out.infiltration,
        bypass + debits.iter().sum::<f64>() / n as f64,
        count,
    );
    balance(out.direct, last / n as f64, count);
}

fn replay(t: &Tape, policy: Recording) -> (Arrival, Vec<Arrival>) {
    let sparse = matches!(policy, Recording::Sparse);
    let arrivals: Vec<_> = t.inboxes.iter().flatten().copied().collect();
    let mut posts = Vec::new();
    let (reference, rows, excess, runoff) = Timed::coupled(
        t.opening.clone(),
        t.plane,
        t.storage,
        t.forcing.borrow(),
        t.net,
        t.area,
        t.carry,
        &arrivals,
        policy,
        Some(&mut |h, entry| {
            assert_eq!(posts.len(), h);
            posts.push(entry);
            Ok(t.hours.get(h).map_or(t.storage, |x| x.reply))
        }),
    )
    .unwrap();
    assert_eq!(posts.len(), N);
    let mut day = SurfaceDay::begin(
        t.opening.clone(),
        t.plane,
        t.storage,
        t.forcing.borrow(),
        t.net,
        t.area,
        t.carry,
        policy,
    );
    let (mut sent, mut count, mut received, mut row) = (0, 0, 0, 0);
    let mut observed = reference.history.observed.iter();
    let mut saved = reference.history.steps.iter();
    let (year, julian, cell) = t.id;
    let mut room = t.storage;
    let mut dispatched = t.carry.volume();
    for (h, expected) in posts.into_iter().enumerate() {
        let start = h as f64 * HOUR;
        let end = start + HOUR;
        let batch = &t.inboxes[h];
        // D6 dispatch is the owner of the zero-volume guarantee. The
        // separate pulse test deliberately violates it as a control.
        assert!(
            batch
                .iter()
                .all(|a| a.volume() > 0. && start <= a.at_s && a.at_s <= end)
        );
        let opening = stock(&day.state.surface) * t.area;
        if sparse {
            let before = bytes(&day.state);
            // Exercise a real rejection after processing the entire hour.
            drop(day.trial(room, batch));
            if t.hours.is_empty() {
                // A rejected trial on a different input must also leave
                // the requested retry indistinguishable from a clean run.
                let other = Arrival {
                    at_s: start,
                    direct_m3: 0.001,
                    return_m3: 0.,
                };
                drop(day.trial(0., &[other]));
            }
            assert!(before == bytes(&day.state), "rollback failed at {h}");
        }
        let out = day.trial(room, batch).commit();
        let s = &day.state;
        let history = &out.history;
        assert_eq!(s.hour, h + 1);
        assert!(out.infiltration >= 0.);
        same(out.infiltration, expected, "soil posting", h);
        same(
            (out.supply, out.infiltration as f32, out.direct, out.excess),
            (
                reference.partition.rain[h],
                reference.partition.soil[h],
                reference.partition.direct[h],
                reference.partition.excess[h],
            ),
            "partition",
            h,
        );
        same(&out.rows[..], &rows[row..row + out.rows.len()], "rows", h);
        row += out.rows.len();
        if sparse {
            same(
                &history.minute[..],
                &reference.history.minute[h * 60..(h + 1) * 60],
                "minutes",
                h,
            );
        } else {
            assert_eq!(history.water_steps, history.steps.len());
        }
        for step in history.steps.iter() {
            assert!(step.start >= start && step.end <= end && step.dt > 0.);
            same(step, saved.next().unwrap(), "step", h);
        }
        if sparse {
            assert_eq!(t.plane.percolation, 0.);
            strip_budget(&out, room, day.source.bypass);
            assert_eq!(history.observed.len(), history.water_steps);
            for step in history.observed.iter() {
                same(step, observed.next().unwrap(), "water advance", h);
            }
        }
        count += history.water_steps;
        same(
            &out.departures[..],
            &reference.departures[sent..sent + out.departures.len()],
            "departures",
            h,
        );
        sent += out.departures.len();
        same(
            &history.intake[..],
            &reference.history.intake[received..received + history.intake.len()],
            "arrivals",
            h,
        );
        received += history.intake.len();
        assert!(
            history
                .intake
                .iter()
                .all(|a| start <= a.at_s && a.at_s < end)
        );
        assert!(
            out.departures
                .iter()
                .all(|a| start < a.at_s && a.at_s <= end)
        );
        if let Some(x) = t.hours.get(h) {
            if sparse {
                same(
                    (
                        &s.surface,
                        &out.room,
                        out.infiltration,
                        count,
                        sent,
                        s.accepted_m3,
                    ),
                    (
                        &x.closing,
                        &x.remaining,
                        x.entry,
                        x.steps,
                        x.sent,
                        x.accepted_m3,
                    ),
                    "D6 snapshot",
                    h,
                );
            }
            room = x.reply;
        }
        let incoming = history.intake.iter().map(|a| a.volume()).sum::<f64>();
        let outgoing = out.departures.iter().map(|a| a.volume()).sum::<f64>();
        let closing = stock(&s.surface) * t.area;
        let supply = out.supply * t.area;
        let entry = out.entry_m3;
        let pending = s.pending.iter().map(|a| a.volume()).sum::<f64>();
        let terms = (history.water_steps + 1) * s.surface.len()
            + history.intake.len()
            + out.departures.len()
            + 60;
        let residual = balance(
            opening + supply + incoming,
            entry + closing + outgoing,
            terms,
        );
        dispatched += batch.iter().map(|a| a.volume()).sum::<f64>();
        let queue = balance(
            dispatched,
            s.accepted_m3 + pending,
            received + h + batch.len() + 1,
        );
        if sparse {
            println!(
                "{year},{julian},{cell},{},{},{},{},{},{opening},{supply},{incoming},{entry},{outgoing},{closing},{pending},{residual},{queue}",
                h + 1,
                history.water_steps,
                history.steps.len(),
                history.intake.len(),
                out.departures.len()
            );
        }
    }
    assert!(saved.next().is_none() && observed.next().is_none());
    assert_eq!(
        (count, sent, received, row),
        (
            reference.history.water_steps,
            reference.departures.len(),
            reference.history.intake.len(),
            rows.len()
        )
    );
    let (s, transit) = day.finish(&t.inboxes[N]);
    same(
        (
            s.surface,
            s.accepted_m3,
            transit,
            s.capture,
            s.reinfiltration,
            s.excess as f32,
            s.runoff as f32,
        ),
        (
            reference.closing,
            reference.accepted_m3,
            reference.transit,
            reference.capture,
            reference.reinfiltration,
            excess,
            runoff,
        ),
        "final state",
        N - 1,
    );
    let terminal = t.inboxes[N].iter().map(|a| a.volume()).sum::<f64>();
    balance(
        dispatched + terminal,
        s.accepted_m3 + transit.volume(),
        N + arrivals.len() + 1,
    );
    if sparse {
        if !t.hours.is_empty() {
            bound::compare(t, &reference.partition, transit);
        }
        eprintln!(
            "day,{year},{julian},{cell},{},{},{},{}",
            transit.direct_m3, transit.return_m3, terminal, row
        );
    }
    (transit, reference.departures)
}

fn synthetic() {
    let mut t = Tape {
        id: (0, 1, 1),
        opening: Wave::new(4),
        area: 8.,
        storage: 0.,
        plane: Plane {
            ks: 1e-6,
            percolation: 0.,
            suction: 0.08,
            depression: 0.001,
            length: 2.,
            alpha: 0.4,
        },
        forcing: Weather::Rain(
            3531.,
            vec![(84., 2e-5), (240., 1e-6), (80000., 0.), (84000., 5e-6)],
        ),
        net: 0.014,
        carry: Arrival::default(),
        inboxes: vec![vec![]; N + 1],
        hours: vec![],
    };
    t.opening.track_runon = true;
    t.opening.retain(0.0005);
    for (h, at_s, direct_m3, return_m3) in [
        (0, 3599., 0.001, 0.),
        (0, 3600., 0.002, 0.),
        (1, 3600., 0., 0.003),
        (1, 3601., 0.001, 0.),
        (23, 86399., 0., 0.004),
        (23, DAY, 0.005, 0.),
        (24, DAY, 0., 0.006),
    ] {
        t.inboxes[h].push(Arrival {
            at_s,
            direct_m3,
            return_m3,
        });
    }
    t.carry = replay(&t, Recording::Sparse).0;
    assert_eq!(
        t.carry,
        Arrival {
            at_s: 0.,
            direct_m3: 0.005,
            return_m3: 0.006
        }
    );
    t.id.1 = 2;
    t.inboxes.iter_mut().for_each(Vec::clear);
    t.opening = Wave::new(4);
    t.storage = 0.02;
    t.forcing = Weather::Melt([0.; N]);
    t.net = 0.001;
    assert_eq!(replay(&t, Recording::Sparse).0.volume(), 0.);
    t.id.1 = 3;
    t.carry = Arrival::default();
    let mut rates = [0.; N];
    rates[23] = 1e-5;
    t.net = rates[23] * HOUR;
    t.forcing = Weather::Melt(rates);
    replay(&t, Recording::Sparse);
    super::super::distributed::soil::prescribed();
}

pub fn run() {
    println!(
        "year,day,cell,hour,steps,kept,arrivals,sent,open_m3,supply_m3,in_m3,entry_m3,out_m3,close_m3,pending_m3,residual_m3,queue_m3"
    );
    let mut paths = std::env::args().skip(1).peekable();
    if paths.peek().is_none() {
        synthetic();
    }
    let matrix = paths.next_if(|p| p == "original" || p == "bound");
    let mut previous = std::collections::BTreeMap::new();
    let mut upstream = Vec::new();
    for path in paths {
        let raw = std::fs::read(&path).unwrap();
        let (t, n): (Tape, _) =
            bincode::serde::decode_from_slice(&raw, bincode::config::standard()).unwrap();
        assert_eq!(n, raw.len());
        assert!(selected(t.id.0, t.id.1));
        assert_eq!((t.hours.len(), t.inboxes.len()), (N, N + 1));
        if let Some(ref name) = matrix {
            if name == "bound" {
                bound::matrix(&t);
            } else {
                original::matrix(&t);
            }
            continue;
        }
        let (y, j, i) = t.id;
        let date = chrono::NaiveDate::from_yo_opt(y, j as u32).unwrap();
        if let Some(prior) = previous.remove(&(date, i)) {
            same(t.carry, prior, "carry from preceding day", 0);
        }
        if i == 1 {
            upstream.clear();
        }
        let incoming: Vec<_> = t
            .inboxes
            .iter()
            .flatten()
            .filter(|a| a.direct_m3 > 0.)
            .copied()
            .collect();
        same(incoming, upstream, "direct transfers from upstream", 0);
        let (closing, departures) = replay(&t, Recording::Sparse);
        previous.insert((date.succ_opt().unwrap(), i), closing);
        upstream = departures;
        replay(&t, Recording::Full);
    }
}

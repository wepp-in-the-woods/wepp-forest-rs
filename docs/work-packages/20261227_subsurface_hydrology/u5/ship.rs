// Keep the shipped driver's chronological column solve and final-hour
// evaporation. Only the U4 surface adapter is substituted.
type ResultDay = (Timed, Vec<Row>, f32, f32);

pub(in super::super) fn resume(
    opening: Wave,
    plane: Plane,
    storage: f64,
    forcing: Forcing<'_>,
    net: f64,
    area: f64,
    carry: Arrival,
    arrivals: &[Arrival],
    policy: Recording,
    update: Option<&mut dyn FnMut(usize, f64) -> Result<f64, String>>,
    id: (i32, i32, usize),
) -> Result<ResultDay, String> {
    let post = update.expect("U5 requires distributed soil feedback");
    assert!(matches!(policy, Recording::Sparse));
    static FIXED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    let fixed = *FIXED.get_or_init(|| std::path::Path::new("fixed-window").exists());
    let trace = selected(id.0, id.1);
    let weather = match &forcing {
        Forcing::Rain(t, s) => Forcing::Rain(*t, s),
        Forcing::MeltRates(slots) => Forcing::MeltRates(slots),
    };
    let mut route = Routing::begin(
        opening.clone(),
        plane,
        storage,
        weather,
        net,
        area,
        carry,
        fixed,
    );
    let mut room = storage;
    let mut replies = [(0., 0.); N];
    let mut start = 0;
    for (h, pair) in replies.iter_mut().enumerate() {
        let boundary = (h + 1) as f64 * HOUR;
        let n = arrivals[start..].partition_point(|a| a.at_s <= boundary);
        let (packet, _) = route.advance(h, room, &arrivals[start..start + n]);
        start += n;
        let entry = packet.depth_on(area);
        room = post(h, entry)?;
        *pair = (entry, room);
    }
    assert_eq!(start, arrivals.len());
    let result = route.finish(&[]);
    if trace {
        if !fixed {
            // The control uses recorded replies. Only the live callback
            // above can mutate the column, once per hour.
            let mut cursor = 0;
            let control = Timed::coupled(
                opening,
                plane,
                storage,
                forcing,
                net,
                area,
                carry,
                arrivals,
                policy,
                Some(&mut |h, entry| {
                    assert_eq!(cursor, h);
                    cursor += 1;
                    assert_eq!(
                        entry.to_bits(),
                        replies[h].0.to_bits(),
                        "entry {id:?} hour {h}"
                    );
                    Ok(replies[h].1)
                }),
            )?;
            assert_eq!(cursor, N);
            compare(id, &result, &control);
        }
        let history = &result.0.history;
        eprintln!(
            "WAVE,{},{},{},{},{},{},{},{},{}",
            id.0,
            id.1,
            id.2,
            history.water_steps,
            history.steps.len(),
            history.intake.len(),
            result.0.departures.len(),
            result.1.len(),
            history.minute.len()
        );
    }
    Ok(result)
}

fn compare(id: (i32, i32, usize), a: &ResultDay, b: &ResultDay) {
    let (left, right) = (&a.0, &b.0);
    assert_eq!(left.closing, right.closing, "state {id:?}");
    assert_eq!(left.transit, right.transit, "transit {id:?}");
    assert_eq!(left.departures, right.departures, "departures {id:?}");
    assert_eq!(left.history.intake, right.history.intake, "intake {id:?}");
    assert_eq!(
        (
            left.accepted_m3,
            left.reinfiltration,
            left.capture,
            a.2,
            a.3
        ),
        (
            right.accepted_m3,
            right.reinfiltration,
            right.capture,
            b.2,
            b.3
        ),
        "{id:?}"
    );
    let (p, q) = (&left.partition, &right.partition);
    assert_eq!(
        (p.direct, p.excess, p.rain, p.soil),
        (q.direct, q.excess, q.rain, q.soil),
        "partition {id:?}"
    );
    let (x, y) = (&left.history, &right.history);
    assert_eq!(x.water_steps, y.water_steps);
    assert_eq!(x.steps.len(), y.steps.len());
    for (l, r) in x.steps.iter().zip(y.steps.iter()) {
        assert_eq!(
            (l.start, l.end, l.dt, l.rain_rate),
            (r.start, r.end, r.dt, r.rain_rate),
            "step {id:?}"
        );
        assert!(l.mixing == r.mixing);
        assert_eq!(l.strips.len(), r.strips.len());
        for (v, w) in l.strips.iter().zip(r.strips) {
            assert_eq!(
                (v.spill, v.mobile, v.out),
                (w.spill, w.mobile, w.out),
                "strip {id:?}"
            );
        }
    }
    let minute = |v: &Minute| (v.rain, v.direct, v.excess);
    assert!(
        x.minute.iter().map(minute).eq(y.minute.iter().map(minute)),
        "minutes {id:?}"
    );
    let row = |v: &Row| {
        (
            v.time,
            v.rainfall_rate,
            v.liquid,
            v.infiltration,
            v.excess,
            v.ponding_periods,
        )
    };
    assert!(a.1.iter().map(row).eq(b.1.iter().map(row)), "events {id:?}");
}

// Record the daily consumer's accepted input before pass normalization.
pub(in super::super) fn bins(id: (i32, i32, usize), area: f64, flow: &Flow, hist: &History) {
    if selected(id.0, id.1) {
        for h in 0..N {
            eprintln!(
                "BIN,{},{},{},{},{},{},{},{},{}",
                id.0,
                id.1,
                id.2,
                h + 1,
                area,
                flow.rain[h],
                flow.direct[h],
                hist.returns_m3[h],
                flow.water[h]
            );
        }
    }
}

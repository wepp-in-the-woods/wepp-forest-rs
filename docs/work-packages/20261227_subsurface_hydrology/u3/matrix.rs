// Adapter for U2's unchanged stimuli and comparison code. Never run a soil step.
pub(super) fn matrix(t: &Tape) {
    use std::task::{Context, Waker};
    let Weather::Melt(rates) = t.forcing else {
        panic!("winter tape required")
    };
    let rooms = std::array::from_fn(|h| t.hours[h].reply);
    let task = probe(
        t.id.2,
        t.opening.clone(),
        t.plane,
        t.storage,
        rates,
        t.net,
        t.area,
        rooms,
    );
    assert!(
        std::pin::pin!(task)
            .poll(&mut Context::from_waker(Waker::noop()))
            .is_ready()
    );
}

fn assemble(mut day: SurfaceDay, rooms: &Bins, pulse: Arrival, raw: bool) -> (Timed, Bins) {
    let mut history = History {
        area_m2: day.area,
        ..Default::default()
    };
    let mut departures = Vec::new();
    let mut partition = Partition::default();
    let mut entry = [0.; N];
    let mut room = day.storage;
    for h in 0..N {
        let batch = if (raw || pulse.volume() > 0.)
            && (pulse.at_s / HOUR).ceil().max(1.) as usize == h + 1
        {
            std::slice::from_ref(&pulse)
        } else {
            &[]
        };
        let out = day.trial(room, batch).commit();
        room = rooms[h];
        for step in out.history.steps.iter() {
            history.steps.push(step);
        }
        history.water_steps += out.history.water_steps;
        history.intake.extend(out.history.intake);
        departures.extend(out.departures);
        partition.rain[h] = out.supply;
        partition.direct[h] = out.direct;
        partition.excess[h] = out.excess;
        partition.soil[h] = out.infiltration as f32;
        entry[h] = out.infiltration;
    }
    let (s, transit) = day.finish(&[]);
    (
        Timed {
            history,
            closing: s.surface,
            partition,
            departures,
            accepted_m3: s.accepted_m3,
            transit,
            reinfiltration: s.reinfiltration,
            capture: s.capture,
        },
        entry,
    )
}

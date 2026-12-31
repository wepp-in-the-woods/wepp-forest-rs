// A separate experiment. Reuse every opening, incoming packet and soil
// reply. Never feed these departures to a different column.
pub(super) fn compare(t: &Tape, original: &Partition, transit: Arrival) {
    let mut day = SurfaceDay::begin(
        t.opening.clone(),
        t.plane,
        t.storage,
        t.forcing.borrow(),
        t.net,
        t.area,
        t.carry,
        Recording::Sparse,
    );
    let mut room = t.storage;
    for (h, x) in t.hours.iter().enumerate() {
        let open = stock(&day.state.surface) * t.area;
        let out = day.trial(room, &t.inboxes[h]).commit();
        let close = stock(&day.state.surface);
        assert_eq!(day.state.accepted_m3, x.accepted_m3);
        assert_eq!(out.supply, original.rain[h]);
        let sent = out.departures.iter().map(|a| a.volume()).sum::<f64>();
        let received = out.history.intake.iter().map(|a| a.volume()).sum::<f64>();
        let terms = (out.history.water_steps + 1) * day.state.surface.len()
            + out.history.intake.len()
            + out.departures.len()
            + 60;
        let residual = balance(
            open + received + out.supply * t.area,
            close * t.area + out.entry_m3 + sent,
            terms,
        );
        let de = (out.infiltration - x.entry) * 1000.;
        let dq = (out.direct - original.direct[h]) * 1000.;
        let ds = (close - stock(&x.closing)) * 1000.;
        eprintln!(
            "window,{},{},{},{},{},{de},{dq},{ds},{residual}",
            t.id.0,
            t.id.1,
            t.id.2,
            h + 1,
            out.history.water_steps
        );
        room = x.reply;
    }
    assert_eq!(day.finish(&t.inboxes[N]).1, transit);
}

// Independently advance the W06 whole-strip water and sediment controls.
// Use the very same inlet at step close and the same diagnostic clock.
fn upwind(mut b: Bench, n: usize, c: f64, q: f64, travel: f64, gap: f64, key: &str) {
    let mut report = output(
        "upwind.csv",
        "id,loss,sequence,n,c,panels,phase,end_s,entry_m3,retained_m3,mobile_m3,out_m3,det_kg,dep_kg,export_kg,suspended_kg,first_s,last_s,peak_exit_ratio,dense_export_kg,water_error,mineral_error",
    );
    b.site.p.slopes = vec![b.grade; n];
    let area = b.site.p.area;
    let mut wave = Wave::new(n);
    let mut work = Workspace::new(vec![b.room; n]);
    let mut state = State::new(n);
    let mut ex = Exchange::default();
    let mut gross = vec![[0.; 2]; n];
    let mut local = [0.; 5];
    let (mut sent, mut entry, mut out, mut now) = (0., 0., 0., 0.);
    let (mut first, mut last, mut peak, mut dense) = (-1., -1., 0_f64, 0.);
    for (phase, duration, tag) in [
        ("first", 2., Some(1)),
        ("gap", gap, None),
        ("second", 2., Some(2)),
        ("tail", 4., None),
    ] {
        let span = duration * travel;
        let steps = (duration * 1.5 * n as f64 / c).ceil() as usize;
        let mut elapsed = 0.;
        for tick in 1..=steps {
            let edge = span * (tick as f64 / steps as f64);
            let dt = edge - elapsed;
            let balance = wave.advance_observed(
                b.plane,
                dt,
                0.,
                true,
                &mut work,
                |from, to, sub, strips, _, depth| {
                    let step = Step {
                        start: now + elapsed + from,
                        end: now + elapsed + to,
                        dt: sub,
                        rain_rate: 0.,
                        strips,
                        mixing: None,
                    };
                    let (budget, pass) = state
                        .advance(
                            &b.site.p,
                            &step,
                            (3, 1),
                            (b.site.width, b.site.width),
                            &[],
                            &mut ex,
                            &mut gross,
                        )
                        .unwrap();
                    add(&mut local, budget.rill);
                    if depth > 0. {
                        if first < 0. {
                            first = step.end;
                        }
                        last = step.end;
                        let volume = pass
                            .classes()
                            .iter()
                            .zip(b.site.p.particles)
                            .map(|(x, p)| x / (1000. * p.spg))
                            .sum::<f64>();
                        let ratio = volume / (area * depth);
                        peak = peak.max(ratio);
                        if ratio > 1. {
                            dense += total(pass.classes());
                        }
                    }
                },
            );
            entry += balance.entry * area;
            out += balance.runoff * area;
            if let Some(id) = tag {
                sent += q * dt;
                wave.accept(q * dt, area);
                let mass = b
                    .site
                    .p
                    .particles
                    .map(|p| p.frac * q * dt * (0.6589020236634798 / 0.03596318587850541));
                state.mobile[0].insert((id, 1), mass);
                ex.accepted.insert((id, 1), mass);
            }
            elapsed = edge;
        }
        now += span;
        let held = wave.mean().retained_m * area;
        let mobile = wave.mean().mobile_m * area;
        let water_error = relative(sent, held + mobile + entry + out);
        let mut mineral_error = 0_f64;
        let stock = state.inventory();
        for j in 0..3 {
            for k in 0..5 {
                let start = part(&ex.accepted, j)[k] + if j == 2 { local[k] } else { 0. };
                let spent =
                    part(&ex.exported, j)[k] + part(&ex.deposited, j)[k] + part(&stock, j)[k];
                mineral_error = mineral_error.max(relative(start, spent));
            }
        }
        assert!(water_error <= 1e-7 && mineral_error <= 1e-7);
        writeln!(report,"{key},{phase},{now},{entry},{held},{mobile},{out},{},{},{},{},{first},{last},{peak},{dense},{water_error},{mineral_error}",total(local),total(ex.deposited.classes()),total(ex.exported.classes()),total(stock.classes())).unwrap();
    }
}

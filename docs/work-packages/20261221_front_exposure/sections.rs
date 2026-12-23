// Appended to the scratch contact observer. Bounds are the 20 original strips.
#[derive(Default)]
pub(super) struct Section {
    pub exposure: f64,
    pub potential: f64,
    pub blocked: f64,
    pub peak: f64,
    pub generated: Classes,
    pub water: f64,
    pub out: Load,
    pub deposit: Load,
}

fn experiment(
    p: &Physics,
    mut plane: Plane,
    widths: (f64, f64),
    packet: &Crossing,
    make: impl Fn() -> Physics,
) {
    assert_eq!(p.slopes.len(), 20);
    assert_eq!(widths.0, widths.1);
    assert!(widths.0 > 0. && widths.0 <= p.spacing);
    plane.ks = 0.;
    plane.percolation = 0.;
    plane.depression = 0.;
    let c = &p.cover;
    eprintln!(
        "LAW {} {} {} {} {} {} {} {} {} {}",
        p.width,
        p.spacing,
        p.kr,
        widths.0,
        c.rilcov,
        c.canhgt_m,
        c.hmax_m,
        c.flivmx,
        p.slopes[0],
        p.slopes[1]
    );
    assert!(p.slopes[1..].iter().all(|s| *s == p.slopes[1]));
    // Bracket the actual iterative SHEARS threshold at adjacent doubles.
    for slope in [p.slopes[0], p.slopes[1]] {
        let stress = |q: f64| {
            erosion_rill_hydraulics(
                q / p.width * p.spacing,
                &ErosionShearSlopes {
                    cnslp: slope,
                    slpend: slope,
                },
                c,
                widths.0,
                p.spacing,
                false,
            )
            .unwrap()
            .shrsol_pa
        };
        let mut lo = 0_f64;
        let mut hi = packet.volume / (DURATION / 8.);
        assert!(stress(hi) > p.critical);
        while lo.next_up() < hi {
            let middle = (lo + hi) / 2.;
            if stress(middle) > p.critical {
                hi = middle;
            } else {
                lo = middle;
            }
        }
        eprintln!("ROOT {slope} {lo} {hi} {} {}", stress(lo), stress(hi));
    }
    std::thread::scope(|scope| {
        for factor in [1, 2, 4, 8, 16, 32] {
            for hz in [32, 64] {
                for (label, divisor) in
                    [("loaded", 8.), ("clear", 8.), ("quarter", 4.), ("long", 1.)]
                {
                    let mut physics = make();
                    physics.slopes = p
                        .slopes
                        .iter()
                        .flat_map(|s| std::iter::repeat_n(*s, factor))
                        .collect();
                    let mut a = packet.clone();
                    if label == "clear" {
                        a.load = Load::default();
                    }
                    scope.spawn(move || {
                        simulate(&physics, plane, widths, &a, label, DURATION / divisor, hz)
                    });
                }
            }
        }
    });
}

fn simulate(
    p: &Physics,
    plane: Plane,
    widths: (f64, f64),
    a: &Crossing,
    label: &str,
    duration: f64,
    hz: usize,
) {
    let n = p.slopes.len();
    let factor = n / 20;
    let mut state = State::new(n);
    let mut exchange = Exchange::default();
    exchange.sections.resize_with(20, Section::default);
    let mut gross = vec![[0.; 2]; n];
    let mut wave = Wave::new(n);
    let mut work = Workspace::new(vec![0.; n]);
    let mut incoming = Vec::new();
    let mut now = 0.;
    let mut tick = 1;
    let mut sent = 0.;
    let mut accepted = 0.;
    let mut water = 0.;
    let mut above = 0.;
    while now < 10. * WINDOW {
        let edge = tick as f64 / hz as f64;
        let mut end = edge;
        for split in [
            DURATION / 16.,
            DURATION / 8.,
            DURATION / 4.,
            DURATION / 2.,
            DURATION,
            DURATION * 2.,
        ] {
            if now < split {
                end = end.min(split);
            }
        }
        if end == edge {
            tick += 1;
        }
        let dt = end - now;
        for b in &incoming {
            let b: &Crossing = b;
            assert_eq!(b.at_s, now);
            wave.accept(b.volume, p.area);
            accepted += b.volume;
        }
        let flux = wave.advance_observed(
            plane,
            dt,
            0.,
            true,
            &mut work,
            |_, _, s, strips, mixing, _| {
                assert_eq!(s, dt);
                let step = Step {
                    start: now,
                    end,
                    dt,
                    rain_rate: 0.,
                    strips,
                    mixing,
                };
                let (balance, _) = state
                    .advance(
                        p,
                        &step,
                        (2, 1328),
                        widths,
                        &incoming,
                        &mut exchange,
                        &mut gross,
                    )
                    .unwrap();
                above += balance.above;
            },
        );
        water += flux.runoff * p.area;
        incoming.clear();
        let amount = a.volume * (end.min(duration) / duration) - sent;
        assert!(amount >= 0.);
        if amount > 0. {
            incoming.push(scaled(a, amount / a.volume, end));
        }
        sent += amount;
        now = end;
    }
    assert!(incoming.is_empty());
    let key = format!("{label} {n} {hz}");
    eprintln!(
        "TOTAL {key} {accepted} {water} {} {above} {} {} {} {}",
        stored(&wave, p.area),
        total(exchange.accepted.classes()),
        total(exchange.deposited.classes()),
        total(exchange.exported.classes()),
        total(state.inventory().classes())
    );
    for (i, zone) in exchange.sections.iter().enumerate() {
        let range = i * factor..(i + 1) * factor;
        let mut mobile = Load::default();
        for stock in &state.mobile[range.clone()] {
            mobile.mix(stock);
        }
        let storage = wave.cells[range]
            .iter()
            .map(|c| c.mobile_m * p.area / n as f64)
            .sum::<f64>();
        let mut line = format!(
            "ZONE {key} {} {} {} {} {} {} {} {storage}",
            i + 1,
            p.slopes[i * factor],
            zone.peak,
            zone.exposure,
            zone.potential,
            zone.blocked,
            zone.water
        );
        for m in zone.generated {
            line.push_str(&format!(" {m:e}"));
        }
        for load in [&a.load, &zone.out, &zone.deposit, &mobile] {
            assert!(
                load.0
                    .iter()
                    .all(|(key, _)| matches!(*key, (1, 1328) | (2, 1328)))
            );
            for ofe in [1, 2] {
                let mass = load
                    .0
                    .iter()
                    .find(|(key, _)| key.0 == ofe)
                    .map_or([0.; 5], |x| x.1);
                for m in mass {
                    line.push_str(&format!(" {m:e}"));
                }
            }
        }
        eprintln!("{line}");
    }
}

struct Sed {
    cells: Vec<Load>,
    local: Classes,
    ex: Exchange,
    zones: [Zone; 20],
    before: [f64; 2],
    early_cross: f64,
    partial: [f64; 2],
}
impl Sed {
    fn new(n: usize) -> Self {
        Self {
            cells: vec![Load::default(); n],
            local: [0.; 5],
            ex: Exchange::default(),
            zones: [Zone::default(); 20],
            before: [0.; 2],
            early_cross: 0.,
            partial: [0.; 2],
        }
    }
    fn report(&self, key: &str, files: &mut [Vec<u8>; 4]) {
        let mut closing = Load::default();
        for cell in &self.cells {
            closing.mix(cell);
        }
        let mut worst = 0_f64;
        for source in [DONOR, LOCAL, (0, 0)] {
            let by = |a: &Load| {
                if source.0 == 0 {
                    a.classes()
                } else {
                    a.0.iter().find(|p| p.0 == source).map_or([0.; 5], |p| p.1)
                }
            };
            let terms = [
                by(&self.ex.accepted),
                if source == DONOR { [0.; 5] } else { self.local },
                by(&self.ex.deposited),
                by(&self.ex.exported),
                by(&closing),
            ];
            for j in 0..6 {
                let [a, b, d, e, m] = terms.map(|v| if j == 5 { total(v) } else { v[j] });
                assert!([a, b, d, e, m].iter().all(|x| x.is_finite() && *x >= 0.));
                let err = (a + b) - (d + e + m);
                assert!(err.abs() <= 1e-7 * (a + b).max(d + e + m));
                if a + b > 0. {
                    worst = worst.max(err.abs() / (a + b));
                }
                writeln!(
                    files[2],
                    "{key},{},{},{a},{b},{d},{e},{m},{err}",
                    source.0,
                    j + 1
                )
                .unwrap();
            }
        }
        for (i, z) in self.zones.iter().enumerate() {
            let err = z.entered + z.det - z.bed - z.exported - z.mobile;
            assert!(err.abs() <= 1e-7 * (z.entered + z.det).max(z.bed + z.exported + z.mobile));
            writeln!(
                files[3],
                "{key},{},{},{},{},{},{},{},{},{err}",
                i + 1,
                z.entered,
                z.det,
                z.bed,
                z.exported,
                z.mobile,
                z.exposure,
                z.potential
            )
            .unwrap();
        }
        let sum = |get: fn(&Zone) -> f64| self.zones.iter().map(get).sum::<f64>();
        writeln!(
            files[1],
            "{key},{},{},{},{},{},{},{},{},{},{},{},{},{worst}",
            total(self.ex.accepted.classes()),
            total(self.local),
            total(self.ex.deposited.classes()),
            total(self.ex.exported.classes()),
            total(closing.classes()),
            sum(|z| z.exposure),
            sum(|z| z.potential),
            self.before[0],
            self.before[1],
            self.early_cross,
            self.partial[0],
            self.partial[1]
        )
        .unwrap();
    }
}

fn test_front(
    row: &str,
    forcing: &str,
    n: usize,
    c: f64,
    phase: f64,
    control: bool,
    chem: bool,
) -> [Vec<u8>; 4] {
    let mut files = std::array::from_fn(|_| vec![]);
    let site = Site::read(row);
    let clock = Clock::new(&site, n, c);
    let rate = clock.rate;
    let tau = clock.nominal * 1.5 / c;
    let unit = rate * tau;
    let depth = unit / clock.area;
    let fan = forcing == "fan";
    let stop = if forcing == "pulse" {
        clock.stop
    } else {
        2. * tau * n as f64
    };
    let cutoff = match forcing {
        "pulse" => clock.duration,
        "shock" => stop,
        "fan" => 0.,
        _ => unreachable!(),
    };
    let route = if control { "exact" } else { "tracked" };
    let key = format!("{},{forcing},{n},{c},{phase},{route}", site.id);
    let reference: Vec<_> = (1..=n)
        .map(|i| {
            if fan {
                Face {
                    b: 2. * i as f64 * tau / 3.,
                    front: 0.,
                }
            } else {
                Face::new(i as f64 * clock.dx, clock.dx / tau, cutoff)
            }
        })
        .collect();
    let mut state = Tracker::new(n, fan);
    let mut rows = vec![Pass::default(); n];
    let mut tests: Vec<_> = if chem {
        (0..if control { 2 } else { 4 })
            .map(|_| Sed::new(n))
            .collect()
    } else {
        vec![]
    };
    let mut arrivals = vec![None; n];
    let mut station = [[0_f64; 2]; 20];
    let mut now = 0.;
    let mut tick = if phase == 0. { 1 } else { 0 };
    let initial = if fan { n as f64 } else { 0. };
    let mut sent = initial;
    let mut out = 0.;
    let mut closure = 0_f64;
    let mut early = 0.;
    let mut ahead = 0_f64;
    let mut lag = 0_f64;
    let mut missing_area = 0.;
    let mut face_err = 0_f64;
    let grades: Vec<_> = (0..n)
        .map(|i| site.slope((i as f64 + 0.5) / n as f64))
        .collect();
    while now < stop {
        let edge = (tick as f64 + phase) * clock.nominal;
        let mut end = edge.min(stop);
        if now < cutoff {
            end = end.min(cutoff);
        }
        if end == edge {
            tick += 1;
        }
        let dt = end - now;
        assert!(dt > 0.);
        let input = if now < cutoff { dt / tau } else { 0. };
        sent += input;
        if control {
            let mut left = input;
            for ((x, h), s) in reference.iter().zip(&mut state.h).zip(&mut rows) {
                let duration = (end - now.max(x.front)).max(0.);
                let t = x.seconds(now, end, cutoff);
                *s = Pass {
                    opening: *h,
                    out: t / tau,
                    rate: if duration > 0. { t / duration } else { 0. },
                    face: duration / dt,
                    inside: 0.,
                };
                assert!(s.out >= 0. && s.out <= *h);
                *h = (*h - s.out) + left;
                left = s.out;
            }
        } else {
            state.advance(dt / tau, input, &mut rows);
        }
        out += rows[n - 1].out;
        closure = closure.max((sent - out - state.h.iter().sum::<f64>()).abs() / sent);
        let mut moves: [Load; 4] = std::array::from_fn(|_| Load::default());
        for (i, r) in rows.iter().enumerate() {
            let x = &reference[i];
            let sec = i / (n / 20);
            if (i + 1) % (n / 20) == 0 {
                let error = (r.out - x.seconds(now, end, cutoff) / tau).abs();
                station[sec][0] += error;
                if end <= x.front {
                    station[sec][1] += r.out;
                }
            }
            if r.opening == 0. {
                if r.inside > 0. {
                    missing_area += r.inside * dt * clock.area * site.width / site.p.spacing;
                }
            }
            let mut early_share = 0.;
            if r.out > 0. {
                let wet = dt * r.face;
                let start = end - wet;
                if arrivals[i].is_none() {
                    arrivals[i] = Some(start);
                    ahead = ahead.max(x.front - start);
                    lag = lag.max(start - x.front);
                }
                early_share = if end <= x.front {
                    1.
                } else if x.front <= start {
                    0.
                } else {
                    ((x.front - start) / wet).min(1.)
                };
                early += early_share * r.out;
                face_err += (r.out - r.rate * wet / tau).abs();
            }
            if !chem {
                continue;
            }
            for (j, s) in tests.iter_mut().enumerate() {
                let z = &mut s.zones[sec];
                let stock = &mut s.cells[i];
                if i % (n / 20) == 0 {
                    z.entered += total(moves[j].classes());
                }
                let inside = if j >= 2 { r.inside } else { 0. };
                let mut settled = [0.; 5];
                if r.opening > 0. && (r.face > 0. || inside > 0.) {
                    let mut change = [0.; 2];
                    let mut reaction = Reaction {
                        site: &site,
                        grade: grades[i],
                        area: clock.area,
                        water: Strip {
                            mobile: r.opening * depth,
                            out: 0.,
                            spill: 0.,
                        },
                        zone: z,
                        stock,
                        exchange: &mut s.ex,
                        added: &mut s.local,
                        settled: &mut settled,
                        front: false,
                        age: &mut change,
                    };
                    if inside > 0. {
                        reaction.apply(r.rate * rate, inside * dt);
                        s.partial[0] += reaction.age[0];
                        s.partial[1] += reaction.age[1];
                    }
                    if r.face > 0. {
                        reaction.apply(r.rate * rate, r.face * dt);
                    }
                    if end <= x.front {
                        s.before[0] += change[0];
                        s.before[1] += change[1];
                    }
                }
                let leaving = if r.out > 0. {
                    stock.withdraw([r.out / r.opening; 5])
                } else {
                    Load::default()
                };
                if early_share > 0. {
                    s.early_cross += total(leaving.classes()) * early_share;
                }
                stock.mix(&moves[j]);
                moves[j] = leaving;
                if (i + 1) % (n / 20) == 0 {
                    z.exported += total(moves[j].classes());
                }
            }
        }
        for (j, s) in tests.iter_mut().enumerate() {
            s.ex.exported.mix(&moves[j]);
            if j % 2 == 1 && input > 0. {
                let mut add = Load::default();
                add.insert(
                    DONOR,
                    site.p.particles.map(|p| {
                        p.frac * input * unit * (0.6589020236634798 / 0.03596318587850541)
                    }),
                );
                s.cells[0].mix(&add);
                s.ex.accepted.mix(&add);
                s.zones[0].entered += total(add.classes());
            }
        }
        now = end;
    }
    assert!(closure <= 1e-7 && face_err <= 1e-7 * sent * n as f64);
    let l1 = station.iter().map(|r| r[0]).sum::<f64>() / (20. * sent);
    let step_early = station.iter().map(|r| r[1]).sum::<f64>() * unit / 20.;
    let first = arrivals[n - 1].unwrap();
    writeln!(
        files[0],
        "{key},{},{},{},{closure},{l1},{step_early},{},{ahead},{lag},{first},{},{missing_area},{}",
        sent * unit,
        out * unit,
        state.h.iter().sum::<f64>() * unit,
        early * unit / n as f64,
        reference[n - 1].front,
        face_err / (sent * n as f64)
    )
    .unwrap();
    for (j, s) in tests.iter_mut().enumerate() {
        for (i, cell) in s.cells.iter().enumerate() {
            s.zones[i / (n / 20)].mobile += total(cell.classes());
        }
        let contact = if j >= 2 { "area" } else { "face" };
        s.report(&format!("{key},{contact},{}", j % 2), &mut files);
    }
    files
}

pub fn front_lab() {
    let args: Vec<_> = std::env::args().collect();
    let inputs = std::fs::read_to_string("inputs.csv").unwrap();
    let row = inputs
        .lines()
        .find(|r| r.split(',').next() == Some(&args[1]))
        .unwrap();
    if args[2] == "cycle" {
        if args[1] == "1641" {
            geometry();
        }
        cycle(&Site::read(row), row);
        return;
    }
    let col = "id,forcing,n,c,phase,route";
    let label = format!("{col},contact,loaded");
    let mut files = [
        output(
            "water.csv",
            &format!(
                "{col},supply_m3,out_m3,stored_m3,water_error,mean_L1,whole_early_m3,early_m3,max_lead_s,max_lag_s,arrival_s,ref_s,unfunded_area_m2s,rate_error"
            ),
        ),
        output(
            "events.csv",
            &format!(
                "{label},input_kg,det_kg,dep_kg,export_kg,mobile_kg,exposure_m2s,potential_kg,before_det_kg,before_dep_kg,early_cross_kg,partial_det_kg,partial_dep_kg,source_error"
            ),
        ),
        output(
            "minerals.csv",
            &format!("{label},origin,class,input_kg,det_kg,dep_kg,export_kg,mobile_kg,residual_kg"),
        ),
        output(
            "sections.csv",
            &format!(
                "{label},section,input_kg,det_kg,dep_kg,export_kg,mobile_kg,exposure_m2s,potential_kg,residual_kg"
            ),
        ),
    ];
    let n = args[3].parse().unwrap();
    let tests = match args[2].as_str() {
        "base" => vec![("pulse", 0.375, 0., false, true)],
        "exact" => vec![("pulse", 0.375, 0., true, true)],
        "shift" => (1..8)
            .map(|i| ("pulse", 0.375, i as f64 / 8., false, true))
            .collect(),
        "step" => vec![
            ("pulse", 0.1875, 0., false, true),
            ("pulse", 0.75, 0., false, true),
        ],
        "water" => [0.1875, 0.375, 0.75]
            .into_iter()
            .flat_map(|c| [("fan", c, 0., false, false), ("shock", c, 0., false, false)])
            .collect(),
        _ => unreachable!(),
    };
    for (kind, c, phase, control, chem) in tests {
        let result = test_front(row, kind, n, c, phase, control, chem);
        for (file, data) in files.iter_mut().zip(result) {
            file.write_all(&data).unwrap();
        }
    }
}

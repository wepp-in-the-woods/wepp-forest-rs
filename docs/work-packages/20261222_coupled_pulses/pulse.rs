const QUARTERS: usize = 4;
fn part(x: &Load, i: usize) -> Classes {
    x.0.iter()
        .find(|e| e.0 == (i + 1, 1))
        .map_or([0.; 5], |e| e.1)
}
fn relative(lhs: f64, rhs: f64) -> f64 {
    assert!(lhs.is_finite() && rhs.is_finite() && lhs >= 0. && rhs >= 0.);
    if lhs == rhs {
        0.
    } else {
        (lhs - rhs).abs() / lhs.max(rhs)
    }
}
fn pulse_times(v: &[(f64, [f64; 6])], j: usize) -> [f64; 5] {
    let total = v.iter().map(|x| x.1[j]).sum::<f64>();
    if total == 0. {
        return [-1.; 5];
    }
    let mut stamps = [-1.; 5];
    let mut sum = 0.;
    for (time, amount) in v {
        let x = amount[j];
        if x > 0. {
            if stamps[0] < 0. {
                stamps[0] = *time;
            }
            sum += x;
            for (k, p) in [0.01, 0.5, 0.99].iter().enumerate() {
                if stamps[k + 1] < 0. && sum >= total * p {
                    stamps[k + 1] = *time;
                }
            }
            stamps[4] = *time;
        }
    }
    stamps
}
pub fn paired_lab() {
    let args: Vec<_> = std::env::args().collect();
    let input = std::fs::read_to_string("inputs.csv").unwrap();
    let row = input
        .lines()
        .find(|r| r.split(',').next() == Some(&args[1]))
        .unwrap();
    let mut site = Site::read(row);
    let path = args[2].as_str();
    let test = args[3].as_str();
    let n: usize = args[4].parse().unwrap();
    let c: f64 = args[5].parse().unwrap();
    let panels: usize = args[6].parse().unwrap();
    let key = args[1..7].join(",");
    let patch = test == "patch";
    if test == "donor" {
        site.p.kr = 0.;
    }
    let gap = match test {
        "late" => 8.,
        "one" => 1.,
        "two" => 2.,
        "four" => 4.,
        _ => 0.5,
    };
    let q = if site.id == 1641 {
        0.03596318587850541 / (29.30675417834724 / 8.)
    } else {
        0.03005799226877129
    };
    let breadth = site.p.area / site.length;
    let v = (site.alpha.powi(2) * q / breadth).cbrt();
    let depth = q / breadth / v;
    let travel = site.length / v;
    let dx = site.length / n as f64;
    let area = site.p.area / n as f64;
    let val = |i: usize| row.split(',').nth(i).unwrap().parse::<f64>().unwrap();
    let (room, depression) = match path {
        "sealed" => (0., 0.),
        "storage" => (0., 0.5 * depth),
        "intake" => (0.5 * depth, 0.),
        "both" => (0.5 * depth, 0.5 * depth),
        "deep" => (0.1, 0.),
        "pond" => (0.1, 0.5 * depth),
        "profile" => (0.1, val(18)),
        _ => unreachable!(),
    };
    let plane = Plane {
        ks: val(16),
        suction: val(17),
        percolation: 0.,
        depression,
        length: site.length as f32,
        alpha: site.alpha as f32,
    };
    let b = Bench {
        site,
        plane,
        grade: val(20),
        dx,
        area,
        room,
    };
    if args.get(7).is_some_and(|x| x == "upwind") {
        return upwind(b, n, c, q, travel, gap, &key);
    }
    let mut cells: Vec<StripState> = (0..n).map(|_| StripState::default()).collect();
    let mut acc: [Account; QUARTERS] = std::array::from_fn(|_| Account::default());
    if patch {
        for s in &mut cells[n / 2..3 * n / 4] {
            s.f = 1.;
            s.w = 1.;
            s.mobile.0[2] = depth;
            s.held.0[2] = depression;
            acc[2].accepted.0[2] += depth + depression;
        }
    }
    let base = "id,loss,sequence,n,c,panels";
    let mut events = output(
        "events.csv",
        &format!(
            "{base},phase,end_s,steps,max_cfl,max_patches,patches,wet_m,water_in_m3,entry_m3,retained_m3,mobile_m3,out_m3,reinf_m3,capture_m3,input_kg,det_kg,dep_kg,export_kg,suspended_kg,splits,emptied,out_at_dry_m3,limited,water_error,mineral_error"
        ),
    );
    let mut zones = output(
        "zones.csv",
        &format!(
            "{base},phase,section,in_m3,entry_m3,retained_m3,mobile_m3,out_m3,input_kg,det_kg,dep_kg,export_kg,suspended_kg,first_s,last_s,flow_steps"
        ),
    );
    let mut origins = output(
        "origins.csv",
        &format!(
            "{base},phase,origin,water_in_m3,entry_m3,retained_m3,mobile_m3,out_m3,input_kg,det_kg,dep_kg,export_kg,suspended_kg"
        ),
    );
    let mut classes = output(
        "classes.csv",
        &format!("{base},origin,class,input_kg,det_kg,dep_kg,export_kg,suspended_kg,residual_kg"),
    );
    let mut times = output(
        "timing.csv",
        &format!("{base},section,kind,origin,first_s,p01_s,p50_s,p99_s,last_s,censored"),
    );
    let mut health = output(
        "exposure.csv",
        &format!(
            "{base},phase,peak_kg_m3,peak_donor_kg_m3,peak_s,peak_strip,volume_m3,suspended_kg,solid_ratio,still_m,history_m3,still_history_m3,active_history_m3"
        ),
    );
    let mut dense = output(
        "solids.csv",
        &format!(
            "{base},phase,peak_ratio,strip,at_s,water_m3,mass_kg,donor_kg,peak_exit_ratio,dense_out_m3,dense_export_kg,dense_donor_kg"
        ),
    );
    // Diagnostic only. Water volume is the denominator, not mixture volume.
    let solid = |load: &Load| {
        load.classes()
            .iter()
            .zip(b.site.p.particles)
            .map(|(x, p)| x / (1000. * p.spg))
            .sum::<f64>()
    };
    let donors = |load: &Load| total(part(load, 0)) + total(part(load, 1));
    let mut trace=args.get(7).filter(|x|x.as_str()=="trace").map(|_| output("trace.csv","phase,strip,end_s,dt_s,opening_m3,in_m3,entry_m3,capture_m3,out_m3,closing_m3,retained_m3,opening_kg,in_kg,det_kg,dep_kg,out_kg,closing_kg,stock_ratio,exit_ratio,wet_fraction"));
    let mut profiles: [Vec<(f64, [f64; 6])>; QUARTERS] = std::array::from_fn(|_| Vec::new());
    let mut high = 0_f64;
    let mut water_error = 0_f64;
    let mut mineral_error = 0_f64;
    let mut step_count = 0;
    let mut heights = vec![0.; n];
    let mut origin = 0.;
    let mut max_patches = usize::from(patch);
    for (phase, duration, tag) in [
        ("first", 2., Some(0)),
        ("gap", gap, None),
        ("second", 2., Some(1)),
        ("tail", 4., None),
    ] {
        if phase == "second" {
            // Counterfactual only. Neither stored volume nor soil room changes.
            for cell in &mut cells {
                if test == "erase" || (test == "forget" && cell.f == 0.) {
                    cell.front = 0.;
                }
            }
        }
        let mut peak_ratio = [0_f64; 6];
        let mut dense_export = [0_f64; 4];
        let mut concentration = [0_f64; 7];
        let span = duration * travel;
        let steps = (duration * 1.5 * n as f64 / c).ceil() as usize;
        let mut elapsed = 0.;
        let mut start = [-1.; QUARTERS];
        let mut last = [-1.; QUARTERS];
        let mut active = [0; QUARTERS];
        let mut patches = 0;
        for tick in 1..=steps {
            let edge = span * (tick as f64 / steps as f64);
            while elapsed < edge {
                let mut peak = depth;
                for (x, s) in heights.iter_mut().zip(&cells) {
                    *x = s.depth();
                    peak = peak.max(*x);
                }
                let fast = 1.5 * b.site.alpha * peak.sqrt();
                let dt = (edge - elapsed).min(dx / fast);
                high = high.max(fast * dt / dx);
                let end = if dt == edge - elapsed {
                    edge
                } else {
                    elapsed + dt
                };
                assert!(end > elapsed);
                step_count += 1;
                let time = origin + end;
                let mut inlet = Parcel::default();
                if let Some(id) = tag {
                    inlet.q = q / breadth;
                    inlet.water.0[id] = q * dt / area;
                    inlet.load.insert(
                        (id + 1, 1),
                        b.site
                            .p
                            .particles
                            .map(|p| p.frac * q * dt * (0.6589020236634798 / 0.03596318587850541)),
                    );
                }
                let mut preceding = false;
                patches = 0;
                for (i, s) in cells.iter_mut().enumerate() {
                    let idx = i / (n / 4);
                    let a = &mut acc[idx];
                    if i % (n / 4) == 0 {
                        a.accepted.add(inlet.water);
                        a.exchange.accepted.mix(&inlet.load);
                    }
                    let mut slope = 0.;
                    if s.f == 1. && i > 0 && i + 1 < n && heights[i + 1] > 0. && heights[i - 1] > 0.
                    {
                        let x = heights[i] - heights[i - 1];
                        let y = heights[i + 1] - heights[i];
                        if x * y > 0. {
                            slope = 0.5 * x.signum() * x.abs().min(y.abs());
                        }
                    }
                    // Strip 201 is the second-pulse maximum in the 256-strip
                    // short-gap 1641 run. Compare it with the final strip.
                    let probe = trace.is_some()
                        && (i + 1 == 201 || i + 1 == n)
                        && (s.mobile.sum() > 0. || inlet.water.sum() > 0.);
                    let before = probe.then(|| {
                        [
                            s.mobile.sum() * area,
                            inlet.water.sum() * area,
                            s.soil.sum() * area,
                            a.capture * area,
                            total(s.load.classes()),
                            total(inlet.load.classes()),
                            total(a.det),
                            total(a.exchange.deposited.classes()),
                        ]
                    });
                    inlet = s.advance(&b, dt, slope, inlet, panels, a);
                    if let Some([m, arrived, soil, captured, stock, added, det, dep]) = before {
                        let current = s.mobile.sum() * area;
                        let q = inlet.water.sum() * area;
                        let sr = if current > 0. {
                            solid(&s.load) / current
                        } else {
                            0.
                        };
                        let er = if q > 0. { solid(&inlet.load) / q } else { 0. };
                        writeln!(trace.as_mut().unwrap(),"{phase},{},{time},{dt},{m},{arrived},{},{},{q},{current},{},{stock},{added},{},{},{},{},{sr},{er},{}",i+1,s.soil.sum()*area-soil,a.capture*area-captured,s.held.sum()*area,total(a.det)-det,total(a.exchange.deposited.classes())-dep,total(inlet.load.classes()),total(s.load.classes()),s.f).unwrap();
                    }
                    if s.f > 0. {
                        let volume = s.mobile.sum() * area;
                        let ratio = solid(&s.load) / volume;
                        assert!(ratio.is_finite());
                        if ratio > peak_ratio[0] {
                            peak_ratio = [
                                ratio,
                                (i + 1) as f64,
                                time,
                                volume,
                                total(s.load.classes()),
                                donors(&s.load),
                            ];
                        }
                    }
                    if i + 1 == n && inlet.water.sum() > 0. {
                        let volume = inlet.water.sum() * area;
                        let ratio = solid(&inlet.load) / volume;
                        assert!(ratio.is_finite());
                        dense_export[0] = dense_export[0].max(ratio);
                        if ratio > 1. {
                            dense_export[1] += volume;
                            dense_export[2] += total(inlet.load.classes());
                            dense_export[3] += donors(&inlet.load);
                        }
                    }
                    if phase == "first" && s.f > 0. {
                        let volume = s.mobile.sum() * area;
                        let classes = s.load.classes();
                        let mass = total(classes);
                        let ratio = mass / volume;
                        if ratio > concentration[0] {
                            let solid = classes
                                .iter()
                                .zip(b.site.p.particles)
                                .map(|(x, p)| x / (1000. * p.spg))
                                .sum::<f64>();
                            concentration = [
                                ratio,
                                total(part(&s.load, 0)) / volume,
                                time,
                                (i + 1) as f64,
                                volume,
                                mass,
                                solid / volume,
                            ];
                        }
                    }
                    if s.f > 0. && !preceding {
                        patches += 1;
                    }
                    preceding = s.f == 1.;
                    if (i + 1) % (n / 4) == 0 && inlet.water.sum() > 0. {
                        a.cut.add(inlet.water);
                        a.exchange.exported.mix(&inlet.load);
                        if start[idx] < 0. {
                            start[idx] = time;
                        }
                        last[idx] = time;
                        active[idx] += 1;
                        let mut bins = [0.; 6];
                        for j in 0..3 {
                            bins[j] = inlet.water.0[j];
                            bins[j + 3] = total(part(&inlet.load, j));
                        }
                        profiles[idx].push((time, bins));
                    }
                }
                max_patches = max_patches.max(patches);
                elapsed = end;
            }
        }
        write!(dense, "{key},{phase}").unwrap();
        for x in peak_ratio.into_iter().chain(dense_export) {
            write!(dense, ",{x}").unwrap();
        }
        writeln!(dense).unwrap();
        origin += span;
        let still = cells
            .iter()
            .filter(|s| s.f == 0. && s.held.sum() > 0.)
            .map(|s| s.w * dx)
            .sum::<f64>();
        let stationary = cells
            .iter()
            .filter(|s| s.f == 0.)
            .map(|s| s.front * area)
            .sum::<f64>();
        let active_history = cells
            .iter()
            .filter(|s| s.f > 0.)
            .map(|s| s.front * area)
            .sum::<f64>();
        if phase == "first" || phase == "gap" {
            write!(health, "{key},{phase}").unwrap();
            if phase == "first" {
                for x in concentration {
                    write!(health, ",{x}").unwrap();
                }
            } else {
                write!(health, ",,,,,,,").unwrap();
            }
            writeln!(
                health,
                ",{still},{},{stationary},{active_history}",
                stationary + active_history
            )
            .unwrap();
        }
        let mut bed = Load::default();
        let mut mobile = Load::default();
        let mut local = [0.; 5];
        let (mut water, mut held, mut soil) =
            (Water::default(), Water::default(), Water::default());
        let mut wet = 0.;
        for (i, a) in acc.iter().enumerate() {
            let (mut m, mut r, mut e) = (Water::default(), Water::default(), Water::default());
            let mut stock = Load::default();
            for s in &cells[i * n / 4..(i + 1) * n / 4] {
                m.add(s.mobile);
                r.add(s.held);
                e.add(s.soil);
                stock.mix(&s.load);
                wet += s.f * dx;
            }
            mobile.mix(&stock);
            bed.mix(&a.exchange.deposited);
            add(&mut local, a.det);
            water.add(m);
            held.add(r);
            soil.add(e);
            for j in 0..3 {
                water_error = water_error.max(relative(
                    a.accepted.0[j],
                    a.cut.0[j] + m.0[j] + r.0[j] + e.0[j],
                ));
                for k in 0..5 {
                    let input =
                        part(&a.exchange.accepted, j)[k] + if j == 2 { a.det[k] } else { 0. };
                    let spent = part(&a.exchange.deposited, j)[k]
                        + part(&a.exchange.exported, j)[k]
                        + part(&stock, j)[k];
                    mineral_error = mineral_error.max(relative(input, spent));
                }
            }
            writeln!(
                zones,
                "{key},{phase},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                i + 1,
                a.accepted.sum() * area,
                e.sum() * area,
                r.sum() * area,
                m.sum() * area,
                a.cut.sum() * area,
                total(a.exchange.accepted.classes()),
                total(a.det),
                total(a.exchange.deposited.classes()),
                total(a.exchange.exported.classes()),
                total(stock.classes()),
                start[i],
                last[i],
                active[i]
            )
            .unwrap();
        }
        let first = &acc[0];
        let exit = &acc[3];
        let mut accepted = first.accepted;
        accepted.0[2] = acc[2].accepted.0[2];
        for j in 0..3 {
            let incoming = part(&first.exchange.accepted, j);
            let det = if j == 2 { local } else { [0.; 5] };
            let dep = part(&bed, j);
            let export = part(&exit.exchange.exported, j);
            let suspended = part(&mobile, j);
            water_error = water_error.max(relative(
                accepted.0[j],
                soil.0[j] + held.0[j] + water.0[j] + exit.cut.0[j],
            ));
            writeln!(
                origins,
                "{key},{phase},{},{},{},{},{},{},{},{},{},{},{}",
                j + 1,
                accepted.0[j] * area,
                soil.0[j] * area,
                held.0[j] * area,
                water.0[j] * area,
                exit.cut.0[j] * area,
                total(incoming),
                total(det),
                total(dep),
                total(export),
                total(suspended)
            )
            .unwrap();
            for k in 0..5 {
                let (left, right) = (incoming[k] + det[k], dep[k] + export[k] + suspended[k]);
                mineral_error = mineral_error.max(relative(left, right));
                if phase == "tail" {
                    writeln!(
                        classes,
                        "{key},{},{},{},{},{},{},{},{}",
                        j + 1,
                        k + 1,
                        incoming[k],
                        det[k],
                        dep[k],
                        export[k],
                        suspended[k],
                        left - right
                    )
                    .unwrap();
                }
            }
        }
        let sum = |v: fn(&Account) -> f64| acc.iter().map(v).sum::<f64>();
        writeln!(events,"{key},{phase},{origin},{step_count},{high},{max_patches},{patches},{wet},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{water_error},{mineral_error}",accepted.sum()*area,soil.sum()*area,held.sum()*area,water.sum()*area,exit.cut.sum()*area,sum(|a|a.reinf)*area,sum(|a|a.capture)*area,total(first.exchange.accepted.classes()),total(local),total(bed.classes()),total(exit.exchange.exported.classes()),total(mobile.classes()),sum(|a|a.splits as f64),sum(|a|a.emptied as f64),sum(|a|a.exiting_dry)*area,sum(|a|a.limited as f64)).unwrap();
        assert!(
            water_error <= 1e-7 && mineral_error <= 1e-7,
            "{key} {phase} {water_error} {mineral_error}"
        );
    }
    for (i, profile) in profiles.iter().enumerate() {
        for j in 0..6 {
            let [first, low, mid, hi, last] = pulse_times(profile, j);
            writeln!(
                times,
                "{key},{},{},{},{first},{low},{mid},{hi},{last},{}",
                i + 1,
                if j < 3 { "water" } else { "mineral" },
                j % 3 + 1,
                u8::from(last == origin)
            )
            .unwrap();
        }
    }
}

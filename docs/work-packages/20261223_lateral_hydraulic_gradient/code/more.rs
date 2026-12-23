fn inputstate(rows: &[Vec<f64>], hill: usize) -> Column {
    let mut c = col(true);
    c.layers.resize(rows.len(), c.layers[0].clone());
    for (l, v) in c.layers.iter_mut().zip(rows) {
        l.dz = v[9] as f32;
        l.st = v[10] as Depth;
        l.ice = v[11] as Depth;
        l.wp = v[12] as f32;
        l.fc = v[13] as f32;
        l.ul = v[14] as f32;
        l.threshold = v[15] as f32;
        l.frost_k = v[16] as f32;
        l.frost_mean_k = l.frost_k;
        l.lateral_k = v[17] as f32;
        l.hk = v[18] as f32;
        l.coca = v[19] as f32;
        l.cpm = v[20] as f32;
        assert_eq!(l.ice, 0.);
    }
    c.bottom = BottomBoundary::WithThickness {
        depth: 10.,
        bed_k: Some(if hill == 572 { 0.0018 / 3.6e6 } else { 0. }),
    };
    c.flows = Some(vec![]);
    c
}
#[test]
fn real_states() {
    let mut w = file(
        "matched",
        "hill,year,day,ofe,hour,rule,n,area,input,lat,overflow,deep,closing,et,residual,donor,d2,d3,u2,eligible,missing_et,closure_b,air_entry_m",
    );
    for hill in [90, 417, 572] {
        let text = std::fs::read_to_string(format!(
            "../raw/{}{hill}.log",
            if DISTRIBUTED { "D" } else { "S" }
        ))
        .unwrap();
        let lines: Vec<Vec<f64>> = text
            .lines()
            .filter_map(|s| s.strip_prefix("BW,["))
            .map(|s| {
                s.trim_end_matches(']')
                    .split(", ")
                    .map(|x| x.parse().unwrap())
                    .collect()
            })
            .collect();
        let count = if hill == 572 { 6 } else { 4 };
        for rows in lines.chunks_exact(count) {
            let v = &rows[0];
            for k in KINDS {
                let ns: &[usize] = if k.starts_with("head") || k == "sec33" {
                    &[1, 16, 64]
                } else {
                    &[1]
                };
                for &n in ns {
                    let mut c = inputstate(rows, hill);
                    let h = curves(&c, k);
                    let opening = stock(&c);
                    vertical(&mut c, k, v[8] as Depth, n, &h);
                    let mut evap = 0.;
                    let mut missing = 0.;
                    for (l, r) in c.layers.iter_mut().zip(rows) {
                        let draw = (r[27] - r[28]) as Depth;
                        if draw > l.st {
                            missing += (draw - l.st) as f64;
                        }
                        l.st -= draw.min(l.st);
                        evap += draw as f64;
                    }
                    let mut pre: Vec<_> = c.layers.iter().map(|l| l.st as f64).collect();
                    let marker = c.flows.as_ref().unwrap().len();
                    let (lat, ret, _) = drain(&mut c, k, 0.002, v[6] as f32, v[7] as f32);
                    let mut donor = 0;
                    let (mut deep, mut d2, mut d3, mut u2) = (0., 0., 0., 0.);
                    for flow in &c.flows.as_ref().unwrap()[marker..] {
                        if let Flow::Up(i, q) = *flow {
                            pre[i] = c.layers[i].ul as f64;
                            pre[i - 1] = (pre[i - 1] as Depth + q as Depth) as f64;
                        }
                    }
                    for flow in c.flows.as_ref().unwrap() {
                        match *flow {
                            Flow::Down(i, q) if i == count - 1 => deep += q,
                            Flow::Down(1, q) => d2 += q,
                            Flow::Down(2, q) => d3 += q,
                            Flow::Up(1, q) => u2 += q,
                            Flow::Lateral(i, _) => {
                                if donor == 0 {
                                    donor = i + 1;
                                }
                            }
                            _ => (),
                        }
                    }
                    let mut mask = 0usize;
                    for (i, l) in c.layers.iter().enumerate() {
                        let test = |j: usize| {
                            j + 1 == count || pre[j + 1] as Depth >= c.layers[j + 1].ul as Depth
                        };
                        if pre[i] >= l.threshold as f64
                            && if k == "chain" {
                                (i..count).all(test)
                            } else {
                                test(i)
                            }
                        {
                            mask |= 1 << i;
                        }
                    }
                    let closing = stock(&c);
                    let err =
                        opening + v[8] - evap + missing - lat as f64 - ret as f64 - deep - closing;
                    if k == "control" {
                        for (l, r) in c.layers.iter().zip(rows) {
                            assert_eq!(l.st, r[26] as Depth);
                        }
                        assert_eq!(ret, v[25] as Depth);
                    }
                    let (b, he) = if h.is_empty() {
                        (0., 0.)
                    } else {
                        (h[0].b, h[0].he)
                    };
                    writeln!(w,"{hill},{},{},{},{},{k},{n},{},{},{lat},{ret},{deep},{closing},{evap},{err},{donor},{d2},{d3},{u2},{mask},{missing},{b},{he}",v[0],v[1],v[2],v[3],v[5],v[8]).unwrap();
                }
            }
        }
    }
}
#[test]
fn matched_splits() {
    let mut w = file("same_hour", LEDGER);
    for split in [50, 100, 150] {
        let mut c = make(true, 914, split, 1);
        c.flows = Some(vec![]);
        for t in 1..=360 {
            let before = c.layers.clone();
            for k in KINDS.into_iter().rev() {
                c.layers.clone_from(&before);
                let h = curves(&c, k);
                let n = if !h.is_empty() { 16 } else { 1 };
                let id = format!("steady,{k},914,{split},{n},1,{t}");
                step(
                    &mut c,
                    k,
                    0.001,
                    n,
                    &h,
                    0.024,
                    0.4,
                    15.,
                    Some((&mut w, &id)),
                );
            }
            // control is last, so only the unchanged state continues.
        }
    }
}
#[test]
fn verify() {
    let mut w = file("checks", "rule,test,actual,expected,tolerance");
    for k in ["head10", "head33", "sec33"] {
        let c = col(true);
        let a = curves(&c, k)[0];
        let water = |psi: f64| a.dz * (a.ts * (a.he / -psi).powf(1. / a.b) - a.wp);
        let x = water(-a.he - 1.);
        let y = water(-a.he - 1. + a.dz);
        let mut check = |label: &str, actual: f64, expected: f64, scale: f64| {
            // Conservative count of operations for inversion, two head evaluations and the face solve.
            let ops = 128. * (a.b + 1.);
            let tol = ops * f64::EPSILON / (1. - ops * f64::EPSILON) * scale;
            writeln!(w, "{k},{label},{actual},{expected},{tol}").unwrap();
            assert!((actual - expected).abs() <= tol);
        };
        check(
            "hydrostatic",
            face(a, a, x, y, 3600.),
            0.,
            2. * a.ul + 3600. * a.k * (1. + a.he) / a.dz,
        );
        // An isopotential through-flow has equal inflow and outflow. For a finite
        // isolated pair the implicit update relaxes, so also test its endpoint flux.
        let delta = face(a, a, x, x, 3600.);
        let endpoint_gradient = 1. + (a.head(x - delta) - a.head(x + delta)) / a.dz;
        check(
            "unit_gradient",
            delta / endpoint_gradient,
            3600. * a.k(x),
            2. * a.ul + 3600. * a.k * (1. + a.he) / a.dz,
        );
        let dt = f64::EPSILON.sqrt() * a.dz / a.k;
        check(
            "initial_unit",
            face(a, a, x, x, dt),
            dt * a.k(x),
            2. * a.ul + dt * a.k * (1. + a.he) / a.dz,
        );
        let up = face(a, a, x, a.ul, 3600.);
        assert!(up < 0. && x - up <= a.ul && a.ul + up >= 0.);
        check(
            "upward_balance",
            (x - up) + (a.ul + up),
            x + a.ul,
            2. * a.ul,
        );
        check("dry", face(a, a, 0., 0., 3600.), 0., a.ul);
        check("full", face(a, a, a.ul, a.ul, 3600.), 0., a.ul);
        check(
            "blocked",
            face(a, Curve { k: 0., ..a }, x, x, 3600.),
            0.,
            a.ul,
        );
        check("wp_suction_kPa", -a.head(0.) * 9.80665, 1500., 1500.);
        check("saturated_K", a.k(a.ul), a.k, a.k);
        writeln!(w, "{k},upward_transfer,{up},,").unwrap();
    }
    let mut w = file(
        "perch",
        "rule,n,barrier,hour,st1,st2,st3,ul1,ul2,ul3,cross23,donor,lat,return,deep,residual,pre2,pre3,pre4,ul4,cross34,upper_debit,blocked_perch",
    );
    for k in ["control", "hourcap", "head33", "head10", "sec33", "chain"] {
        for &n in &[1, 16, 64] {
            for barrier in [false, true] {
                let mut c = make(false, 914, 100, 1);
                // Keep the same covered-plot material. Only layer 3 is impermeable in the paired test.
                if barrier {
                    c.layers[2].frost_k = 0.;
                    c.layers[2].lateral_k = 0.;
                }
                c.flows = Some(vec![]);
                let h = curves(&c, k);
                let mut perched = false;
                for t in 1..=96 {
                    let start = stock(&c);
                    let x = if t <= 48 { 0.002 } else { 0. };
                    c.flows.as_mut().unwrap().clear();
                    vertical(&mut c, k, x, n, &h);
                    c.redistribute_excess(0.048);
                    let pre: Vec<_> = c.layers.iter().map(|l| l.st).collect();
                    let (a, b, tile) = drain(&mut c, k, 0.048, 0.4, 15.);
                    assert_eq!(tile, 0.);
                    let (a, b) = (a as f64, b as f64);
                    let (mut d, mut j, mut cross34, mut upper_debit) = (0., 0, 0., 0.);
                    for f in c.flows.as_ref().unwrap() {
                        match *f {
                            Flow::Down(i, q) if i == c.layers.len() - 1 => d += q,
                            Flow::Down(2, q) => cross34 += q,
                            Flow::Up(3, q) => cross34 -= q,
                            Flow::Lateral(i, q) => {
                                if j == 0 {
                                    j = i + 1;
                                }
                                if i < 2 {
                                    upper_debit += q;
                                }
                            }
                            _ => (),
                        }
                    }
                    let err = start + x as f64 - stock(&c) - a - b - d;
                    let cross: f64 = c
                        .flows
                        .as_ref()
                        .unwrap()
                        .iter()
                        .map(|f| match *f {
                            Flow::Down(1, q) => q,
                            Flow::Up(2, q) => -q,
                            _ => 0.,
                        })
                        .sum();
                    let l = &c.layers;
                    if barrier && !h.is_empty() {
                        assert_eq!(cross, 0.);
                    }
                    let supported = upper_debit > 0.
                        && pre[3] < l[3].ul as Depth
                        && ((j == 1 && pre[1] >= l[1].ul as Depth)
                            || (j == 2 && pre[2] >= l[2].ul as Depth));
                    if barrier {
                        assert_eq!(cross34, 0.);
                    }
                    if supported {
                        perched = true;
                    }
                    assert_eq!(d, 0.);
                    writeln!(
                        w,
                        "{k},{n},{barrier},{t},{},{},{},{},{},{},{cross},{j},{a},{b},{d},{err},{},{},{},{},{cross34},{upper_debit},{}",
                        l[0].st, l[1].st, l[2].st, l[0].ul, l[1].ul, l[2].ul, pre[1] as f64,pre[2] as f64,pre[3] as f64,l[3].ul as f64,supported as usize
                    )
                    .unwrap();
                }
                if barrier {
                    assert_eq!(perched, k != "chain");
                }
            }
        }
    }
}

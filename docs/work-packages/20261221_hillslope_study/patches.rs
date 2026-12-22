// Additional impermeable cascade and soil/cover factorial. One metre width.
fn material(slope: f32, kind: u8, length: f32) -> Surface {
    let rough = if kind == b'R' { 0.04 } else { 0.001 };
    let cover = if kind == b'V' { 0.999 } else { 0. };
    Surface {
        canopy_height_m: if kind == b'V' { 0.82816315 } else { 0. },
        initial_roughness_m: rough,
        interrill_cover: cover,
        max_height_m: 6.,
        max_live_friction: 17.,
        rill_cover: cover,
        rill_spacing_m: 1.,
        rill_width_m: 0.15,
        roughness_m: rough,
        length_m: length,
        slope,
    }
}

fn case4(out: &mut impl Write, n: usize, c: f64) {
    let rate = [0.00108, 0.000638, 0.0008];
    let plane = [0.02, 0.015, 0.01].map(|s| Plane {
        length: 8.,
        alpha: alpha(&material(s, b'B', 8.)),
        percolation: 0.,
        ks: 0.,
        depression: 0.,
        suction: 0.,
    });
    let alphas = plane.map(|p| f64::from(p.alpha));
    let base = alphas.map(|a| a.powf(2. / 3.));
    let maximum = (0..3).map(|i| base[i] * rate[i] * 10.).fold(0., f64::max);
    let cap = c * 8. / n as f64 / (1.5 * base[0] * maximum.sqrt());
    let sub = (0.25 / cap).ceil() as usize;
    let dt = 0.25 / sub as f64;
    let mut cells = plane.map(|_| Wave::new(n));
    let mut work = plane.map(|_| Workspace::new(vec![0.; n]));
    let mut released = 0.;
    for k in 1..=2400 {
        let mut bin = 0.;
        for _ in 0..sub {
            let mut moving = 0.;
            for i in 0..3 {
                let supply = if k <= 40 { rate[i] * dt } else { 0. };
                let b = cells[i].advance_observed(
                    plane[i],
                    dt,
                    supply,
                    k > 40,
                    &mut work[i],
                    |_, _, s, _, _, _| assert_eq!(s, dt),
                );
                cells[i].accept(moving, 8.);
                moving = b.runoff * 8.;
            }
            bin += moving;
        }
        released += bin;
        let stock = cells.iter().map(|w| w.mean().mobile_m * 8.).sum::<f64>();
        let volume = 8. * rate.iter().sum::<f64>() * k.min(40) as f64 * 0.25;
        let error = (volume - stock - released).abs() / volume;
        assert!(error <= 1e-7);
        writeln!(
            out,
            "{n},{c},{},{},{},{},{},{},{error}",
            alphas[0],
            alphas[1],
            alphas[2],
            k as f64 * 0.25,
            bin,
            stock
        )
        .unwrap();
    }
}

fn patch(
    out: &mut impl Write,
    n: usize,
    grade: f32,
    shape: &str,
    order: &str,
    soil: &str,
    forcing: &str,
) {
    let slope = match shape {
        "uniform" => [1.; 3],
        "gentler" => [1.5, 1., 0.5],
        _ => [0.5, 1., 1.5],
    }
    .map(|g| grade * g);
    let (runon, rain, duration) = match forcing {
        "15L" => (15. / 60000., 0., 12),
        "45L" => (45. / 60000., 0., 12),
        "23mm" => (0., 23. / 3600000., 60),
        _ => (0., 92. / 3600000., 60),
    };
    let mut room = [0.; 3];
    let plane = [0, 1, 2].map(|i| {
        let cover = material(slope[i], order.as_bytes()[i], 4.);
        let (ks, suction, depression, space) = match soil {
            "dry" => (
                0.000009300001693191007,
                0.018754668533802032,
                0.011220201849937439,
                0.1,
            ),
            "limited" => (
                0.000009300001693191007,
                0.018754668533802032,
                0.011220201849937439,
                0.005,
            ),
            "sink" => (0.005, 0., 0., 3.),
            "break" if i == 1 => (0.005, 0., 0., 3.),
            _ => (0., 0., 0., 0.),
        };
        room[i] = space;
        Plane {
            length: 4.,
            alpha: alpha(&cover),
            ks,
            percolation: 0.,
            suction,
            depression,
        }
    });
    let mut wave = plane.map(|_| Wave::new(n));
    let mut work = room.map(|r| Workspace::new(vec![r; n]));
    let dx = 4. / n as f64;
    let supply = runon + 12. * rain;
    let speed = plane
        .iter()
        .map(|p| 1.5 * (supply * f64::from(p.alpha).powi(2)).cbrt())
        .fold(0., f64::max);
    let count = (60. * speed / (0.75 * dx)).ceil() as usize;
    let dt = 60. / count as f64;
    let mut entries = [0.; 3];
    let mut routed = [0.; 3];
    let mut height = [0_f64; 3];
    let mut re = 0.;
    let mut capture = 0.;
    let mut outlet = 0.;
    let mut worst = 0_f64;
    let mut centroid = 0.;
    let mut peak = 0.;
    let mut peak_bin = 0;
    let mut first = 0;
    let mut retained = 0.;
    let mut mobile = 0.;
    for k in 1..=duration + 20 {
        let mut bin = 0.;
        for _ in 0..count {
            let mut incoming = if k <= duration { runon * dt } else { 0. };
            for i in 0..3 {
                let water = if k <= duration { rain * dt } else { 0. };
                let b = wave[i].advance_observed(
                    plane[i],
                    dt,
                    water,
                    water == 0.,
                    &mut work[i],
                    |_, _, s, strips, _, _| {
                        assert_eq!(s, dt);
                        for strip in strips {
                            assert!(strip.mobile >= strip.out && strip.out >= 0.);
                            height[i] = height[i].max(strip.mobile);
                        }
                    },
                );
                wave[i].accept(incoming, 4.);
                entries[i] += 4. * b.entry;
                capture += 4. * b.capture;
                re += 4. * b.reinfiltration;
                incoming = b.runoff * 4.;
                routed[i] += incoming;
            }
            bin += incoming;
        }
        if bin > 0. && first == 0 {
            first = k;
        }
        if bin > peak {
            peak = bin;
            peak_bin = k;
        }
        outlet += bin;
        centroid += bin * (k as f64 - 0.5);
        let volume = supply * 60. * k.min(duration) as f64;
        retained = 0.;
        mobile = 0.;
        for i in 0..3 {
            let state = wave[i].mean();
            retained += 4. * state.retained_m;
            mobile += 4. * state.mobile_m;
            let used = dx * work[i].room.iter().map(|r| room[i] - r).sum::<f64>();
            assert!(
                work[i].room.iter().all(|&r| r >= 0.) && (used - entries[i]).abs() <= 1e-7 * volume
            );
        }
        let error =
            (volume - outlet - retained - mobile - entries.iter().sum::<f64>()).abs() / volume;
        worst = worst.max(error);
        assert!(worst <= 1e-7);
    }
    if soil == "sink" {
        assert_eq!(outlet, 0.);
    }
    if soil == "break" {
        assert_eq!(routed[1], 0.);
    }
    let mut gravity = f64::INFINITY;
    let mut inertia = f64::INFINITY;
    for i in 0..3 {
        if height[i] > 0. {
            let scale = 4. * f64::from(slope[i]) / height[i];
            gravity = gravity.min(scale);
            inertia = inertia.min(scale * 9.807 / f64::from(plane[i].alpha).powi(2));
        }
    }
    let available = |x: f64| {
        if x.is_finite() {
            x.to_string()
        } else {
            String::new()
        }
    };
    write!(out,"{n},{grade},{shape},{order},{soil},{forcing},{dt},{first},{peak_bin},{},{},{},{outlet},{retained},{mobile},{re},{capture},{worst},{},{}",peak*1000.,available(centroid/outlet),supply*60.*duration as f64,available(gravity),available(inertia)).unwrap();
    for a in [entries, routed, height, plane.map(|p| f64::from(p.alpha))] {
        for v in a {
            write!(out, ",{v}").unwrap();
        }
    }
    writeln!(out).unwrap();
}

fn matrix() {
    let mut table = output(
        "patches.csv",
        "n,grade,profile,order,soil,supply,dt_s,first_min,peak_min,peak_L_min,centroid_min,in_m3,out_m3,stored_m3,mobile_m3,reentered_m3,captured_m3,error,SL_h,SL_hFr2,entry1,entry2,entry3,out1,out2,out3,h1,h2,h3,alpha1,alpha2,alpha3",
    );
    let mut cases = output("case4.csv", "n,c,a1,a2,a3,end_s,bin_m2,stock_m2,error");
    let mut jobs = vec![];
    for n in [4, 8, 16] {
        for grade in [0.035, 0.14] {
            for shape in ["uniform", "gentler", "steeper"] {
                for order in ["BBB", "RRR", "VVV", "BRV", "VRB"] {
                    jobs.push(std::thread::spawn(move || {
                        let mut bytes = vec![];
                        for soil in ["sealed", "dry", "limited", "sink", "break"] {
                            for supply in ["15L", "45L", "23mm", "92mm"] {
                                patch(&mut bytes, n, grade, shape, order, soil, supply);
                            }
                        }
                        bytes
                    }));
                }
            }
        }
    }
    for n in [20, 40, 80, 160, 320, 640] {
        for c in [0.75, 0.375] {
            case4(&mut cases, n, c);
        }
    }
    for job in jobs {
        table.write_all(&job.join().unwrap()).unwrap();
    }
}

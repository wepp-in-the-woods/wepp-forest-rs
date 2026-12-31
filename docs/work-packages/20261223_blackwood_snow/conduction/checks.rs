// Independent scalar checks of the manual solver.
fn close(a: f64, b: f64) {
    assert!(
        (a - b).abs() <= 256. * f64::EPSILON * (1. + a.abs() + b.abs()),
        "{a} vs {b}"
    );
}

#[test]
fn slab_means() {
    // Direct eigenfunction sum on both sides of the floating point switch.
    let split = -1. / f64::EPSILON.ln();
    for fo in [
        1e-5,
        0.001,
        split.next_down(),
        split,
        split.next_up(),
        0.2,
        1.,
        10.,
        100.,
    ] {
        let sum = (0..4096)
            .rev()
            .map(|i| {
                let lambda = (i as f64 + 0.5) * PI;
                2. * (-lambda * lambda * fo).exp() / (lambda * lambda)
            })
            .sum::<f64>();
        close(log_retention(fo), sum.ln());
    }
    assert!(log_retention(10000.).is_finite());
}

fn example(q: f64) -> Forcing {
    Forcing {
        air: -4.,
        dry: q,
        slope: 0.0002,
        rain_heat: 0.,
    }
}

#[test]
fn integrate_surface_balance() {
    // Independently advance fixed-mass heat and surface surplus with RK4.
    // The switching instant follows from flux balance at each evaluation.
    let pack = Inventory {
        ice: 0.3,
        depth: 1.,
        liquid: 0.,
    };
    let g = conductance(pack.ice as f64, pack.depth as f64);
    let c = CP_OVER_L * pack.ice as f64;
    let init = -3.;
    let limit = -g * init;
    for q in [
        -0.001,
        0.,
        limit * 0.5,
        limit * 0.98,
        limit.next_down(),
        limit,
        limit.next_up(),
        0.002,
    ] {
        let z = surface(pack, init, 1., 0., 0., example(q));
        let derivative = |t: f64| {
            let skin = ((q + g * t) / (g + example(q).slope)).min(0.);
            let conduction = g * (skin - t);
            (conduction / c, q - example(q).slope * skin - conduction)
        };
        let mut t = init;
        let mut latent = 0.;
        let steps = 1 << 15;
        let dt = 1. / steps as f64;
        for _ in 0..steps {
            let (a, r) = derivative(t);
            let (b, s) = derivative(t + dt * a / 2.);
            let (d, u) = derivative(t + dt * b / 2.);
            let (e, v) = derivative(t + dt * d);
            t += dt * (a + 2. * b + 2. * d + e) / 6.;
            latent += dt * (r + 2. * s + 2. * u + v) / 6.;
        }
        // Crossing a kink once gives O(dt²) integral error.
        assert!((t - z.phase.temp).abs() <= dt * dt * (1. + init.abs()));
        assert!((latent - z.phase.melt * (1. - CP_OVER_L * t)).abs() <= dt * dt * (c + q.abs()));
        if q > limit {
            assert!(z.phase.melt > 0. && z.phase.temp < 0.);
        }
        if q == limit * 0.98 {
            assert!(z.ripe > 0. && z.ripe < 1.);
        }
        if q <= limit * 0.5 {
            assert_eq!(z.phase.melt, 0.);
        }
    }
}

#[test]
fn wet_and_dry_closure() {
    for ice in [0., 0.0001, 0.2, 1.] {
        let p = Inventory {
            ice,
            depth: ice * 3.,
            liquid: 0.,
        };
        for snow in [0., 0.01] {
            for rain in [0., 0.001, 0.02] {
                for q in [-0.003, 0., 0.0001, 0.01, 1.2] {
                    let temp = if ice > 0. { -4. } else { 0. };
                    let met = Forcing {
                        rain_heat: rain as f64 * 0.04,
                        ..example(q)
                    };
                    let f = surface(p, temp, 1., snow, rain, met);
                    for x in [f, f.equilibrate()] {
                        let a = x.phase;
                        let incoming = (p.ice as f64 * temp + snow as f64 * met.air) * CP_OVER_L
                            + rain as f64
                            + met.rain_heat;
                        close(
                            incoming + x.contact - a.excess,
                            a.liquid + a.ice * CP_OVER_L * a.temp,
                        );
                        close(
                            (ice as f64) + (snow as f64) + (rain as f64),
                            a.ice + a.liquid,
                        );
                        assert!(a.ice >= 0. && a.liquid >= 0. && a.temp <= 0.);
                        if a.ice == 0. {
                            assert_eq!(a.temp, 0.);
                        }
                    }
                    let e = f.equilibrate().phase;
                    assert!(e.liquid == 0. || e.temp == 0.);
                }
            }
        }
    }
}

#[test]
fn exhaustion_and_bare_rain() {
    let p = Inventory {
        ice: 0.1,
        depth: 0.2,
        liquid: 0.,
    };
    let i = p.ice as f64;
    for q in [i.next_down(), i, i.next_up(), 2. * i] {
        let x = surface(p, 0., 1., 0., 0., example(q));
        close(x.phase.melt, q.min(i));
        close(x.phase.unused, (q - i).max(0.));
    }
    let x = surface(Inventory::default(), 0., 1., 0., 0.02, example(-0.1));
    assert_eq!(x.phase.ice, 0.);
    close(x.phase.liquid, 0.02 as Depth as f64);
}

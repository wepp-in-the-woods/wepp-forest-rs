macro_rules! checks {
    ($name:ident, $float:ty) => {
        mod $name {
            type Depth = $float;
            const MAX_SNOW_DENSITY: Depth = 522.;
            include!("settling.rs");
            include!("thermal.rs");
            include!("../storage/store.rs");

            fn close(a: Depth, b: Depth) {
                assert!(
                    (a - b).abs() <= 12. * Depth::EPSILON * a.abs().max(b.abs()),
                    "{a} vs {b}"
                );
            }

            #[test]
            fn exact_under_splitting() {
                for limit in [300., 500.] {
                    for rho in [
                        100., 249., 250., 251., 299., 300., 301., 499., 500., 501., 522.,
                    ] {
                        let full = rho * settlement_ratio(rho, limit, 1.);
                        let part = rho * settlement_ratio(rho, limit, 0.25);
                        close(full, part * settlement_ratio(part, limit, 0.75));
                        assert!(full >= rho && full <= rho.max(limit));
                        let after_tau = rho * settlement_ratio(rho, limit, 200.);
                        close(
                            after_tau,
                            rho + (limit - rho).max(0.) * (1. - 1. / std::f64::consts::E as Depth),
                        );
                    }
                }
            }

            #[test]
            fn palisades() {
                for limit in [300., 500.] {
                    let mut drop = [0.; 2];
                    for (j, (rho, d)) in [(250.0002147, 5.464899957), (249.9999237, 5.464902401)]
                        .into_iter()
                        .enumerate()
                    {
                        let b = Inventory {
                            ice: d * rho / 1000. - 0.030284,
                            liquid: 0.030284,
                            depth: d,
                        };
                        let x = b.advance(0., 0., 0., 0., settlement_ratio(rho, limit, 1.), 0.01);
                        close(x.pack.ice, b.ice);
                        close(x.pack.liquid + x.released, b.liquid);
                        assert_eq!(x.melted + x.rain_out + x.cap_extra, 0.);
                        assert!(x.pack.liquid <= x.capacity);
                        drop[j] = (d - x.pack.depth) / d;
                    }
                    // Allow rounding of fractional shortening and the measured
                    // opening density gap, scaled by the hourly relaxation.
                    let tol = 8. * Depth::EPSILON + 500. * 0.0003 / 249_f64.powi(2) as Depth / 200.;
                    assert!((drop[0] - drop[1]).abs() <= tol);
                }
            }

            #[test]
            fn thermal_crossing_and_mixing() {
                let tau = ICE_J_KG_K * WATER_KG_M3 * 0.01 * 0.1 / (2. * K_W_M_K * SECONDS_H);
                let a = exposure(-5., 5., 0.01, 0.1, 1.);
                assert_eq!(a.end_c, 0.);
                assert!((a.warm_h - (1. - tau * 2_f64.ln())).abs() < 8. * f64::EPSILON);
                let b = exposure(-5., 5., 0.01, 0.1, 0.5);
                let c = exposure(b.end_c, 5., 0.01, 0.1, 0.5);
                assert!((a.warm_h - b.warm_h - c.warm_h).abs() < 8. * f64::EPSILON);
                assert_eq!(a.mix(0., 0., -4.), 0.);
                assert_eq!(a.mix(0., 1., -4.), -4.);
                assert_eq!(a.mix(1., 1., -4.), -2.);
                assert_eq!(exposure(0., 5., 0., 0., 1.).warm_h, 0.);
                for t in [-1., 0., 1.] {
                    let tr = exposure(-3., t, 1., 4., 1.);
                    assert!(tr.end_c < 0. && tr.end_c >= -3.);
                    assert_eq!(tr.warm_h, 0.);
                }
            }

            #[test]
            fn zero_degree_boundary() {
                // Document the remaining discontinuity at a ripe start.
                for t in [-f64::EPSILON, 0., f64::EPSILON] {
                    let x = exposure(0., t, 0.5, 2., 1.);
                    assert_eq!(x.warm_h, if t > 0. { 1. } else { 0. });
                    close(
                        x.ratio(250.),
                        settlement_ratio(250., if t > 0. { 500. } else { 300. }, 1.),
                    );
                }
            }
        }
    };
}
checks!(distributed, f64);
checks!(standard, f32);

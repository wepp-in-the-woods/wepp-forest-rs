// Standalone verification of the exact scratch kernel and its water interface.
macro_rules! check_mode {
    ($name:ident, $float:ty) => {
        mod $name {
            type Depth = $float;
            const MAX_SNOW_DENSITY: Depth = 522.;
            include!("../storage/store.rs");
            include!("../compaction/settling.rs");
            include!("../compaction/thermal.rs");
            include!("creep.rs");

            fn close(x: f64, y: f64) {
                assert!(
                    (x - y).abs() <= 16. * Depth::EPSILON as f64 * x.abs().max(y.abs()),
                    "{x} and {y}"
                );
            }

            #[test]
            fn independent_depth_integration() {
                // Integrate dD/dt directly at fixed stress, temperature and
                // liquid fraction with fourth-order Runge-Kutta. Compare the
                // analytic result with the scale of the numerical error.
                for rho in [100., 250., 350., 500.] {
                    for temp in [-15., -1., 0.] {
                        let stress = 2500.;
                        let mass = 2. * stress / G_M_S2;
                        let h0 = mass / rho;
                        let rate = |d: f64| {
                            let r = mass / d;
                            let eta = 7.62237e6 * r / 250. * (0.023 * r - 0.1 * temp).exp() / 1.3;
                            -d * stress / eta
                        };
                        let integrate = |n: usize| {
                            let dt = 3600. / n as f64;
                            let mut d = h0;
                            for _ in 0..n {
                                let a = rate(d);
                                let b = rate(d + dt * a / 2.);
                                let c = rate(d + dt * b / 2.);
                                let e = rate(d + dt * c);
                                d += dt * (a + 2. * b + 2. * c + e) / 6.;
                            }
                            d
                        };
                        let exact = h0 / creep_ratio(rho, stress, temp, 0.005, 3600.);
                        let (coarse, fine) = (integrate(128), integrate(256));
                        assert!(
                            (fine - exact).abs()
                                <= (coarse - fine).abs() + 256. * f64::EPSILON * h0
                        );
                    }
                }
            }

            #[test]
            fn frozen_step_is_exact_under_splitting() {
                for rho in [100., 249., 250., 251., 350., 500.] {
                    for temp in [-15., -2., 0.] {
                        let advance = |r: f64, dt| r * creep_ratio(r, 2500., temp, 0.005, dt);
                        let first = advance(rho, 900.);
                        let whole = advance(rho, 3600.);
                        close(advance(first, 2700.), whole);
                        assert!(whole > first && first > rho);
                        close(advance(rho, 0.), rho);
                        close(creep_ratio(rho, 0., temp, 0., 3600.), 1.);
                    }
                }
            }

            #[test]
            fn rate_response_and_continuity() {
                let change =
                    |rho, t, stress, water| rho * (creep_ratio(rho, stress, t, water, 3600.) - 1.);
                let base = change(250., -1., 2000., 0.);
                assert!(change(250., 0., 2000., 0.) > base);
                assert!(change(250., -1., 2001., 0.) > base);
                assert!(change(250., -1., 2000., 0.005) > base);
                for v in [100_f64, 250., 300., 350., 500.] {
                    let r = creep_ratio(v, 2000., 0., 0., 3600.);
                    for rho in [v.next_down(), v, v.next_up()] {
                        for t in [-f64::EPSILON, 0., f64::EPSILON] {
                            close(creep_ratio(rho, 2000., t, 0., 3600.), r);
                        }
                    }
                }
                let idle = Inventory::default();
                assert_eq!(loading(idle, 0.), 1.);
                // At a ripe start the old time-at-zero switch jumps, but creep
                // has no air branch. Temperature still advances continuously.
                let mut old = vec![];
                for air in [-f64::EPSILON, 0., f64::EPSILON] {
                    let t = exposure(0., air, 0.5, 2., 1.);
                    old.push(t.ratio(250.));
                    close(t.mix(0.5, 0., air), t.end_c);
                    close(
                        creep_ratio(250., 2000., t.end_c, 0., 3600.),
                        creep_ratio(250., 2000., 0., 0., 3600.),
                    );
                }
                assert!(old[2] > old[1]);
            }

            #[test]
            fn palisades_and_pore_release() {
                for (rho, depth) in [(250.0002147, 5.464899957), (249.9999237, 5.464902401)] {
                    let mass = rho * depth / 1000.;
                    let water = (depth - mass / 0.917) * 0.01 / (1. - 0.01 / 0.917);
                    let pack = Inventory {
                        ice: mass - water,
                        liquid: water,
                        depth,
                    };
                    let ratio = loading(pack, -2.);
                    let a = pack.advance(0., 0., 0., 0., ratio, 0.01);
                    close(a.pack.ice as f64, pack.ice as f64);
                    assert!(a.pack.depth < depth && a.released > 0.);
                    close((a.pack.liquid + a.released) as f64, water as f64);
                    assert_eq!(a.capacity, a.pack.liquid);
                    assert_eq!(a.cap_extra + a.melted + a.rain_out, 0.);
                    let b = pack.advance(0., 0., 0.001, 2., ratio, 0.01);
                    close(b.released as f64, (mass + 0.001) as f64);
                    assert_eq!(b.pack.depth + b.pack.liquid + b.pack.ice, 0.);
                }
            }
        }
    };
}
check_mode!(standard, f32);
check_mode!(distributed, f64);

// Run with rustc --test checks.rs. Exercise the actual scratch transition.
macro_rules! cases {
    ($name:ident, $real:ty) => {
        mod $name {
            type Depth = $real;
            const MAX_SNOW_DENSITY: Depth = 522.;
            include!("store.rs");

            fn at(rho: Depth) -> Inventory {
                Inventory {
                    ice: rho / 1000.,
                    liquid: 0.,
                    depth: 1.,
                }
            }
            fn near(a: Depth, b: Depth) {
                assert!(
                    (a - b).abs() <= 12. * Depth::EPSILON * a.abs().max(b.abs()),
                    "{a} vs {b}"
                );
            }

            #[test]
            fn bare_and_new() {
                let x = Inventory::default().advance(0., 0., 0.01, 1., 1., 0.01);
                assert_eq!(x.released, 0.01);
                let y = x.pack.advance(0.1, 1., 0.01, 1., 1., 0.01);
                assert_eq!(y.melted, 0.);
                near(y.pack.liquid, 0.01 * (1. - 100. / 917.));
                near(y.released + y.pack.liquid, 0.01);
                assert_eq!(y.released, y.rain_out);
            }

            #[test]
            fn depletion_and_zero() {
                let mut b = at(300.);
                b.liquid = 0.003;
                let f = b.advance(0., 0., 0.001, 1., 1., 0.01);
                near(f.released, 0.304);
                near(f.rain_out, 0.001);
                assert_eq!(f.pack.ice + f.pack.depth + f.pack.liquid, 0.);
                let g = b.advance(0., 0., 0.001, 0.01, 1., 0.);
                near(g.released, 0.014);
                assert_eq!(g.capacity, 0.);
            }

            #[test]
            fn saturation_and_contraction() {
                let b = at(200.);
                let cap = b.advance(0., 0., 0., 0., 1., 0.01).capacity;
                for p in [cap.next_down(), cap, cap.next_up()] {
                    let f = b.advance(0., 0., p, 0., 1., 0.01);
                    assert_eq!(f.released, (p - cap).max(0.));
                    let g = f.pack.advance(0., 0., 0., 0., 1.01, 0.01);
                    assert!(g.released > 0.);
                    near(g.pack.liquid + g.released, f.pack.liquid);
                    near(g.pack.liquid, 0.01 * (1. / 1.01 - 200. / 917.));
                }
            }

            #[test]
            fn density_brackets() {
                for rho in [249., 250., 251., 349., 350., 351., 521., 522., 523.] {
                    // Even an over-dense opening cannot lose ice to the bulk cap.
                    let f = at(rho).advance(0., 0., 0.02, 0., 1., 0.01);
                    let held = (0.01 * (1. - rho / 917.)).min(((522. - rho) / 1000.).max(0.));
                    near(f.released, 0.02 - held);
                    near(f.pack.ice, rho / 1000.);
                    assert_eq!(f.cap_extra > 0., rho >= 521.);
                    if rho >= 522. {
                        assert_eq!(f.pack.liquid, 0.);
                    }
                }
            }
        }
    };
}
cases!(standard, f32);
cases!(distributed, f64);

// Exercise the exact scratch operator and its storage boundary at both precisions.
#![allow(dead_code)]
macro_rules! suite {
    ($module:ident,$kind:ty) => {
        mod $module {
            type Depth = $kind;
            const MAX_SNOW_DENSITY: Depth = 522.;
            const WATER_KG_M3: f64 = 1000.;
            const SECONDS_H: f64 = 3600.;
            include!("../storage/store.rs");
            include!("../load/creep.rs");
            include!("surface.rs");

            fn close(a: f64, b: f64) {
                assert!(
                    (a - b).abs() <= 32. * Depth::EPSILON as f64 * a.abs().max(b.abs()),
                    "{a} vs {b}"
                );
            }

            #[test]
            fn initially_bare_and_single_parcel() {
                for burial in [false, true] {
                    let empty =
                        Partition::default().settle(Inventory::default(), -5., 0.02, 0.2, burial);
                    assert_eq!(empty.ratio, 1.);
                    assert_eq!(empty.next.mass, 0.);
                    let pack = Inventory {
                        ice: 0.02,
                        depth: 0.2,
                        liquid: 0.,
                    };
                    for f in [0., 1.] {
                        let k = Partition { mass: f, volume: f }.settle(pack, -5., 0., 0., burial);
                        close(k.ratio as f64, loading(pack, -5.) as f64);
                        close(k.next.volume, k.next.mass);
                    }
                }
            }

            #[test]
            fn against_two_analytic_volumes() {
                // Equal masses with a low density surface. Compare in the
                // independent exp(b*rho) coordinate before and after remapping.
                let pack = Inventory {
                    ice: 0.5,
                    depth: 3.,
                    liquid: 0.,
                };
                let start = Partition {
                    mass: 0.5,
                    volume: 1. / 6.,
                };
                let height = |d: f64, stress: f64| {
                    let v = (0.023 * d).exp()
                        + 0.023 * 250. * stress * 3600. * (-0.6f64).exp() / 7622370.;
                    250. * 0.023 / v.ln()
                };
                let hb = height(500., 375. * 9.80665);
                let ht = height(100., 125. * 9.80665);
                for burial in [false, true] {
                    let k = start.settle(pack, -6., 0.125, 1.25, burial);
                    let keep = (ht / 2.5) * if burial { 2. / 3. } else { 1. };
                    close(3. / k.ratio as f64, hb + ht);
                    close(625. * (1. - k.next.mass), 125. + 250. * keep);
                    close((hb + ht + 1.25) * (1. - k.next.volume), 1.25 + ht * keep);
                    let flux = pack.advance(0.125, 1.25, 0., 0.25, k.ratio, 0.);
                    close(flux.pack.depth as f64, (hb + ht + 1.25) * 0.6);
                    close(flux.pack.ice as f64, 0.375);
                    close(flux.released as f64, 0.25);
                }
            }

            #[test]
            fn fresh_volume_and_exhaustion() {
                let pack = Inventory {
                    ice: 0.125,
                    depth: 0.5,
                    liquid: 0.,
                };
                let init = Partition {
                    mass: 0.5,
                    volume: 0.25,
                };
                for burial in [false, true] {
                    for fresh in [0., Depth::EPSILON, 0.03125] {
                        let k = init.settle(pack, 0., fresh, fresh * 10., burial);
                        assert!((0.0..=1.0).contains(&k.next.mass));
                        assert!((0.0..=1.0).contains(&k.next.volume));
                        for potential in [pack.ice.next_down(), pack.ice, pack.ice.next_up()] {
                            let f = pack.advance(fresh, fresh * 10., 0., potential, k.ratio, 0.);
                            assert_eq!(f.pack.ice, (pack.ice - potential).max(0.) + fresh);
                            assert_eq!(f.pack.depth > 0., f.pack.ice > 0.);
                            assert_eq!(f.released, potential.min(pack.ice));
                        }
                    }
                }
            }
        }
    };
}
suite!(distributed, f64);
suite!(standard, f32);

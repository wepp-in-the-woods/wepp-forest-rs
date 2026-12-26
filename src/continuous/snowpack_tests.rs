//! The reference cases in 20261226_hourly_snowpack/controls.md run at both
//! water precisions. Atmospheric heat is in m of melt equivalent per hour.
use super::super::phase::snow_fraction;
use super::*;

const GEOMETRY: Geometry = Geometry {
    fresh_kg_m3: 100.,
    compaction_rate_multiplier: 1.,
};

fn weather(q: f64) -> Hour {
    Hour {
        snow_m: 0.,
        rain_m: 0.,
        air_c: 0.,
        rain_heat_m: 0.,
        atmosphere: Atmosphere {
            at_freezing: q,
            loss_per_k: 0.0001,
        },
    }
}

fn close(a: f64, b: f64, scale: f64) {
    assert!(
        (a - b).abs() <= 32. * f64::from(Depth::EPSILON) * scale,
        "{a} != {b} on {scale}"
    );
}

fn advance(pack: &mut Column, input: Hour, config: Geometry) -> Release {
    let start = *pack;
    let r = pack.step(input, config);
    let snow = f64::from(input.snow_m);
    let rain = f64::from(input.rain_m);
    let ice = f64::from(pack.swe_m());
    let out = f64::from(r.water_m);
    let mass = f64::from(start.swe_m()) + snow + rain;
    close(ice + out, mass, mass);
    close(ice, mass - rain + r.refreeze_m - r.melt_m, mass);
    close(out, rain + r.melt_m - r.refreeze_m, mass);
    let incoming = rain + input.rain_heat_m + 2.1 / 333.4 * snow * input.air_c.min(0.);
    close(
        out - pack.cold_content_m() + r.exported_heat_m,
        incoming - start.cold_content_m() + r.atmospheric_heat_m,
        mass + incoming.abs() + input.atmosphere.at_freezing.abs(),
    );
    assert!(r.rain_m <= r.water_m && r.rain_m <= input.rain_m);
    assert!(ice >= 0. && out >= 0. && pack.temperature_c() <= 0.);
    assert!(pack.temperature_c() == 0. || (out == 0. && ice > 0.));
    assert_eq!(ice > 0., pack.depth_m() > 0.);
    assert!(pack.density_kg_m3() <= ICE_KG_M3 * (1. + 2. * f64::from(Depth::EPSILON)));
    r
}

#[test]
fn partition_precedes_mixing_and_bare_rain_bypasses_snow() {
    let mut pack = Column::default();
    let r = advance(
        &mut pack,
        Hour {
            rain_m: 0.01,
            rain_heat_m: 0.0002,
            ..weather(-0.004)
        },
        GEOMETRY,
    );
    assert_eq!(
        (r.water_m, r.rain_m, r.atmospheric_heat_m, r.exported_heat_m),
        (0.01, 0.01, 0., 0.0002)
    );
    // Saturated air at the unshifted hourly H–P midpoint.
    let t = 0.44120271565111935;
    for (offset, expected_mm) in [(-1., 8.88884148173432), (0., 5.), (1., 1.1111585182656802)] {
        let snow_m = 0.01 * snow_fraction(t, t, offset).unwrap() as Depth;
        let mut pack = Column::default();
        let r = advance(
            &mut pack,
            Hour {
                snow_m,
                rain_m: 0.01 - snow_m,
                air_c: t,
                ..weather(0.)
            },
            GEOMETRY,
        );
        assert!((pack.swe_m() as f64 * 1000. - expected_mm).abs() < 0.00001);
        assert_eq!(r.rain_m, 0.01 - snow_m);
    }
}

#[test]
fn absorbed_shortwave_and_linear_emission_have_physical_units() {
    let black = 5.670374419e-8 * 273.15_f64.powi(4);
    for (albedo, expected) in [
        (0., 300.),
        (0.50, 150.),
        (0.65, 105.),
        (0.84, 48.),
        (1., 0.),
    ] {
        let atmosphere = Atmosphere::from_fluxes(300., albedo, black, 0., 0.);
        let mut pack = Column::initial(1.);
        let r = advance(
            &mut pack,
            Hour {
                atmosphere,
                ..weather(0.)
            },
            GEOMETRY,
        );
        close(r.melt_m, expected * 3600. / 333_400_000., 0.004);
        let night = Atmosphere::from_fluxes(0., albedo, black - 40., 10., 2.);
        close(night.at_freezing * W_PER_M_H, -30., 40.);
        close(night.loss_per_k * W_PER_M_H, 4. * black / 273.15 + 2., 7.);
    }
}

#[test]
fn density_and_compaction_change_only_geometry() {
    for (rho, expected) in [(60., 1. / 6.), (100., 0.1), (110., 1. / 11.)] {
        let mut pack = Column::default();
        advance(
            &mut pack,
            Hour {
                snow_m: 0.01,
                ..weather(0.)
            },
            Geometry {
                fresh_kg_m3: rho,
                ..GEOMETRY
            },
        );
        close(pack.depth_m() as f64, expected, expected);
        assert_eq!(pack.swe_m(), 0.01);
    }
    for (rate, depth) in [
        (0.5, 0.9976362419334117),
        (1., 0.9953089380516938),
        (2., 0.9907598528386506),
    ] {
        let mut pack = Column {
            ice_m: 0.2,
            depth_m: 1.,
            temperature_c: -2.,
        };
        let r = advance(
            &mut pack,
            weather(-0.0002),
            Geometry {
                compaction_rate_multiplier: rate,
                ..GEOMETRY
            },
        );
        close(pack.depth_m() as f64, depth, 1.);
        assert_eq!((pack.swe_m(), r.water_m), (0.2, 0.));
        close(pack.temperature_c(), -2., 2.);
    }
}

#[test]
fn cold_fresh_snow_absorbs_rain_before_drainage() {
    let mut pack = Column::default();
    let cold = Hour {
        snow_m: 0.1,
        rain_m: 0.001,
        air_c: -6.,
        ..weather(0.)
    };
    let r = advance(&mut pack, cold, GEOMETRY);
    assert_eq!(r.water_m, 0.);
    close(r.refreeze_m, 0.001, 0.001);
    let mass = 0.101;
    let capacity = mass * 2.1 / 333.4;
    let initial = (0.001 - 0.1 * 6. * 2.1 / 333.4) / capacity;
    close(
        pack.temperature_c(),
        initial * (-0.0001_f64 / capacity).exp(),
        6.,
    );
    let opening = pack.cold_content_m();
    let r = advance(
        &mut pack,
        Hour {
            rain_m: 0.02,
            ..weather(0.)
        },
        GEOMETRY,
    );
    close(r.refreeze_m, opening, opening);
    close(r.water_m as f64, 0.02 - opening, 0.02);
    assert_eq!(pack.temperature_c(), 0.);
}

#[test]
fn warming_uses_only_time_after_the_crossing_for_melt() {
    let mut start = Column::initial(1.);
    start.temperature_c = -3.;
    let k = weather(0.).atmosphere.loss_per_k;
    let tau = 2.1 / 333.4 * start.swe_m() as f64 / k;
    let limit = 3. * k / (1. / tau).exp_m1();
    for q in [
        limit * 0.5,
        limit.next_down(),
        limit,
        limit.next_up(),
        limit * 2.,
    ] {
        let mut pack = start;
        let r = advance(&mut pack, weather(q), GEOMETRY);
        let time = tau * (1. + 3. * k / q).ln();
        close(r.cold_hours, time.min(1.), 1.);
        close(r.melt_m, q * (1. - time).max(0.), q);
        close(
            pack.temperature_c(),
            (q / k + (-3. - q / k) * (-1. / tau).exp()).min(0.),
            3.,
        );
    }
}

#[test]
fn cooling_freezes_liquid_first_and_respects_the_ice_volume() {
    let rain_m: Depth = 0.002;
    let limit = rain_m as f64;
    for sink in [
        limit * 0.5,
        limit.next_down(),
        limit,
        limit.next_up(),
        limit * 2.,
    ] {
        // Nearly pure ice forces refrozen rain to expand the layer.
        let mut pack = Column {
            ice_m: 0.0917,
            depth_m: 0.1,
            temperature_c: 0.,
        };
        let r = advance(
            &mut pack,
            Hour {
                rain_m,
                ..weather(-sink)
            },
            GEOMETRY,
        );
        close(r.refreeze_m, sink.min(limit), limit);
        close(r.cold_hours, (1. - limit / sink).max(0.), 1.);
        close(pack.density_kg_m3(), 917., 917.);
        let capacity = 2.1 / 333.4 * (0.0917 as Depth as f64 + limit);
        let k = weather(0.).atmosphere.loss_per_k;
        let expected = -sink / k * (1. - (-r.cold_hours * k / capacity).exp());
        close(pack.temperature_c(), expected, sink / k);
    }
}

#[test]
fn immediate_melt_and_complete_depletion_export_excess_heat() {
    let snow_m: Depth = 0.001;
    let amount = snow_m as f64;
    for q in [
        amount / 2.,
        amount.next_down(),
        amount,
        amount.next_up(),
        2. * amount,
    ] {
        let mut pack = Column::default();
        let r = advance(
            &mut pack,
            Hour {
                snow_m,
                ..weather(q)
            },
            GEOMETRY,
        );
        close(r.melt_m, amount.min(q), amount);
        close(r.unused_potential_m, (q - amount).max(0.), amount);
        assert_eq!(pack.depth_m() == 0., q >= amount);
    }
    let mut pack = Column::default();
    let r = advance(
        &mut pack,
        Hour {
            snow_m,
            rain_m: 0.1,
            rain_heat_m: amount * 2.,
            ..weather(0.003)
        },
        GEOMETRY,
    );
    assert_eq!(r.exported_heat_m, amount);
    assert_eq!(r.unused_potential_m, 0.003);
    assert_eq!((r.atmospheric_heat_m, pack.swe_m()), (0., 0.));
}

#[test]
fn geometry_cannot_shift_release_or_temperature_over_a_storm() {
    let mut a = Column::initial(0.5);
    let mut b = a;
    let dense = Geometry {
        fresh_kg_m3: 110.,
        compaction_rate_multiplier: 2.,
    };
    // Existing depth uses INIDAT density, regardless of subsequent snowfall.
    close(a.swe_m() as f64, 0.05, 0.05);
    assert_eq!(a.cold_content_m(), 0.);
    let sequence = [
        Hour {
            snow_m: 0.02,
            air_c: -8.,
            ..weather(-0.001)
        },
        Hour {
            rain_m: 0.001,
            air_c: -1.,
            ..weather(-0.0001)
        },
        weather(0.003),
        Hour {
            snow_m: 0.01,
            rain_m: 0.005,
            rain_heat_m: 0.0001,
            ..weather(0.004)
        },
        weather(0.1),
    ];
    for input in sequence {
        let r = advance(&mut a, input, GEOMETRY);
        let s = advance(&mut b, input, dense);
        assert_eq!(
            (
                a.swe_m(),
                a.temperature_c(),
                r.water_m,
                r.melt_m,
                r.refreeze_m
            ),
            (
                b.swe_m(),
                b.temperature_c(),
                s.water_m,
                s.melt_m,
                s.refreeze_m
            )
        );
        if a.swe_m() > 0. {
            assert!(b.depth_m() < a.depth_m());
        }
    }
    assert_eq!((a.swe_m(), a.depth_m(), a.temperature_c()), (0., 0., 0.));
}

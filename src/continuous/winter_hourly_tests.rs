//! Integration across WINTER's receiving clock and the isolated analytic column.
use super::*;

fn parameters(other: &str) -> SnowParams {
    toml::from_str(&format!("snowpack_model='single_layer_hourly'\n{other}")).unwrap()
}

#[test]
fn cold_carry_and_mixed_midnight_tail_match_the_fixed_hour_sequence() {
    let params = parameters(
        "precipitation_phase='harder_pomeroy_hourly'\nnewsnw=120\ncompaction_rate_multiplier=1.2",
    );
    let geo = geometry(39.17, 0., 0.);
    let mut pack = Snow::initial(0.02, &params);
    let mut reference = Column::initial(0.02);
    assert_eq!(pack.swe(), 0.002);
    assert_eq!(pack.column.unwrap().temperature_c(), 0.);
    for (j, dew, fraction) in [
        (24, -1., 0.9524306033869306_f64),
        (25, -8., 0.999726258297004),
    ] {
        let day = Day {
            tmin: -1.,
            tmax: -1.,
            tdpt: dew,
            prcp: if j == 24 { 0.004 } else { 0. },
            stmdur: 14400.,
            ..snowfall_day()
        };
        let sky = sunmap(0., j, geo);
        let input = pack.receive(&day, j, None);
        assert_eq!(pack.pending(), j == 24);
        let opening = pack.swe();
        let mut callbacks = vec![];
        let output = pack
            .step(
                &day,
                j,
                sky,
                geo.radlat,
                0.,
                &params,
                input,
                false,
                j == 24,
                |t, _, rad, depth, density| callbacks.push((t, rad, depth, density)),
            )
            .unwrap();
        assert!(!output.bare_rain);
        assert_eq!(callbacks.len(), 24);
        let heat = Heat::day(&day, j, geo.radlat, sky, 0.).unwrap();
        for (i, &(air, rad, depth, density)) in callbacks.iter().enumerate() {
            assert_eq!((air, rad, depth), (-1., 0., reference.depth_m()));
            // The first frost callback receives INIDAT density before any
            // inversion of rounded f32 storage and physical depth.
            let expected_density = if j == 24 && i == 0 {
                100.
            } else {
                reference.density_kg_m3() as Depth
            };
            assert_eq!(density, expected_density);
            let water = if (j == 24 && i >= 22) || (j == 25 && i < 2) {
                0.001
            } else {
                0.
            };
            let frozen = water * fraction as Depth;
            let r = reference.step(
                heat.hour(i, -1., frozen, water - frozen, 0.5),
                Geometry {
                    fresh_kg_m3: 120.,
                    compaction_rate_multiplier: 1.2,
                },
            );
            assert_eq!(output.hourly[i], r.water_m);
        }
        assert_eq!(pack.swe(), reference.swe_m());
        assert_eq!(
            pack.column.unwrap().temperature_c(),
            reference.temperature_c()
        );
        assert!(reference.temperature_c() < 0.);
        assert!(
            (opening + 0.002 - output.hourly.iter().sum::<Depth>() - pack.swe()).abs()
                <= 24. * Depth::EPSILON * (opening + 0.002)
        );
    }
}

#[test]
fn the_arrival_hour_controls_restoration_even_if_ice_is_exhausted() {
    let geo = geometry(45., 0., 0.);
    let day = Day {
        tmin: 1.,
        tmax: 12.,
        tdpt: 1.,
        rad: 600.,
        ..snowfall_day()
    };
    for rst in [1_f32.next_down(), 1., 1_f32.next_up()] {
        let params = parameters(&format!("precipitation_phase='legacy_rst'\nrst={rst}"));
        let mut pack = Snow::initial(0., &params);
        let mut air = [12.; 24];
        air[11] = 1.;
        let mut input = Input {
            air: Some(air),
            restore: true,
            ..Input::default()
        };
        input.hourly[11] = 0.0002;
        let r = pack
            .step(
                &day,
                100,
                sunmap(600., 100, geo),
                geo.radlat,
                0.,
                &params,
                input,
                false,
                false,
                |_, _, _, _, _| {},
            )
            .unwrap();
        assert_eq!(r.bare_rain, rst < 1.);
        assert_eq!(r.released_rain, rst < 1.);
        assert_eq!(pack.swe(), 0.);
        assert_eq!(r.hourly[11], 0.0002);
    }
}

#[test]
fn cover_and_wind_follow_forest_and_frost_keeps_its_own_radiation() {
    let geo = geometry(45., 0., 0.);
    let sky = sunmap(240., 12, geo);
    let day = Day {
        tmin: -2.,
        tmax: -2.,
        vwind: 3.,
        tdpt: -5.,
        rad: 240.,
        ..snowfall_day()
    };
    let params = parameters("");
    let mut pack = Snow::initial(0.1, &params);
    let mut seen = 0;
    pack.step(
        &day,
        12,
        sky,
        geo.radlat,
        0.5,
        &params,
        Input::default(),
        false,
        true,
        |_, _, rad, _, _| {
            assert_eq!(rad, 240_f32 * 0.04184 / 24.);
            seen += 1;
        },
    )
    .unwrap();
    assert_eq!(seen, 24);
    let heat = Heat::day(&day, 12, geo.radlat, sky, 0.5).unwrap();
    let mph = 3. * 3600. / 1609.;
    let wind = 0.0254 * 1.8 / 24.
        * (0.0084 * mph * 0.6 * 1.57 * 10_f64.powf(-1. / 6.) * (-0.22 * 2. - 0.78 * 5.)
            - 0.4 * 0.045 * 2.);
    let (_, lw) = heat.radiation.incident(0, -2., -5., 0.5);
    let at_night = heat.hour(0, -2., 0., 0.001, 0.5);
    let net = (lw - 5.670374419e-8 * 273.15_f64.powi(4)) / W_PER_M_H;
    assert!((at_night.atmosphere.at_freezing - (wind + net)).abs() < 1e-17);
    let noon = heat.hour(11, -2., 0., 0., 0.5);
    assert!(noon.atmosphere.at_freezing > at_night.atmosphere.at_freezing);
    let mut invalid = sky;
    invalid.rpoth_mj_m2 = 0.;
    assert!(Heat::day(&day, 12, geo.radlat, invalid, 0.).is_err());
}

use super::{TRACE_STOCK_M, soil::Column};
use openwepp_input_contract::parsers::soil::parse_soil;

fn column() -> Column {
    let profile = parse_soil(
        "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n1600 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
        Default::default()).unwrap();
    let mut column = Column::new(&profile, 0, true).unwrap();
    for layer in &mut column.layers {
        layer.st = 0.;
    }
    column
}

#[test]
fn small_deep_withdrawal_survives_midnight() {
    let mut c = column();
    let bottom = c.layers.last_mut().unwrap();
    bottom.st = 0.03125;
    bottom.fc = 0.03125_f32.next_down();
    let fc = f64::from(bottom.fc);
    let initial = bottom.st;
    let mut spent = 0.;
    for _ in 0..2 {
        for _ in 0..24 {
            let before = c.layers.last().unwrap().st;
            let deep = c.percolate(0.).unwrap();
            assert_eq!(deep, (before - fc) / 24.);
            spent += deep;
            assert!(c.layers.last().unwrap().st < before);
            assert_eq!(c.drain_hourly(0., 0., 10., None), (0., 0., 0.));
        }
    }
    assert!((initial - c.layers.last().unwrap().st - spent).abs() <= 48. * f64::EPSILON * initial);
}

#[test]
fn purk_keeps_both_sides_of_the_trace_boundary() {
    let mut c = column();
    for amount in [
        0.,
        f64::from_bits(1),
        TRACE_STOCK_M.next_down().into(),
        TRACE_STOCK_M.into(),
        TRACE_STOCK_M.next_up().into(),
    ] {
        let bottom = c.layers.last_mut().unwrap();
        bottom.ice = bottom.fc.into();
        bottom.st = amount;
        let deep = c.percolate(0.).unwrap();
        assert_eq!(deep, amount / 24.);
        assert_eq!(c.layers.last().unwrap().st, amount - deep);
    }
}

#[test]
fn fully_intercepted_rain_leaves_even_subnormal_carry() {
    for carry in [0., f64::from_bits(1), f64::MIN_POSITIVE] {
        assert_eq!(
            super::interception::allocate(0.01, carry, 0.01, 0.),
            (0.01, 0., carry)
        );
    }
}

#[test]
fn frozen_saturation_return_and_drainage_debit_the_logged_donors() {
    use super::{Flow, Pipe};
    let mut c = column();
    let pipe = Pipe {
        depth: 0.15,
        diameter: 0.05,
        spacing: 2.,
        capacity_per_day: 0.0024,
    };
    c.flows = Some(Vec::new());
    for l in &mut c.layers {
        l.coca = 1.;
        l.threshold = l.fc;
        l.st = l.ul.into();
        l.frost_mean_k = 1e-5;
        l.lateral_k = 1e-5;
    }
    c.layers[0].ice = 0.002;
    let before = c.total();
    let (lat, toe, tile) = c.drain_hourly(0., 0.1, 100., Some(&pipe));
    assert!(lat > 0. && toe > 0. && tile > 0.);
    assert!(
        (before - c.total() - tile - lat - toe).abs()
            <= f64::EPSILON * before * c.layers.len() as f64
    );
    let mut withdrawals = [0.; 2];
    for f in c.flows.unwrap() {
        match f {
            Flow::Tile(_, depth) => withdrawals[0] += depth,
            Flow::Lateral(_, depth) => withdrawals[1] += depth,
            _ => panic!("unexpected flux"),
        }
    }
    assert_eq!(withdrawals, [tile, lat]);
}

#[test]
fn d6_preserves_measured_bottom_and_reports_the_available_topsoil() {
    for mm in [80, 180, 200, 201, 580, 1600, 1601, 1800, 2000] {
        let profile = parse_soil(
            &format!("7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n{mm} 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n"),
            Default::default()).unwrap();
        let mut c = Column::new(&profile, 0, true).unwrap();
        let bottom = mm.min(1800) as usize;
        assert_eq!(c.layers.len(), bottom.div_ceil(200) + 1);
        for l in &mut c.layers {
            assert!(l.ks.is_finite() && l.ks > 0.);
            l.st = (0.2 - f64::from(l.wp)) * f64::from(l.dz);
        }
        let layers: Vec<_> = c.layers.iter().map(|l| l.report()).collect();
        let report = crate::continuous::parquet::Profile::new(&layers, None);
        assert!((report.depth - bottom as f64).abs() < 0.0005);
        assert!((report.tsw - bottom.min(100) as f64 * 0.2).abs() < 0.00001);
    }
}

#[test]
fn d6_uses_older_measured_soil_footer_for_lateral_conductivity() {
    let profile = parse_soil(
        "7777\nprobe\n1 1\n'Soil' 'SIL' 1 .1 .75 400000 .00014 2\n400 1.2 10 .30 .10 65 10 5 15 25\n1 10 .46\n",
        Default::default()).unwrap();
    let mut c = Column::new(&profile, 0, true).unwrap();
    let batch = c.drainage_batch(0., 100., 0.5, 20.);
    let l = &c.layers[0];
    let expected =
        10. * f64::from(l.frost_k) * 3600. * f64::from(l.dz) * 0.5_f64.atan().sin() / 20.;
    assert!(expected > 0. && (batch.rates[0].horizontal - expected).abs() < expected * 1e-6);
}

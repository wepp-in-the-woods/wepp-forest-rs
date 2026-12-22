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

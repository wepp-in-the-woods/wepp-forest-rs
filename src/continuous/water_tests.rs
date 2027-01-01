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

#[test]
fn d6_terminal_bottom_drains_before_lateral_handoff() {
    use super::d6;

    for bed_k_mm_h in [0., 0.01, 14.2] {
        let profile = parse_soil(
            &format!("7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n1600 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 {bed_k_mm_h}\n"),
            Default::default()).unwrap();
        let mut column = Column::new(&profile, 0, true).unwrap();
        let last = column.layers.len() - 1;
        for l in &mut column.layers {
            l.st = f64::from(l.fc);
        }
        let bottom = &mut column.layers[last];
        bottom.st += f64::from(bottom.ul - bottom.fc) / 2.;
        let mut batch = |area| column.drainage_batch(0., area, 0.5, 20.);
        let mut terminal = batch(100.);
        d6::sweep(std::slice::from_mut(&mut terminal));

        // Adding an initially dry receiver changes only the destination.
        let mut receiver = batch(200.);
        receiver.state.fill(0.);
        let mut pair = [batch(100.), receiver];
        d6::sweep(&mut pair);
        assert_eq!(terminal.state, pair[0].state);
        assert_eq!(terminal.deep, pair[0].deep);
        assert_eq!(terminal.lateral(), pair[0].lateral());
        assert!(terminal.lateral() > 0.);
        assert!((pair[1].state[last] * 2. - terminal.lateral()).abs() < 1e-15);

        // Also put the donor inside a compatible three-column stencil.
        // The isolated wet maximum needs no face-gradient correction.
        let mut stencil = [batch(100.), batch(100.), batch(100.)];
        stencil[0].state.fill(0.);
        stencil[2].state.fill(0.);
        d6::sweep(&mut stencil);
        assert_eq!(terminal.deep, stencil[1].deep);
        assert_eq!(terminal.lateral(), stencil[1].lateral());

        // Independent one-hour solution. Only the deepest cell is mobile.
        let rates = terminal.rates[last];
        let mobile = terminal.opening[last] - rates.guard;
        let expected = if mobile / 24. >= rates.vertical {
            assert!((terminal.state[last] - rates.guard) / 24. >= rates.vertical);
            rates.vertical
        } else {
            let decay = rates.kh + 1. / 24.;
            mobile * -(-decay).exp_m1() / (24. * decay)
        };
        assert_eq!(terminal.deep > 0., bed_k_mm_h > 0.);
        assert!((terminal.deep - expected).abs() < 1e-15);
        let debit = terminal.opening[last] - terminal.state[last];
        assert!((debit - terminal.deep - terminal.lateral()).abs() < 1e-15);

        // Bottom runon from a larger OFE must pass through this same
        // competition. Only the part that leaves the last face is exported.
        let mut receiving = batch(100.);
        receiving.state[last] = rates.guard;
        let mut line = [batch(200.), receiving];
        d6::sweep(&mut line);
        let upstream = 2. * line[0].lateral();
        let outlet = &line[1];
        let retained = outlet.state[last] - rates.guard;
        assert!(retained > 0. && outlet.lateral() > 0.);
        assert_eq!(outlet.deep > 0., bed_k_mm_h > 0.);
        assert!((upstream - retained - outlet.deep - outlet.lateral()).abs() < 1e-15);
    }
}

#[test]
fn survey_depth_conductivity_and_empty_receiver() {
    use crate::continuous::d6;
    use crate::soil_input::read;
    let file =
        std::path::Path::new("docs/work-packages/20261229_rock_outcrop/r6/boundary.soil.yaml");
    let mut hill = read(file).unwrap();
    let build = |h: &crate::soil_input::Hillslope, i: usize| {
        Column::build(&h.profile, i, false, true, Some(&h.surfaces[i])).unwrap()
    };
    let mut rock = build(&hill, 1);
    assert!(rock.layers.is_empty());
    let mut empty = d6::Batch::default();
    empty.diverted = 0.4;
    let flux = rock.close_footprint(0., &mut empty, None, 0., 100., false);
    assert_eq!((flux.0, flux.2), (0., 0.));
    assert!((flux.1 * 100. - 0.4).abs() < 1e-15);
    let mut soil = build(&hill, 0);
    assert_eq!(soil.layers.len(), 3);
    assert!((soil.layers[2].dz - 0.13).abs() < f32::EPSILON);
    for l in &mut soil.layers {
        l.st = 0.;
    }
    let share = hill.surfaces[0].mineral;
    let mut b = soil.drainage_batch(0.01, 100. * share, 0., 100.);
    d6::sweep(std::slice::from_mut(&mut b));
    soil.settle_batch(&mut b);
    let (lat, ret, tile) = soil.close_footprint(0.0075, &mut b, None, share, 100., false);
    assert_eq!((lat, tile), (0., 0.));
    assert_eq!(ret, 0.); // Rock bypass never enters the soil return ledger.
    assert!((soil.layers.iter().map(|l| l.st).sum::<f64>() * 75. - 0.75).abs() < 1e-15);
    hill.profile.ofes[0].layers[0].ksat_mm_h = Some(0.);
    hill.surfaces[0].bottom.as_mut().unwrap().kslast_mm_h = 0.;
    let mut sealed = build(&hill, 0);
    assert_eq!(sealed.layers[0].ks, 0.);
    let b = sealed.drainage_batch(0., 75., 0., 100.);
    assert_eq!(b.rates[2].vertical, 0.);
}

#[test]
fn frozen_water_zero_survives_report_rounding() {
    // Blackwood 333, OFE 3, first layer, 1997-04-10.
    let wp = 0.1494517_f32;
    let frozen = 0.0006098852847460684_f64;
    let ice = -9.114839433819613e-5_f64;
    assert_eq!(ice + f64::from(wp) * frozen, 0.);
    assert!(ice as f32 + wp * (frozen as f32) < 0.);
    for fraction in [1., 0.75, 0.09] {
        let reported = |adjustment| {
            let offset = super::driver::report_ice_adjustment(adjustment, wp, frozen, fraction);
            super::hbp::water_stores(0., offset, wp * fraction, 0.1, frozen as f32).1
        };
        assert_eq!(reported(ice), 0.);
        assert!(reported(ice.next_up()) >= 0.);
        assert!(reported(ice + 1e-6) > 0.);
        assert!(reported(ice - 1e-6) < 0.);
    }
}

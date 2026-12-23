#[test]
fn gradient_donor_audit() {
    let layer = |theta_m| DirectSubsurfaceLayerState {
        theta_m,
        field_capacity_m: 0.01,
        upper_limit_m: 0.04,
        depth_m: 0.1,
        porosity: 0.45,
        field_capacity_theta: 0.15,
        coca: 1.,
        conductivity_m_s: 1e-6,
        lateral_conductivity_m_s: 1e-6,
        ..DirectSubsurfaceLayerState::neutral()
    };
    let mut ls = vec![layer(0.02), layer(0.005), layer(0.025)];
    let arg = DirectSubsurfaceComputeInputs {
        avg_slope: 0.1,
        slope_length_m: 10.,
        soil_depth_m: 0.3,
        lane_substeps: 24,
        mofe_hourly_carry_arrays_enabled: true,
        layers: ls.iter().cloned().map(Into::into).collect(),
        ..DirectSubsurfaceComputeInputs::neutral()
    };
    let mask = lateral_active_layers(&ls, &arg).unwrap();
    let r = run_lateral(&mut ls, &arg, 24., 0, 0).unwrap();
    println!(
        "OPEN,mask={mask:?} debits_m={:?} total_m={}",
        r.layer_withdrawal_m, r.flow_m
    );
    assert_eq!(mask.0, [false, false, true]);
    assert!(r.layer_withdrawal_m[0] > 0.);
    for ratio in [0., 0.75, 0.95, 1.] {
        let mut s = vec![layer(0.04), layer(0.04 * ratio), layer(0.01)];
        let inp = DirectPercolationInputs {
            lane_substeps: 24,
            layers: s.clone(),
            ..DirectPercolationInputs::neutral()
        };
        let mut v = [0.; 3];
        route_percolation_layer(&mut s, &inp, &mut v, 24., 0).unwrap();
        let actual = s[1].theta_m - 0.04 * ratio;
        let expected = 0.03 / 24. * (1. - ratio.min(0.95)).sqrt();
        println!("OPEN,ratio={ratio} flux_m={actual} predicted_m={expected}");
        assert!((actual - expected).abs() < f64::EPSILON);
    }
}

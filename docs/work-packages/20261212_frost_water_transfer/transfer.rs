
#[test]
fn day116_frost_water_transfer() {
    let mut layer = [FrostLayerWaterState {
        dg_m: 0.200000048,
        thetdr: 0.0810000002,
        fine_layer_count: 10,
        ..Default::default()
    }];
    let mut cells = vec![FrostFineLayerState {
        fine_layer_thickness_m: layer[0].dg_m / 10.,
        slsw_theta: 0.457634181,
        ..Default::default()
    }; 10];
    let mut exchange = [FrostLayerExchangeState::default()];
    Frost::aggregate_active_layers_from_fine_state(&mut cells, &mut exchange, &mut layer);
    let initial = exchange[0].st_m;
    for target in [initial, 0.07533000, 0.0753273964] {
        let mut cells = cells.clone();
        let mut exchange = exchange.clone();
        exchange[0].st_m = target;
        Frost::ingress_layer(&mut cells, &mut exchange[0], &layer[0], &mut 0.);
        Frost::aggregate_active_layers_from_fine_state(&mut cells, &mut exchange, &mut layer);
        let returned = exchange[0].st_m;
        println!("initial {initial:.10}, target {target:.10}, returned {returned:.10} m");
        assert!((returned - target).abs() <= 3e-8);
    }
}

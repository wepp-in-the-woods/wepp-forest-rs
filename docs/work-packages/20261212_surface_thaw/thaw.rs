
#[test]
fn thaw_crossing_day79() {
    let mut cells: Vec<_> = (1..=10).map(|i| FrostFineLayerState {
        bottom_depth_m: i as f32 * 0.01,
        layer_index: 1,
        fine_layer_thickness_m: 0.01,
        ..Default::default()
    }).collect();
    cells[0].slsw_theta = 0.131873339;
    cells[0].slfsd_m = 0.01;
    cells[0].slsic_m = 0.000880677602;
    cells[0].fgfrst = 1.;
    cells[1].slsw_theta = 0.152819306;
    cells[1].slfsd_m = 0.00506095961;
    cells[1].slsic_m = 0.000673222006;
    cells[1].fgfrst = 2.;
    let layer = FrostLayerWaterState {
        layer_index: 1,
        fine_layer_count: 10,
        dg_m: 0.1,
        fine_layer_thickness_m: 0.01,
        bulk_density_kg_m3: 1200.,
        ..Default::default()
    };
    Frost::thaw_fine_top_with_resistance_feedback(
        &mut cells, &mut [FrostLayerExchangeState::default()], &[layer],
        15.1642628, 0., 1., 0.00541908201, 0.05, 1., &mut 0.,
    );
    let ice_mm = cells[1].slsic_m * 1000.;
    println!("cell 2 ice {ice_mm} mm");
    assert_eq!(cells[0].slsic_m, 0.);
    assert!((ice_mm - 0.14336183).abs() < 1e-5);
}

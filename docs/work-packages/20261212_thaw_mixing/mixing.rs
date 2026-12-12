
#[test]
fn day5_mixed_thaw_path() {
    let layer = FrostLayerWaterState {
        layer_index: 1,
        fine_layer_count: 10,
        dg_m: 0.1,
        fine_layer_thickness_m: 0.01,
        bulk_density_kg_m3: 1200.,
        ..Default::default()
    };
    for ice in [0.259235233 * 0.00225696689, 0.000537114625] {
        let mut cells: Vec<_> = (1..=10).map(|i| FrostFineLayerState {
            bottom_depth_m: i as f32 * 0.01,
            layer_index: 1,
            fine_layer_thickness_m: 0.01,
            ..Default::default()
        }).collect();
        cells[0].slsw_theta = 0.259235233;
        cells[0].slfsd_m = 0.00225696689;
        cells[0].slsic_m = ice;
        cells[0].fgfrst = 3.;
        cells[1].slsw_theta = 0.254438132;
        cells[1].slfsd_m = 0.01;
        cells[1].slsic_m = 0.00231112028;
        cells[1].fgfrst = 1.;
        let second = cells[1].clone();
        let layers = std::slice::from_ref(&layer);
        let path = |cells: &[FrostFineLayerState]| Frost::thaw_surface_heat_path(
            cells, layers, 1., Frost::derived_frost_depths_from_fine_state(cells),
            0., 1., 0.00537146302, 0.05,
        ).1;
        let seconds = ice * 335e6 * path(&cells) / 8.82621574;
        Frost::thaw_fine_top_with_resistance_feedback(
            &mut cells, &mut [FrostLayerExchangeState::default()], layers,
            8.82621574, 0., 1., 0.00537146302, 0.05, 1., &mut 0.,
        );
        let observed = cells[1].slsic_m * 1000.;
        cells[1] = second;
        let expected = 1000. * cells[1].slsic_m - 8.82621574 / path(&cells) * (3600. - seconds) / 335000.;
        println!("cell 1 ice {ice} m, cell 2 ice {observed} vs {expected} mm");
        assert!((observed - expected).abs() < 2e-6);
    }
}

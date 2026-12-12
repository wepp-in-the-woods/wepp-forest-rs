#[test]
fn alfalfa_front_resistance() {
    for (depth, theta, temp, lower) in [
        (0., 0.096, -0.821819127, 7.66352129),
        (0.0025316861, 0.120237909, -0.434941381, 7.6026988),
        (0.005, 0.120237909, -0.434941381, 7.6026988),
    ] {
        let mut cells: Vec<_> = (1..=10)
            .map(|i| FrostFineLayerState {
                bottom_depth_m: i as f32 * 0.01,
                layer_index: 1,
                fine_layer_thickness_m: 0.01,
                slsw_theta: theta,
                ..Default::default()
            })
            .collect();
        cells[0].slfsd_m = depth;
        cells[0].slsic_m = depth * theta;
        if depth > 0. {
            cells[0].fgfrst = 2.;
        }
        let layer = FrostLayerWaterState {
            layer_index: 1,
            fine_layer_count: 10,
            dg_m: 0.1,
            fine_layer_thickness_m: 0.01,
            bulk_density_kg_m3: 1200.,
            thetdr: 0.096,
            ..Default::default()
        };
        Frost::freeze_fine_front_with_resistance_feedback(
            &mut cells,
            &mut [FrostLayerExchangeState::default()],
            &[layer],
            1.,
            temp,
            lower,
            0.,
            1.,
            0.,
            0.05,
            &mut 0.,
            1.,
            &mut 0.,
        );
        let end: f32 = cells.iter().map(|c| c.slfsd_m).sum();
        println!("input {depth} m, end {end} m");
        let dry = if depth == 0. {
            0.0025
                / ((0.5096 + 7.4493 * theta - 8.7484 * theta * theta)
                    * (0.0014139 * 1200. - 1.0588))
        } else {
            0.
        };
        let first = -temp / (0.005 / 1.75 + dry) - lower;
        let remaining = 3600. - (0.01 - depth) * theta * 3.35e8 / first;
        let second = -temp / (0.01 / 1.75) - lower;
        let expected = 0.01 + remaining * second / (theta * 3.35e8);
        assert!((end - expected).abs() < 2e-8);
    }
}

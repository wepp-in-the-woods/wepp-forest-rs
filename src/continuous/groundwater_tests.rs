// Run inside channel_water::tests so that both branches start from
// the GW1 fixture. The forced choices are diagnostics only.
#[test]
fn gw6_dry_limit() {
    for runon in [0., 0.1, 1., 10., 100.] {
        for admission in [0_f32, 1e-12, 1e-9, 1e-6, 1e-3, 1.] {
            for mode in ["auto", "off", "on", "connected"] {
                let (mut w, mut d) = channel_fixture();
                d.tmin = 10.;
                d.tmax = 15.;
                d.tdpt = 5.;
                d.prcp = 0.;
                d.stmdur = 0.;
                d.rad = 0.;
                d.vwind = 0.;
                let mut memory = WeatherMemory::default();
                let plan = w.plan(&d, 1);
                let forcing = w.prepare_planned(&d, 1, true, plan).unwrap();
                memory.include(&forcing);
                assert_eq!(forcing.liquid, 0.);
                let mut weather = memory.routing(&forcing, admission);
                weather.run_wshirs = match mode {
                    "off" => false,
                    "on" => true,
                    _ => weather.run_wshirs,
                };
                if mode == "connected" {
                    let law =
                        crate::groundwater::Reach::new(1., w.soil_area(), 1., 10., 0.).unwrap();
                    w.receiver = Some(law.open(law.initial(0.).unwrap()).unwrap());
                }
                let total = runon + f64::from(admission);
                let arrivals = [total / 144.; 144];
                let flux = w
                    .step_on_grid(
                        &d,
                        1,
                        forcing,
                        weather,
                        total as f32,
                        86400.,
                        0.,
                        0.,
                        &arrivals,
                        &[0.; 24],
                    )
                    .unwrap();
                let peak = flux
                    .exchange_m3
                    .iter()
                    .zip(arrivals)
                    .map(|(a, b)| (a + b) / 600.)
                    .fold(0., f64::max);
                let residual = total - f64::from(flux.routed) - f64::from(flux.loss_m3);
                assert!(
                    residual.abs()
                        <= 4.
                            * f64::from(f32::EPSILON)
                            * (total + f64::from(flux.loss_m3.abs()) + f64::from(flux.routed))
                );
                println!(
                    "gw6dry,{runon},{admission},{mode},{},{},{peak},{}",
                    flux.loss_m3, flux.routed, flux.unmet_m3
                );
            }
        }
    }
}

#[test]
fn gw6_bottom_under_full_store() {
    // Force positive potential. Change receiver capacity alone.
    let (mut w, _) = channel_fixture();
    let last = w.column.layers.len() - 1;
    for l in &mut w.column.layers {
        l.st = l.fc;
    }
    w.column.layers[last].st = w.column.layers[last].ul;
    let opening = w.column.layers[last].st;
    let law = crate::groundwater::Reach::new(1., w.soil_area(), 1., f64::MAX, 0.).unwrap();
    let mut full = law.open(law.initial(1.).unwrap()).unwrap();
    for _ in 0..24 {
        assert_eq!(
            w.column.percolate_with_bed(0., Some(&mut full)).unwrap(),
            0.
        );
        assert_eq!(w.column.layers[last].st, opening);
    }
    let b = full.close(0.).unwrap();
    assert_eq!(b.channel_recharge, 0.);
    assert_eq!(b.closing.pending(), 0.);
    let mut open = law.open(law.initial(0.).unwrap()).unwrap();
    for _ in 0..24 {
        w.column.percolate_with_bed(0., Some(&mut open)).unwrap();
    }
    let b = open.close(0.).unwrap();
    assert!(b.channel_recharge > 0.);
    assert_eq!(
        b.channel_recharge,
        (f64::from(opening) - f64::from(w.column.layers[last].st)) * w.soil_area()
    );
}

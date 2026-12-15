// Append only to an isolated copy of src/channel.rs.
// Use class 5 from the matched-water fixture, fixed width and discharge.
// A constant-capacity segment lets us verify its analytical solution.
#[cfg(test)]
#[test]
fn settling_capacity_probe() {
    let (geometry, particles) = tests::matched_water_fixture();
    let width = f64::from(geometry.width) * 3.281;
    let length = f64::from(geometry.length) * 3.281;
    let ws = particles[4].3;
    for q in [0.01, 0.1, 1.] {
        let decay = ws * width / (q * f64::from(CHANNEL_FT3_PER_M3));
        for entering in [0.5_f64, 1_f64.next_down(), 1., 1_f64.next_up(), 2.] {
            let (_, load, _) = constant_flow_phase(length, entering, 1., 1., 0., decay);
            let expected = if entering <= 1. {
                entering
            } else {
                1. + (entering - 1.) * (-decay * length).exp()
            };
            assert!((load - expected).abs() <= 4. * f64::EPSILON);
            println!("phase,{q},{entering},{load},{}", decay * length);
        }
        let mut geom = tests::matched_water_fixture().0;
        geom.critical_outlet = false;
        for mass in [1., 100., 10000.] {
            let volume = (q * 600.) as f32;
            let mut bed = Bed::new(900., 0.0001, 0., width);
            let h = std::array::from_fn(|_| Hill::default());
            let result = sediment_reach(
                &geom,
                &h,
                volume,
                [0., 0., 0., 0., mass],
                volume,
                q as f32,
                19. * 0.021,
                0.03,
                &particles,
                &mut bed,
            )
            .unwrap();
            println!(
                "reach,{q},{mass},{},{}",
                result.export_kg, result.deposited_kg
            );
        }
    }
}

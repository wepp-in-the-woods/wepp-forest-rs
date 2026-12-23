// Run inside the isolated harness at each internal clock.
fn check() {
    let mut r = VolumeReach {
        cells: vec![6., 12.],
        ..Default::default()
    };
    r.resize(3);
    assert_eq!(r.cells, [4., 6., 8.]);
    r.resize(1);
    assert_eq!(r.cells, [18.]);
    let (mut map, _) = deck(0.04);
    let g = map.get_mut(&759).unwrap();
    let c = g.celerity(0.5, g.normal_depth(0.5));
    // A rectangular unit pulse holds the reference at 0.5 m³/s.
    // Total travel K is L/c. Check a fast cell, both sides of the
    // one-step crossing, and a multi-cell reach.
    let crossing = c * DT;
    for length in [
        crossing / 4.,
        crossing.next_down(),
        crossing,
        crossing.next_up(),
        3.5 * crossing,
    ] {
        g.length = length;
        let mut r = VolumeReach::default();
        let mut head = vec![0.; N];
        head[0] = DT as f64;
        r.route(g, &mut head, &vec![0.; N]);
        assert!(head.iter().all(|&v| v >= 0.));
        let input = DT as f64;
        let mass = head.iter().sum::<f64>();
        let moment = head
            .iter()
            .enumerate()
            .map(|(i, v)| i as f64 * v)
            .sum::<f64>();
        assert!((mass - input).abs() <= input * N as f64 * f64::EPSILON);
        // The grid divides length by cell count and then by c in f32.
        let expected = f64::from(length) / f64::from(c);
        assert!((moment - expected).abs() <= 2. * f64::from(f32::EPSILON) * expected);
    }
}

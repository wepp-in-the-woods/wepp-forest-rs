// Included only in the archived continuous driver. Each OFE keeps equal strips.
fn spatial_count(length: f64, coordinates: &[f64], policy: &str) -> usize {
    match policy {
        "profile" => {
            let shortest = coordinates
                .windows(2)
                .map(|p| p[1] - p[0])
                .reduce(f64::min)
                .unwrap();
            assert!(shortest > 0.);
            let segments = (coordinates.last().unwrap() / shortest).ceil() as usize;
            wave::cell_count(length, Some(2.)).max(segments)
        }
        "n8" => 8,
        "n16" => 16,
        "n64" => 64,
        "fixed" => wave::cell_count(length, None),
        "1" | "2" | "5" | "10" | "20" => wave::cell_count(length, Some(policy.parse().unwrap())),
        _ => panic!("unknown scratch mesh"),
    }
}

#[test]
fn profile_transitions() {
    for (x, count) in [
        (0.25_f64.next_down(), 5),
        (0.25, 4),
        (0.25_f64.next_up(), 4),
    ] {
        assert_eq!(spatial_count(1., &[0., x, 1.], "profile"), count);
        assert_eq!(spatial_count(1., &[0., x * 8., 8.], "profile"), count);
    }
    for (l, count) in [(8_f64.next_down(), 4), (8., 4), (8_f64.next_up(), 5)] {
        assert_eq!(spatial_count(l, &[0., 0.25, 1.], "profile"), count);
    }
    assert_eq!(spatial_count(0.1, &[0., 1.], "profile"), 1);
}

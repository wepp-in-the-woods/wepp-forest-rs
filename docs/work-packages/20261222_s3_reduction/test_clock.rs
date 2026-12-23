// Standalone policy checks. Compile from this directory with rustc --test.
struct History {
    minute: Vec<[f64; 3]>,
}
struct Daily {
    history: Option<History>,
}
fn dry() -> Daily {
    Daily {
        history: Some(History {
            minute: vec![[0.; 3]; 1440],
        }),
    }
}
include!("clock.rs");

#[test]
fn support_and_forcing() {
    assert_eq!(
        LANES,
        ["fixed5", "fixed1", "forcing", "edges", "pulse", "outlet"]
    );
    let mut days = [dry(), dry()];
    assert_eq!(durations(&days)[0], [5, 1, 60, 60, 60, 60]);
    for field in [1, 2] {
        days[0].history.as_mut().unwrap().minute[0][field] = 1.;
        assert_eq!(durations(&days)[0], [5, 1, 5, 5, 5, 5]);
        days[0].history.as_mut().unwrap().minute[0][field] = 0.;
    }
    // The first positive f64 flow is still wet. The last OFE
    // changes the decision for continuous rain-free delivery.
    let water = [f64::from_bits(1), 0., 0.];
    days[0].history.as_mut().unwrap().minute[..60].fill(water);
    assert_eq!(durations(&days)[0], [5, 1, 60, 60, 60, 60]);
    days[1].history.as_mut().unwrap().minute[..60].fill(water);
    assert_eq!(durations(&days)[0], [5, 1, 60, 60, 60, 5]);
}

#[test]
fn pulse_alignment() {
    // Shift the same six-minute pulse across an hourly soil exchange.
    // An edge alone does not satisfy the two-sided pulse test.
    for start in 52..=62 {
        let mut days = [dry(), dry()];
        let range = start..start + 6;
        days[0].history.as_mut().unwrap().minute[range.clone()].fill([1., 0., 0.]);
        let clock = durations(&days);
        for (h, row) in clock.iter().take(2).enumerate() {
            let inside = h * 60 < range.start && range.end < (h + 1) * 60;
            let overlaps = range.start < (h + 1) * 60 && range.end > h * 60;
            let expected = if inside {
                1
            } else if overlaps {
                5
            } else {
                60
            };
            assert_eq!(row[3], if overlaps { 1 } else { 60 });
            assert_eq!((row[4], row[5]), (expected, expected));
        }
    }
}

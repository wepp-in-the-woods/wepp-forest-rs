// Build the diagnostic clock against the production GRNA row type without
// adding a diagnostic dependency to the production library.
#[path = "../tools/subhourly/clock.rs"]
mod clock;
use clock::intervals;
use wepp_forest_rs::event::{self, Row};

fn row(time: f32, depth: f32) -> Row {
    Row {
        time,
        liquid: depth,
        excess: depth,
        ..Row::default()
    }
}

#[test]
fn minute_edges_and_hour_crossings_use_elapsed_time() {
    // One uniform minute of rain, ending just before, at, or just after
    // 00:05. The fraction past that endpoint belongs to the second bin.
    for stop in [299., 300., 301.] {
        let mut depths = [0.; 24];
        depths[0] = 0.006;
        let rows = [row(stop - 60., 0.), row(stop, 0.006)];
        let bins = intervals(5, &rows, stop, &depths, &depths, &depths).unwrap();
        let after = depths[0] * f64::from((stop - 300.).max(0.)) / 60.;
        assert!((bins[1].direct - after).abs() <= f64::EPSILON * depths[0]);
        assert!((bins[0].rain - (depths[0] - after)).abs() <= f64::EPSILON * depths[0]);
        assert!(bins[2..].iter().all(|v| v.water == 0.));
    }
    // Absolute scales can change under QINF but the clock must preserve
    // each hour's own allocation, including the return-only tail.
    let mut rain = [0.; 24];
    rain[..2].copy_from_slice(&[0.001, 0.003]);
    let mut direct = [0.; 24];
    direct[..2].copy_from_slice(&[0.0005, 0.002]);
    let mut water = direct;
    water[1] += 0.006;
    water[2] = 0.012;
    let rows = [row(3585., 0.), row(3645., 0.004)];
    for step in 1..=60 {
        let values = intervals(step, &rows, 3645., &water, &direct, &rain);
        if 60 % step != 0 {
            assert!(values.is_err());
            continue;
        }
        let bins = values.unwrap();
        let n = 60 / step;
        assert_eq!(bins.len(), 24 * n);
        assert_eq!(bins[n - 1].direct, direct[0]);
        assert_eq!(bins[n].direct, direct[1]);
        for (h, slot) in bins.chunks_exact(n).enumerate() {
            let bound = 60. * f64::EPSILON * water[h];
            assert!((slot.iter().map(|v| v.water).sum::<f64>() - water[h]).abs() <= bound);
            assert!(
                slot.iter()
                    .all(|v| (v.returned - (water[h] - direct[h]) / n as f64).abs() <= bound)
            );
        }
    }
}

#[test]
fn last_minute_belongs_to_this_day() {
    let mut depths = [0.; 24];
    depths[23] = 0.001;
    let bins = intervals(
        1,
        &[row(86340., 0.), row(86400., 0.001)],
        86400.,
        &depths,
        &depths,
        &depths,
    )
    .unwrap();
    assert_eq!(bins[1439].rain, depths[23]);
    assert!(bins[..1439].iter().all(|v| v.direct == 0.));
}

#[test]
fn reject_incompatible_timing_and_depths() {
    let zero = [0.; 24];
    let mut wet = zero;
    wet[0] = 0.001;
    assert!(intervals(0, &[], 0., &zero, &zero, &zero).is_err());
    assert!(intervals(5, &[], 0., &wet, &wet, &wet).is_err());
    assert!(intervals(5, &[], 0., &zero, &wet, &wet).is_err());
    wet[0] = f64::NAN;
    assert!(intervals(5, &[], 0., &wet, &zero, &zero).is_err());
}

#[test]
fn routed_steps_respect_each_report_boundary() {
    for minutes in 0..=61 {
        let Ok(grid) = clock::Clock::new(minutes) else {
            assert!(minutes == 0 || 60 % minutes != 0);
            continue;
        };
        assert_eq!(grid.per_day(), 24 * grid.per_hour());
        for i in 0..grid.per_day() {
            let t = grid.end(i);
            assert_eq!(grid.slot(t - 1., t.next_down()), Ok(i));
            assert_eq!(grid.slot(t - 1., t), Ok(i));
            assert!(grid.slot(t - 1., t.next_up()).is_err());
            if i + 1 < grid.per_day() {
                assert_eq!(grid.slot(t, t + 1.), Ok(i + 1));
            }
        }
        assert!(grid.slot(-1., 1.).is_err());
        assert!(grid.slot(0., 0.).is_err());
        assert!(grid.slot(86400., 86401.).is_err());
    }
}

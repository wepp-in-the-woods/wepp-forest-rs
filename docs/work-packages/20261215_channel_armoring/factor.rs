#[cfg_attr(test, allow(dead_code))]
static ALPHA: std::sync::OnceLock<f64> = std::sync::OnceLock::new();

// Valid for nonnegative shear, positive critical shear and nonnegative alpha.
// The original Bed::rate gate still decides whether detachment can start.
fn armor(shear: f64, critical: f64, alpha: f64) -> f64 {
    if shear <= critical {
        return 0.;
    }
    if alpha == 0. {
        return 1.;
    }
    let above = shear - critical;
    above / (above + alpha * critical)
}

#[cfg(test)]
mod armor_tests {
    use super::armor;

    #[test]
    fn threshold_and_scale() {
        for critical in [19.0_f64, 160.] {
            for alpha in [0., 0.25, 0.5, 1., 2., 4., 8., 16.] {
                assert_eq!(armor(critical.next_down(), critical, alpha), 0.);
                assert_eq!(armor(critical, critical, alpha), 0.);
                let just_above = armor(critical.next_up(), critical, alpha);
                assert!(just_above > 0. && just_above <= 1.);
                if alpha == 0. {
                    assert_eq!(just_above, 1.);
                    continue;
                }
                assert_eq!(armor((1. + alpha) * critical, critical, alpha), 0.5);
                assert!(just_above < 0.5);
                assert!(armor((1. + 2. * alpha) * critical, critical, alpha) > 0.5);
            }
        }
    }

    #[test]
    fn incision_rate_is_bounded() {
        for alpha in [0., 0.25, 1., 4., 16.] {
            let mut prior = 0.;
            for i in 0..=1000 {
                let shear = i as f64;
                let incision = (shear - 19.).max(0.) * armor(shear, 19., alpha);
                assert!(incision >= prior && incision <= (shear - 19.).max(0.));
                prior = incision;
            }
        }
    }
}

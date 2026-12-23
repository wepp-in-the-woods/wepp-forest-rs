"""Read the direct and return components at the peak contact, without changing them."""

from build_water import change


def trace(src):
    # At midnight multiple mineral packets share a single water intake.
    timed = src / "erosion/timed.rs"
    change(
        timed,
        "let mut daily = Budget::default();",
        """let mut daily = Budget::default();
        let mut pulse = [0.; 4];""",
    )
    change(
        timed,
        "hour.accumulate(&balance);",
        """
                if balance.shear > daily.shear.max(hour.shear) {
                    let mut direct = 0.;
                    let mut toe = 0.;
                    for a in history.intake.iter().filter(|a| a.at_s == step.start) {
                        direct += a.direct_m3;
                        toe += a.return_m3;
                    }
                    pulse = [step.start, direct, toe, step.strips[0].mobile*p.area/cells as f64];
                }
                hour.accumulate(&balance);""",
    )
    change(
        timed,
        'eprintln!("MAXIMUM',
        """eprintln!("PULSE {} {} {:?}",source.1,source.0,pulse);
        eprintln!("MAXIMUM""",
    )

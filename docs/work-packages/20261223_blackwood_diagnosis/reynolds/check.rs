// Manual diagnostic, compiled beside the S8 extraction in a private directory.
#![allow(dead_code)]
mod friction;
mod hydraulics {
    include!("hydraulics.rs");
    use std::fs::File;
    use std::io::Write;

    pub fn run() {
        let re = SKIN_REGIME_REYNOLDS_THRESHOLD;
        let nu = KINEMATIC_VISCOSITY_M2_S;
        let split = re * nu;
        assert!(split.next_down() / nu < re && split / nu > re);
        let h1 = 0.005;
        let rain = skin_rain_term(20. / 3.6e6);
        let prior = 7.28529955823773e-10;
        let mut thresholds = File::create("threshold.csv").unwrap();
        writeln!(
            thresholds,
            "hill,h_m,position,re,q_input_m2_s,skin,total,q_model_m2_s"
        )
        .unwrap();
        let mut seeds = File::create("seeds.csv").unwrap();
        writeln!(seeds,"hill,h_m,start,seed_m2_s,seed_re,accepted,q_est_m2_s,q_model_m2_s,abs_residual_m2_s,celerity_m_s").unwrap();
        for (hill, slope, h, term) in [
            (1, 0.09378848224878311, h1, rain),
            (
                195,
                0.3260345757007599,
                1.0760235743053417e-7,
                26.768220192658323,
            ),
        ] {
            let p = params(slope, 11.874844551086426, 7.789194583892822, 0.1);
            let model = |f| chezy_from_friction(f, GRAVITY_M_S2) * slope.sqrt() * depth_pow_3_2(h);
            // Pass Re directly so the equality case is actually exercised.
            for (side, r) in [
                ("below", re.next_down()),
                ("at", re),
                ("above", re.next_up()),
            ] {
                let q = r * nu;
                let skin = skin_resistance_with_rain_term(term, p.friction_coefficient_ko, r);
                let total = equivalent_friction_factor(
                    skin,
                    form_resistance_abrahams(1., h, 0.06, 0.1),
                    wave_resistance_hu_abrahams(0.1, froude_number(q, h, GRAVITY_M_S2)),
                    p.vegetation_resistance_and_derivative(h).unwrap().0,
                );
                writeln!(
                    thresholds,
                    "{hill},{h},{side},{r},{q},{skin},{total},{}",
                    model(total)
                )
                .unwrap();
            }
            let mut starts = vec![
                ("cold", 0.),
                ("below", split.next_down()),
                ("product", split),
            ];
            if hill == 195 {
                starts.push(("prior", prior));
            }
            for (start, seed) in starts {
                let result = p.alpha_q_celerity(h, seed, term);
                let q = p
                    .solve_additive_discharge(h, depth_pow_3_2(h), seed, term, slope.sqrt())
                    .unwrap()
                    .unwrap();
                let expected = model(p.equivalent_friction_local(h, q, term).unwrap().f_eq);
                let c = result
                    .as_ref()
                    .map(|v| v.celerity.to_string())
                    .unwrap_or_default();
                writeln!(
                    seeds,
                    "{hill},{h},{start},{seed},{},{},{q},{expected},{},{c}",
                    seed / nu,
                    result.is_ok(),
                    (expected - q).abs()
                )
                .unwrap();
            }
            if hill == 1 {
                let mut sweep = File::create("sweep.csv").unwrap();
                writeln!(sweep, "depth_mm,rising_q,rising_c,falling_q,falling_c").unwrap();
                // Same 0.01 mm grid both ways. Only the previous solution changes.
                let walk = |inc: bool| {
                    let mut q = 0.;
                    let mut path = Vec::new();
                    for i in 400..=600 {
                        let depth = f64::from(if inc { i } else { 1000 - i }) / 100000.;
                        let v = p.alpha_q_celerity(depth, q, term).unwrap();
                        q = v.q;
                        path.push((q, v.celerity));
                    }
                    path
                };
                let up = walk(true);
                let down = walk(false);
                for (i, ((uq, uc), (dq, dc))) in up.iter().zip(down.iter().rev()).enumerate() {
                    writeln!(sweep, "{},{uq},{uc},{dq},{dc}", (400 + i) as f64 / 100.).unwrap();
                }
            }
        }
    }
}
fn main() {
    hydraulics::run()
}

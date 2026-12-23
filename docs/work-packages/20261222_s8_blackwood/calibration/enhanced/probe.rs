// Independent frozen-depth probes in scratch, no model driver.
#![allow(dead_code)]
mod friction;
mod hydraulics {
    include!("hydraulics.rs");
    pub fn compare() {
        use std::io::BufRead;
        println!(
            "event,hill,ofe,slope,lai,height,forest_alpha,cover,h_m,f_skin,f_form,f_wave,f_veg,f_total,alpha,q_m2_s,re,seed_q_m2_s"
        );
        let term = skin_rain_term(20. / 3.6e6);
        for line in std::io::stdin().lock().lines() {
            let line = line.unwrap();
            let mut v = line.split_whitespace();
            let (event, hill, ofe) = (v.next().unwrap(), v.next().unwrap(), v.next().unwrap());
            let a = v
                .map(|x| x.parse::<f32>().unwrap() as f64)
                .collect::<Vec<_>>();
            let (s, l, hc, forest) = (a[0], a[1], a[2], a[3]);
            for cover in [0.1, 0.2, 0.6] {
                let p = params(s, l, hc, cover);
                for h in [0.0001, 0.001, 0.005, 0.010] {
                    let x = p.alpha_q_celerity(h, 0., term).unwrap();
                    let y = p
                        .alpha_q_celerity(
                            h,
                            SKIN_REGIME_REYNOLDS_THRESHOLD * KINEMATIC_VISCOSITY_M2_S,
                            term,
                        )
                        .unwrap();
                    let re = x.q / KINEMATIC_VISCOSITY_M2_S;
                    let fs = skin_resistance_with_rain_term(term, p.friction_coefficient_ko, re);
                    let ff = form_resistance_abrahams(
                        p.drag_coefficient,
                        h,
                        p.element_tip_height_m,
                        cover,
                    );
                    let fw =
                        wave_resistance_hu_abrahams(cover, froude_number(x.q, h, GRAVITY_M_S2));
                    let fv = p.vegetation_resistance_and_derivative(h).unwrap().0;
                    let f = equivalent_friction_factor(fs, ff, fw, fv);
                    println!(
                        "{event},{hill},{ofe},{s},{l},{hc},{forest},{cover},{h},{fs},{ff},{fw},{fv},{f},{},{},{re},{}",
                        x.alpha, x.q, y.q
                    );
                }
            }
        }
    }
    // H1 OFE 2, Jan 1 1997. Check each side independently of the Newton iteration.
    fn regime_roots() {
        let p = params(
            0.09378848224878311,
            11.874844551086426,
            7.789194583892822,
            0.1,
        );
        let h = 0.005;
        let term = skin_rain_term(20. / 3.6e6);
        let threshold = SKIN_REGIME_REYNOLDS_THRESHOLD * KINEMATIC_VISCOSITY_M2_S;
        let residual = |q| {
            chezy_from_friction(
                p.equivalent_friction_local(h, q, term).unwrap().f_eq,
                GRAVITY_M_S2,
            ) * p.slope.sqrt()
                * depth_pow_3_2(h)
                - q
        };
        for (seed, mut low, mut high) in [
            (0., threshold / 2., threshold.next_down()),
            (threshold, threshold.next_up(), threshold * 2.),
        ] {
            assert!(residual(low) > 0. && residual(high) < 0.);
            while low.next_up() < high {
                let mid = (low + high) / 2.;
                if residual(mid) > 0. {
                    low = mid;
                } else {
                    high = mid;
                }
            }
            let q = p.alpha_q_celerity(h, seed, term).unwrap().q;
            println!(
                "H1/2 seed {seed:e} root bracket {low:e} {high:e} Newton {q:e} Re {} residual {:e}",
                q / KINEMATIC_VISCOSITY_M2_S,
                residual(q)
            );
            assert!((q - high).abs() <= ALPHA_NEWTON_REL_TOL * q);
        }
    }
    pub fn check() {
        regime_roots();
        // The unmodified Newton loop uses a clipped log step and an eight-iteration budget.
        let p = params(
            0.3260345757007599,
            11.874844551086426,
            7.789194583892822,
            0.1,
        );
        let h = 1.0760235743053417e-7;
        let seed = 7.28529955823773e-10;
        let term = 26.768220192658323;
        assert!(p.alpha_q_celerity(h, seed, term).is_err());
        let q8 = p
            .solve_additive_discharge(h, depth_pow_3_2(h), seed, term, p.slope.sqrt())
            .unwrap()
            .unwrap();
        let q_model = |q| {
            chezy_from_friction(
                p.equivalent_friction_local(h, q, term).unwrap().f_eq,
                GRAVITY_M_S2,
            ) * p.slope.sqrt()
                * depth_pow_3_2(h)
        };
        println!(
            "prior after 8 iterations {q8:e}, next model value {:e}",
            q_model(q8)
        );
        assert!((q8 - q_model(q8)).abs() > ALPHA_NEWTON_ABS_TOL_M2_S);
        let q = p.alpha_q_celerity(h, 0., term).unwrap().q;
        let mut low = 0.0f64;
        let mut high =
            8. * GRAVITY_M_S2 * p.slope * h.powi(3) / ((term + 500.) * KINEMATIC_VISCOSITY_M2_S);
        while low.next_up() < high {
            let x = (low + high) / 2.;
            if q_model(x) > x {
                low = x;
            } else {
                high = x;
            }
        }
        println!("independent laminar root bracket {low:e} {high:e}");
        assert!((q - high).abs() <= ALPHA_NEWTON_ABS_TOL_M2_S);
        println!("H195 cold start {q:e} m2/s");
        for r in [1000f64.next_down(), 1000., 1000f64.next_up()] {
            println!(
                "Re={r:?} f_skin={}",
                skin_resistance_with_rain_term(term, 500., r)
            );
        }
        // Independent check around the two branch thresholds.
        for f in [0.5f64.next_down(), 0.5, 0.5f64.next_up()] {
            println!("Fr={f:?} f_wave={}", wave_resistance_hu_abrahams(0.2, f));
        }
    }
}
fn main() {
    if std::env::args().len() == 1 {
        hydraulics::check()
    } else {
        hydraulics::compare()
    }
}

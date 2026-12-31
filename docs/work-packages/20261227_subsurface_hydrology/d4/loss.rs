// W is signed liquid relative to the mobile threshold. Negative W must
// fill before either loss starts. Input and capacities are depths/hour.
pub fn losses(
    mut w: f64,
    input: f64,
    mut dt: f64,
    kv: f64,
    kh: f64,
    v_max: f64,
    h_max: f64,
) -> (f64, f64) {
    if w < 0.0 {
        if w + input * dt <= 0.0 {
            return (0., 0.);
        }
        dt += w / input;
        w = 0.;
    }
    let mut v = 0.;
    let mut h = 0.;
    let cut = |k: f64, c: f64| if k > 0. { c / k } else { f64::INFINITY };
    let a = cut(kv, v_max);
    let b = cut(kh, h_max);
    let rising = input > (kv * w).min(v_max) + (kh * w).min(h_max);
    // Monotone trajectory. Each cap can be crossed at most once.
    for _ in 0..3 {
        let capped = |x: f64| w > x || (w == x && rising);
        let (dv, cv) = if capped(a) { (0., v_max) } else { (kv, 0.) };
        let (dh, ch) = if capped(b) { (0., h_max) } else { (kh, 0.) };
        let slope = dv + dh;
        let net = input - cv - ch;
        let speed = net - slope * w;
        let mut boundary = if rising {
            f64::INFINITY
        } else {
            f64::NEG_INFINITY
        };
        for x in [a, b] {
            if rising && x > w {
                boundary = boundary.min(x)
            }
            if !rising && x < w {
                boundary = boundary.max(x)
            }
        }
        let mut t = dt;
        if boundary.is_finite() && speed != 0. {
            let tangent = (boundary - w) / speed;
            if tangent >= 0. && tangent < dt && slope * tangent < 1. {
                t = if slope == 0. {
                    tangent
                } else {
                    -(-slope * tangent).ln_1p() / slope
                }
                .min(dt);
            }
        }
        if slope > 0. {
            let x = slope * t;
            let removed = -(-x).exp_m1();
            // Terms through x^3. First omitted term <= x^4/120.
            let from_input = if x < (60. * f64::EPSILON).cbrt() {
                x * (0.5 + x * (-1. / 6. + x / 24.))
            } else {
                1. - removed / x
            };
            let loss = w * removed + net * t * from_input;
            v += loss * (dv / slope);
            h += loss * (dh / slope);
        }
        v += cv * t;
        h += ch * t;
        if t == dt {
            break;
        }
        dt -= t;
        w = boundary;
    }
    (v, h)
}

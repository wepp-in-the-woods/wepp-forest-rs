//! Forest src/portable_math.c. Evaluate the intrinsic in double precision
//! and round back to REAL before the next operation.
pub(crate) fn pow(x: f32, y: f32) -> f32 {
    f64::from(x).powf(f64::from(y)) as f32
}
pub(super) fn log(x: f32) -> f32 {
    f64::from(x).ln() as f32
}
pub(super) fn log10(x: f32) -> f32 {
    f64::from(x).log10() as f32
}
pub(super) fn exp(x: f32) -> f32 {
    f64::from(x).exp() as f32
}
pub(super) fn asin(x: f32) -> f32 {
    f64::from(x).asin() as f32
}
pub(super) fn atan(x: f32) -> f32 {
    f64::from(x).atan() as f32
}
pub(super) fn acos(x: f32) -> f32 {
    f64::from(x).acos() as f32
}
pub(super) fn tan(x: f32) -> f32 {
    f64::from(x).tan() as f32
}

// Forest src/deterministic_trig.for for the bounded solar angles.
fn trig(angle: f64) -> f32 {
    use std::f64::consts::{FRAC_PI_2, PI, TAU};
    let mut x = angle - (angle / TAU).round() * TAU;
    if x > FRAC_PI_2 {
        x = PI - x;
    } else if x < -FRAC_PI_2 {
        x = -PI - x;
    }
    let z = x * x;
    let mut p = 1. / 355687428096000.;
    p = -1. / 1307674368000. + z * p;
    p = 1. / 6227020800. + z * p;
    p = -1. / 39916800. + z * p;
    p = 1. / 362880. + z * p;
    p = -1. / 5040. + z * p;
    p = 1. / 120. + z * p;
    p = -1. / 6. + z * p;
    (x * (1. + z * p)) as f32
}
pub(super) fn sin(x: f32) -> f32 {
    trig(f64::from(x))
}
pub(super) fn cos(x: f32) -> f32 {
    trig(f64::from(x) + std::f64::consts::FRAC_PI_2)
}

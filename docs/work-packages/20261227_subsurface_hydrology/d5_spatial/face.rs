// Monotonized central reconstruction of the mobile depth on uniform material.
// Use a flat reconstruction at the boundary or a change in contact material.
pub fn face(left: f64, center: f64, right: f64, span: f64, kh: f64) -> f64 {
    let limited = |w: f64| w.clamp(0., span);
    let mid = limited(center);
    let a = mid - limited(left);
    let b = limited(right) - mid;
    if a * b <= 0. || mid == 0. {
        return kh;
    }
    let g = ((a + b).abs() / 4.).min(a.abs()).min(b.abs()).copysign(a);
    kh * ((mid + g) / mid)
}

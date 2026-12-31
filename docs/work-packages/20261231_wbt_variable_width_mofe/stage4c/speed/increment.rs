/// Scratch Green-Ampt advance. F is the existing front and g the gravitational increment (m).
#[inline]
fn increment(front: f64, suction: f64, g: f64, limit: f64) -> f64 {
    if g >= limit || g == 0. || suction <= 0. {
        return g.min(limit);
    }
    let t = front + suction;
    const REL: f64 = 1e-4;
    // Optional explicit rate shortcut.
    // A midpoint estimate is a lower bound for the increment.
    let b = 2. * front + g;
    let d = g + 4. * g * suction / (b + (b*b + 8.*g*suction).sqrt());
    if d >= limit {
        return limit;
    }
    // Bound the omitted atanh terms using a geometric series.
    if suction*d*d <= REL*6.*t*(2.*t+d)*(front+d) {
        return d;
    }
    // The first tangent from below lands on the high side. Correct
    // downward only when the direct estimate was insufficient.
    let mut v = d;
    for _ in 0..8 {
        let change = ((v - g) - suction * (v / t).ln_1p()) * ((t + v) / (front + v));
        let next = v - change;
        if change.abs() <= REL * v {
            return next.max(d).min(limit);
        }
        v = next;
    }
    let target = crate::infiltration::integral(front, suction) + g;
    (crate::infiltration::ponded_depth(target, front, suction)-front).max(d).min(limit)
}

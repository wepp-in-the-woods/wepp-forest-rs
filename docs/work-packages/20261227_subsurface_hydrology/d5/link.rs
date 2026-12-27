// Matrix rows give received fractions of one donor volume.
type Bin = [f64; 10];
fn overlap(src: Bin, dst: Bin) -> [Bin; 10] {
    let mut map = [[0.; 10]; 10];
    let last = dst.iter().rposition(|&z| z > 0.).unwrap();
    let mut a = 0.;
    for (i, d) in src.into_iter().enumerate() {
        if d == 0. {
            break;
        }
        let mut b = 0.;
        let mut left = 1_f64;
        for (j, e) in dst.into_iter().enumerate().take(last) {
            let f = (((a + d).min(b + e) - a.max(b)) / d).clamp(0., left);
            map[i][j] = f;
            left -= f;
            b += e;
        }
        map[i][last] = left;
        a += d;
    }
    map
}
fn credit(volumes: Bin, map: &[Bin; 10], area: f64) -> Bin {
    let mut result = [0.; 10];
    for (v, row) in volumes.into_iter().zip(map) {
        if v != 0. {
            for (x, f) in result.iter_mut().zip(row) {
                *x += v / area * f;
            }
        }
    }
    result
}

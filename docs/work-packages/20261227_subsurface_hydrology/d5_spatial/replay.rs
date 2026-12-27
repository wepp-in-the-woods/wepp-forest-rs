// Matched-input diagnostic. C ABI only for contiguous NumPy buffers in isolate.py.
include!("../d4/loss.rs");
include!("face.rs");
const Z: usize = 6;
type Row = [f64; Z];
type Frames = [Row; 12];
type Output = [Row; 7];
#[unsafe(no_mangle)]
pub unsafe extern "C" fn replay(
    data: *const Frames,
    result: *mut Output,
    n: usize,
    hours: usize,
    steps: usize,
    mode: u32,
    method: u32,
) {
    let inputs = unsafe { std::slice::from_raw_parts(data, n * hours) };
    let history = unsafe { std::slice::from_raw_parts_mut(result, n * hours) };
    let mut state: Vec<Row> = inputs[..n].iter().map(|p| p[0]).collect();
    let mut entered = vec![0.; n];
    let dt = 1. / steps as f64;
    let mut slopes = vec![[0.; Z]; n];
    for (time, (rows, out)) in inputs
        .chunks_exact(n)
        .zip(history.chunks_exact_mut(n))
        .enumerate()
    {
        let mut carry = vec![[0.; Z]; n];
        for (i, f) in rows.iter().enumerate() {
            if time % 24 == 0 {
                entered[i] = 0.;
            }
            entered[i] += f[10][0];
            for z in 0..Z {
                if time > 0 {
                    let change = f[7][z].max(-state[i][z]);
                    state[i][z] += change;
                    out[i][5][z] = change;
                }
            }
        }
        let opening = state.clone();
        for _ in 0..steps {
            // All reconstructed faces see the same opening snapshot.
            for (i, f) in rows.iter().enumerate() {
                for z in 0..Z {
                    let k = f[4][z];
                    let same = |j: usize| (1..=6).all(|a| f[a][z] == rows[j][a][z]);
                    slopes[i][z] = if method != 0
                        && k > 0.
                        && i > 0
                        && i + 1 < n
                        && same(i - 1)
                        && same(i + 1)
                    {
                        let mobile = |j: usize| state[j][z] - f[1][z];
                        face(mobile(i - 1), mobile(i), mobile(i + 1), f[6][z] / k, k)
                    } else {
                        k
                    };
                }
            }
            let mut arriving = [0.; Z];
            for (i, f) in rows.iter().enumerate() {
                let s = &mut state[i];
                let [_, guard, room, kv, _, v, h, _, _, _, external, _] = *f;
                let kh = slopes[i];
                let mut supply = arriving;
                supply[0] += external[0] / 2.;
                supply[1] += external[0] / 2.;
                let mut caps = [0.; Z];
                let mut allowed = f64::INFINITY;
                if (1..=3).contains(&mode) {
                    for z in (0..Z).rev() {
                        let w = (s[z] - guard[z]).max(0.);
                        caps[z] = v[z].min(allowed);
                        allowed = ((room[z] - s[z]) / dt
                            + (kv[z] * w).min(caps[z])
                            + (kh[z] * w).min(h[z])
                            - supply[z])
                            .max(0.);
                    }
                }
                let mut down = 0.;
                for z in 0..Z {
                    let (q, r) = losses(
                        s[z] - guard[z],
                        supply[z] + down / dt,
                        dt,
                        if (1..=3).contains(&mode) { kv[z] } else { 0. },
                        kh[z],
                        caps[z],
                        h[z],
                    );
                    let change = (supply[z] * dt + down - r - q) - carry[i][z];
                    let next = s[z] + change;
                    carry[i][z] = (next - s[z]) - change;
                    s[z] = next;
                    assert!(next >= 0.);
                    out[i][1][z] += r;
                    out[i][2][z] += q;
                    arriving[z] = r / dt;
                    down = q;
                }
            }
        }
        for (i, f) in rows.iter().enumerate() {
            let s = &mut state[i];
            let [_, _, room, _, _, _, _, _, evap, roots, _, ul] = *f;
            let o = &mut out[i];
            if (2..=3).contains(&mode) {
                for z in 0..Z {
                    let e = evap[z].min(s[z]);
                    s[z] -= e;
                    o[3][z] = e;
                }
            }
            for z in (1..Z).rev() {
                let limit = if entered[i] > 1e-6 {
                    room[z]
                } else {
                    room[z].max(opening[i][z]).min(ul[z])
                };
                if s[z] > limit {
                    o[4][z] = s[z] - limit;
                    s[z - 1] += o[4][z];
                    s[z] = limit;
                }
            }
            if s[0] - room[0] > 1e-6 {
                o[4][0] = s[0] - room[0];
                s[0] = room[0];
            }
            if (2..=3).contains(&mode) && time % 24 == 23 {
                let mut used = 0.;
                for z in 0..Z {
                    // SWU targets from observed demand and rooted depths.
                    let mut draw;
                    if mode == 2 {
                        draw = roots[z];
                    } else {
                        draw = f[9][z] - used;
                        let limit = 0.1 * ul[z];
                        if s[z] < limit {
                            draw = draw * s[z] / limit;
                        }
                    }
                    draw = draw.min(s[z]);
                    if draw < 1e-10 {
                        draw = 0.;
                    }
                    used += draw;
                    s[z] -= draw;
                    o[6][z] = draw;
                }
            }
            o[0] = *s;
        }
    }
}

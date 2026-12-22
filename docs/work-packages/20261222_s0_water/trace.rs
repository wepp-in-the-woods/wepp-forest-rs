use std::hash::{DefaultHasher, Hasher};
#[derive(Default)]
struct Trail {
    hash: DefaultHasher,
    counts: [u64; 7],
}
thread_local! { static TRACE:std::cell::RefCell<Trail>=Default::default(); }
pub(super) fn bump(i: usize) {
    TRACE.with_borrow_mut(|v| v.counts[i] += 1);
}
pub(super) fn values(a: &[f64]) {
    TRACE.with_borrow_mut(|v| {
        for x in a {
            v.hash.write_u64(x.to_bits());
        }
    });
}
pub(super) fn packets(open: Arrival, rows: &[Arrival]) {
    values(&[rows.len() as f64]);
    for a in std::iter::once(&open).chain(rows) {
        assert!(a.direct_m3 >= 0. && a.return_m3 >= 0.);
        values(&[a.at_s, a.direct_m3, a.return_m3]);
    }
    TRACE.with_borrow_mut(|v| v.counts[6] += rows.len() as u64);
}
fn watch(cells: &[Ponding], strips: &[Strip], room: &[f64], step: f64, out: f64) {
    TRACE.with_borrow_mut(|v| {
        v.counts[4] += 1;
        v.counts[5] += cells.len() as u64;
        for x in [step, out] {
            v.hash.write_u64(x.to_bits());
        }
        for ((c, s), r) in cells.iter().zip(strips).zip(room) {
            v.hash.write_u8(c.ponded as u8);
            for x in [
                c.front_m,
                c.mobile_m,
                c.retained_m,
                s.spill,
                s.mobile,
                s.out,
                *r,
            ] {
                assert!(x >= 0. && x.is_finite());
                v.hash.write_u64(x.to_bits());
            }
        }
    });
}
pub(super) fn finish() {
    TRACE.with_borrow(|v| eprintln!("TRACE {} {:?}", v.hash.finish(), v.counts));
}

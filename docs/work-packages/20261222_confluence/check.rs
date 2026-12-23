// Included in channel_storage.rs in scratch only. Observe after all workers join.
pub(in crate::channel) fn check_join(
    year: i32,
    j: u16,
    day: usize,
    passes: &crate::pass_store::PassStore,
    reaches: &[ChannelState],
    results: &[OnceLock<RoutedDay>],
    previous: &mut [(f32, f64); 3],
) {
    let r = [0, 1, 2].map(|i| results[i].get().unwrap());
    let h = [0, 1].map(|i| passes.inflow(i, day));
    let histories = r.map(|d| d.intervals.as_ref().unwrap().history.as_ref().unwrap());
    let reads = [0, 1].map(|i| {
        h[i].intervals
            .map_or(0., |a| a.iter().map(|v| v[0]).sum::<f64>())
    });
    let sec = f64::from(DT);
    // Both groundwater files use 1 ha. Headwaters either both pass or both hold.
    let eligible = reaches[0].area >= 10000.;
    assert_eq!(eligible, reaches[1].area >= 10000.);
    assert!(reaches[2].area >= 10000.);
    let base = [h[0].base, h[1].base];
    let admitted = if eligible {
        [base[0], base[1], 0.]
    } else {
        [0., 0., base[0] + base[1]]
    };
    let mut source = [0.; 3];
    let mut exchange = [0.; 3];
    let mut sent = [0.; 3];
    let mut kg = [0.; 3];
    let mut overlap = 0;
    let mut max_step = 0_f64;
    let mut max_join = 0_f64;
    let mut worst = (0, 0., 0.);
    for m in 0..3 {
        let grid = reaches[m].reach.interval.as_ref().unwrap();
        assert_eq!(r[m].admitted_base, admitted[m], "{year}/{j} {m}");
        assert_eq!((r[m].out[0], grid.opening), previous[m]);
        assert_eq!(histories[m].observed.len(), N);
        for i in 0..N {
            let (input, output) = histories[m].observed[i];
            let mut expected = [Load::default(); 5];
            let amount = if m < 2 {
                let row = h[m].intervals.map_or([0.; 6], |a| a[i]);
                for k in 0..5 {
                    expected[k].hill = row[k + 1];
                }
                let fast = if reads[m] > 0. {
                    (f64::from(h[m].surface) * row[0] / reads[m] / sec) as f32
                } else {
                    0.
                };
                sec * f64::from(fast + (h[m].lateral + admitted[m]) / 86400.)
            } else {
                let left = histories[0].observed[i].1;
                let right = histories[1].observed[i].1;
                for k in 0..5 {
                    expected[k] = left[k];
                    expected[k].add(right[k]);
                }
                if left.iter().any(|v| v.total() > 0.) && right.iter().any(|v| v.total() > 0.) {
                    overlap += 1;
                }
                let rate = |t: usize| f64::from(r[0].out[t] + r[1].out[t]);
                let separate = |t: usize| f64::from(r[0].out[t]) + f64::from(r[1].out[t]);
                let exact = 0.5 * sec * (separate(i) + separate(i + 1));
                let rounded = 0.5 * sec * (rate(i) + rate(i + 1));
                let err = (exact - rounded).abs();
                assert!(
                    err <= f64::from(f32::EPSILON) * exact + sec * f64::from(f32::from_bits(1))
                );
                if err > max_join {
                    max_join = err;
                    worst = (i + 1, exact, rounded);
                }
                sec * (0.5 * (rate(i) + rate(i + 1)) + f64::from(admitted[m] / 86400.))
            };
            assert_eq!(
                input,
                expected,
                "{year}/{j} element {} slot {}",
                m + 3,
                i + 1
            );
            assert!(output.iter().all(|v| v.valid()));
            assert_eq!(r[m].observed[i], amount);
            let local = r[m].flux.exchange_m3[i];
            assert_eq!(grid.supplied[i], amount + local);
            let start = if i == 0 {
                grid.opening
            } else {
                grid.storage[i - 1]
            };
            let q = r[m].out[i + 1];
            let out = sec * 0.5 * (f64::from(r[m].out[i]) + f64::from(q));
            let available = start + grid.supplied[i];
            let err = (available - (out + grid.storage[i])).abs();
            assert!(
                q >= 0.
                    && grid.storage[i] >= 0.
                    && grid.supplied[i] >= 0.
                    && err <= 4. * f64::EPSILON * available
            );
            max_step = max_step.max(err);
            source[m] += amount;
            exchange[m] += local;
            sent[m] += out;
            kg[m] += output.iter().map(|v| v.total()).sum::<f64>();
        }
        previous[m] = (r[m].out[N], grid.storage[N - 1]);
    }
    // Arrays use head 1, head 2, receiving reach order.
    eprintln!(
        "JOIN {year} {j} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {:?} {overlap} {max_step} {max_join} {} {} {}",
        [0, 1, 2].map(|i| f64::from(reaches[i].area)),
        base.map(f64::from),
        admitted.map(f64::from),
        source,
        exchange,
        sent,
        kg,
        r.map(|d| f64::from(d.out[0])),
        previous.map(|p| f64::from(p.0)),
        previous.map(|p| p.1),
        [0, 1, 2].map(|i| reaches[i].loose.as_ref().unwrap().cut_kg),
        worst.0,
        worst.1,
        worst.2
    );
}

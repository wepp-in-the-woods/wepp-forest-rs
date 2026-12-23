// Compiled only in the scratch copy of channel_storage.rs.
pub(in crate::channel) fn check_join(
    year: i32,
    j: u16,
    day: usize,
    passes: &crate::pass_store::PassStore,
    channels: &[ChannelState],
    results: &[OnceLock<RoutedDay>],
    previous: &mut [(f32, f64); 21],
) {
    let routed = |m: usize| results[m].get().unwrap();
    let history = |m: usize| {
        routed(m)
            .intervals
            .as_ref()
            .unwrap()
            .history
            .as_ref()
            .unwrap()
    };
    let mut held = [0_f32; 21];
    let sec = f64::from(DT);
    for (m, ch) in channels.iter().enumerate() {
        let r = routed(m);
        let g = ch.reach.interval.as_ref().unwrap();
        assert_eq!(previous[m], (r.out[0], g.opening));
        let h = ch.hills.map(|id| {
            if id == 0 {
                Hill::default()
            } else {
                passes.inflow(id as usize - 1, day)
            }
        });
        let volumes = h.each_ref().map(|v| {
            v.intervals
                .map_or(0., |a| a.iter().map(|p| p[0]).sum::<f64>())
        });
        let mut base = h.each_ref().map(|v| v.base);
        let carry = ch.parents.iter().map(|&p| held[p]).sum::<f32>();
        let local = base.iter().sum::<f32>();
        // The original gwcoeff.txt requires one hectare of contributing area.
        if ch.area < 10000. {
            held[m] = carry + local;
            base.fill(0.);
            assert_eq!(r.admitted_base, 0.);
        } else {
            assert_eq!(r.admitted_base, local + carry);
            base[2] += carry;
        }
        let mut added = 0.;
        let mut removed = 0.;
        let mut out = 0.;
        let mut largest = 0_f64;
        let mut inherited = 0.;
        for i in 0..N {
            let mut rates = [0_f32; 2];
            let mut expected = [Load::default(); 5];
            for s in 0..3 {
                let row = h[s].intervals.map_or([0.; 6], |a| a[i]);
                let rate = &mut rates[usize::from(s == 2)];
                if volumes[s] > 0. {
                    *rate += (f64::from(h[s].surface) * row[0] / volumes[s] / sec) as f32;
                }
                *rate += (h[s].lateral + base[s]) / 86400.;
                for k in 0..5 {
                    expected[k].hill += row[k + 1];
                    if s < 2 {
                        expected[k].side += row[k + 1];
                    }
                }
            }
            for &p in &ch.parents {
                for (dest, v) in expected.iter_mut().zip(history(p).observed[i].1) {
                    dest.add(v);
                }
            }
            let (received, sent) = history(m).observed[i];
            assert_eq!(
                received,
                expected,
                "{year}/{j} channel {} slot {}",
                m + 1,
                i + 1
            );
            assert!(sent.iter().all(|v| v.valid()));
            let upstream =
                |t: usize| f64::from(ch.parents.iter().map(|&p| routed(p).out[t]).sum::<f32>());
            let parent = (upstream(i) + upstream(i + 1)) * 0.5;
            inherited += parent * sec;
            let amount = (parent + f64::from(rates[1]) + f64::from(rates[0])) * sec;
            assert_eq!(amount, r.observed[i]);
            let net = r.flux.exchange_m3[i];
            assert_eq!(g.supplied[i], amount + net);
            added += net.max(0.);
            removed += (-net).max(0.);
            let before = if i == 0 { g.opening } else { g.storage[i - 1] };
            let discharge = sec * 0.5 * (f64::from(r.out[i]) + f64::from(r.out[i + 1]));
            let available = before + g.supplied[i];
            let err = (available - (discharge + g.storage[i])).abs();
            assert!(
                r.out[i + 1] >= 0.
                    && g.storage[i] >= 0.
                    && g.supplied[i] >= 0.
                    && err <= 4. * f64::EPSILON * available
            );
            largest = largest.max(err);
            out += discharge;
        }
        previous[m] = (r.out[N], g.storage[N - 1]);
        eprintln!(
            "NET {year} {j} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
            m + 54,
            f64::from(ch.area),
            f64::from(r.admitted_base),
            f64::from(held[m]),
            r.observed.iter().sum::<f64>(),
            inherited,
            added,
            removed,
            g.opening,
            out,
            g.storage[N - 1],
            largest,
            ch.loose.as_ref().unwrap().cut_kg,
            f64::from(r.out[0]),
            f64::from(r.out[N]),
            f64::from(r.peak)
        );
    }
    assert_eq!(held[20], 0.);
}

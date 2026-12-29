//! Check the shared shallow store against the original GW4 controls.
#[path = "groundwater/regional.rs"]
mod regional;
use regional::Aquifer;
use wepp_forest_rs::groundwater::{Balance, Reach, Stock, intervals};
fn close(a: f64, b: f64, scale: f64, ops: usize) {
    // gamma_n for sequential binary64 operations, unit roundoff = eps/2.
    let nu = ops as f64 * f64::EPSILON / 2.;
    assert!(
        (a - b).abs() <= scale * nu / (1. - nu),
        "{a} vs {b} at {scale}"
    );
}

fn step(r: &Reach, s: Stock, hill: f64) -> Balance {
    let mut day = r.open(s).unwrap();
    let local = day.local_m3();
    let slots: Vec<_> = intervals(local).collect();
    assert_eq!(slots.len(), 144);
    assert!(slots.iter().all(|v| *v >= 0.));
    assert_eq!(slots.iter().sum::<f64>(), local);
    for _ in 0..24 {
        assert_eq!(day.drain_hour(&mut 0., 0.).unwrap(), 0.);
    }
    let b = day.close(hill).unwrap();
    assert_eq!(local, s.pending() + b.spring);
    let water = s.shallow() + s.pending() + hill;
    close(
        water,
        b.closing.shallow() + b.closing.pending() + local + b.seepage,
        water,
        16,
    );
    b
}

#[test]
fn worked_example_and_restart_through_leap_year() {
    let reach = Reach::new(100., 2., 0.6, 10., 0.8).unwrap();
    let aq = Aquifer::new(500., 1. / 6.).unwrap();
    let dec = step(&reach, reach.initial(100. / 120.).unwrap(), 40.);
    let dec_aq = aq
        .advance(aq.initial(6.).unwrap(), std::slice::from_ref(&dec))
        .unwrap();
    assert_eq!(dec.closing.shallow(), 120.);
    close(dec.spring, 7.613006557123234, 10., 8);
    close(dec.seepage, 1.9032516392808085, 10., 8);
    close(dec.closing.pending(), 10.483741803595962, 140., 8);
    assert_eq!(dec_aq.gain, 1.5);
    close(dec_aq.closing, 3.4032516392808088, 4., 8);
    // GW2 restart values encode exact state bits, not presentation decimals.
    let bits = |v: f64| format!("{:016x}", v.to_bits());
    let decode = |s: &str| f64::from_bits(u64::from_str_radix(s, 16).unwrap());
    let saved = [dec.closing.shallow(), dec.closing.pending(), dec_aq.closing].map(bits);
    let [shallow, pending, regional] = saved.each_ref().map(|s| decode(s));
    // The frozen vector uses rounded decimal examples. Compare it at
    // calculation precision, then use the actual uninterrupted bits.
    let vector: serde_json::Value = serde_json::from_str(include_str!(
        "../docs/work-packages/20261228_groundwater/gw2/keys.json"
    ))
    .unwrap();
    let data = &vector["restart"]["values"];
    let start = chrono::NaiveDate::parse_from_str(data[2].as_str().unwrap(), "%F").unwrap();
    assert_eq!(start.to_string(), "2024-01-01");
    close(shallow, decode(data[3][0].as_str().unwrap()), 120., 8);
    close(pending, decode(data[4][0].as_str().unwrap()), 140., 8);
    close(regional, decode(data[5].as_str().unwrap()), 4., 8);
    let mut resumed = (reach.restore(shallow, pending).unwrap(), regional);
    let mut live = (dec.closing, dec_aq.closing);
    for (index, date) in start.iter_days().take(366).enumerate() {
        let hill = match date.to_string().as_str() {
            "2024-02-29" => 2_f64.powi(-40),
            "2024-12-31" => 2.5,
            _ => 0.,
        };
        let advance = |(s, b)| {
            let result = step(&reach, s, hill);
            let common = aq.advance(b, std::slice::from_ref(&result)).unwrap();
            (result, common)
        };
        let a = advance(live);
        let b = advance(resumed);
        assert_eq!(a, b);
        assert_eq!(live.0.pending(), if index == 0 { pending } else { 0. });
        live = (a.0.closing, a.1.closing);
        resumed = (b.0.closing, b.1.closing);
    }
}

#[test]
fn empty_exact_fill_pure_splits_and_last_day_queue() {
    for f in [0., f64::EPSILON, 0.5, 0.8, 1. - f64::EPSILON, 1.] {
        let r = Reach::new(100., 2., 0.6, 10., f).unwrap();
        let empty = r.initial(0.).unwrap();
        assert_eq!(step(&r, empty, 0.).closing, empty);
        let full = step(&r, empty, 120.);
        assert_eq!(full.closing.shallow(), 120.);
        assert_eq!(full.closing.pending(), 0.);
        let first = step(&r, r.restore(100., 0.).unwrap(), 40.);
        assert_eq!(first.spring == 0., f == 0.);
        assert_eq!(first.seepage == 0., f == 1.);
        close(
            first.spring + first.seepage,
            100. * (1. - (-0.1_f64).exp()),
            100.,
            8,
        );
        close(first.closing.pending(), 10.483741803595962, 140., 8);
        let second = step(&r, first.closing, 0.);
        assert_eq!(second.closing.pending(), 0.);
        if f == 0. {
            assert_eq!(second.spring, 0.);
        }
    }
}

#[test]
fn soil_debit_cannot_use_future_spring_release() {
    // Identical 3 mm potential over 1,000 m². Tiny turnover drains all
    // opening storage to springs, but only 1/24 has emerged by hour one.
    for (cap, fill, f, limit) in [(24., 1., 1., 1_f64), (24., 0., 1., 3.), (24., 1., 0., 3.)] {
        let r = Reach::new(100., 10., cap / 1000., 0.001, f).unwrap();
        let mut day = r.open(r.initial(fill).unwrap()).unwrap();
        let mut stock = 0.125_f32;
        let before = stock;
        let j = day.drain_hour(&mut stock, 0.003).unwrap();
        assert_eq!(j, (f64::from(before) - f64::from(stock)) * 1000.);
        let bound = limit.min(f64::from(0.003_f32) * 1000.);
        assert!(j <= bound && bound - j <= f64::from(stock.next_up() - stock) * 1000.);
        for _ in 1..24 {
            day.drain_hour(&mut stock, 0.).unwrap();
        }
        let b = day.close(0.).unwrap();
        assert_eq!(b.channel_recharge, j);
        assert_eq!(b.closing.pending(), 0.);
        assert_eq!(b.closing.shallow(), j);
    }
    // At this turnover even releasing a full day's water frees less
    // than one unit of the bed stock precision. Spill opens no space.
    let r = Reach::new(100., 10., 0.12, 1e20, 1.).unwrap();
    let mut day = r.open(r.restore(120., 10.).unwrap()).unwrap();
    let mut soil = 0.125;
    for _ in 0..24 {
        assert_eq!(day.drain_hour(&mut soil, 0.003).unwrap(), 0.);
    }
    assert_eq!(soil, 0.125);
    let b = day.close(0.).unwrap();
    assert_eq!(b.closing.pending(), 0.);
    assert_eq!(b.channel_recharge, 0.);
}

#[test]
fn each_debit_uses_remaining_capacity_and_realized_float_stock() {
    let r = Reach::new(1., 1., 24., 0.001, 1.).unwrap();
    let mut d = r.open(r.initial(1.).unwrap()).unwrap();
    let mut stock = 100.;
    for _ in 0..24 {
        assert_eq!(d.drain_hour(&mut stock, 3.).unwrap(), 1.);
    }
    assert_eq!(stock, 76.);
    assert!(d.drain_hour(&mut stock, 1.).is_err());
    assert_eq!(stock, 76.);
    let b = d.close(0.).unwrap();
    assert_eq!(b.channel_recharge, 24.);
    assert_eq!(b.closing.shallow(), 24.);
    assert_eq!(b.closing.pending(), 0.);
}

#[test]
fn shared_aquifer_tributaries_and_proportional_subdivision() {
    let aq = Aquifer::new(1000., 0.01).unwrap();
    let mut b = aq.initial(0.).unwrap();
    let a = Reach::new(60., 2., 1., 10., 0.8).unwrap();
    let c = Reach::new(40., 2., 1., 10., 0.8).unwrap();
    let whole = Reach::new(100., 2., 1., 10., 0.8).unwrap();
    let mut s = whole.initial(0.75).unwrap();
    let mut upstream = [a.initial(0.75).unwrap(), c.initial(0.75).unwrap()];
    for day in 0..120 {
        let hill = if day < 60 { 30. } else { 0. };
        let all = step(&whole, s, hill);
        let pair = [
            step(&a, upstream[0], 0.6 * hill),
            step(&c, upstream[1], 0.4 * hill),
        ];
        let one = aq.advance(b, std::slice::from_ref(&all)).unwrap();
        let both = aq.advance(b, &pair).unwrap();
        assert_eq!(both, aq.advance(b, &pair).unwrap());
        if day == 0 {
            assert_eq!(both.gain, 0.);
            assert!(both.closing > 0.);
        }
        let [left, right] = &pair;
        for (x, y) in [
            (one.seepage, both.seepage),
            (one.closing, both.closing),
            (all.spring, left.spring + right.spring),
            (
                all.closing.shallow(),
                left.closing.shallow() + right.closing.shallow(),
            ),
            (
                all.closing.pending(),
                left.closing.pending() + right.closing.pending(),
            ),
        ] {
            close(x, y, 200., (day + 1) * 16);
        }
        upstream = [left.closing, right.closing];
        s = all.closing;
        b = both.closing;
    }
}

#[test]
fn sustained_input_and_exact_free_recession() {
    let r = Reach::new(100., 2., 1., 10., 1.).unwrap();
    let aq = Aquifer::new(1000., 0.01).unwrap();
    let mut s = r.initial(0.).unwrap();
    let mut b = aq.initial(10.).unwrap();
    for i in 1..=365 {
        let d = step(&r, s, 5.);
        s = d.closing;
        let expected = 5. * (1. - (-(i as f64) / 10.).exp()) / (1. - (-0.1_f64).exp());
        close(s.shallow(), expected, expected, i * 8 + 8);
        let regional = aq.advance(b, &[d]).unwrap();
        b = regional.closing;
        close(b, 10. / (1. + 0.1 * i as f64), 10., i * 8);
        assert_eq!(intervals(regional.gain).sum::<f64>(), regional.gain);
    }
}

#[test]
fn reject_impossible_states_before_withdrawal() {
    for x in [0., -1., f64::NAN, f64::INFINITY] {
        assert!(Reach::new(x, 1., 1., 1., 1.).is_err());
        assert!(Reach::new(1., 1., 1., x, 1.).is_err());
        assert!(Aquifer::new(1., x).is_err());
    }
    let r = Reach::new(1., 1., 1., 1., 1.).unwrap();
    assert!(r.initial(-1.).is_err());
    assert!(r.restore(0.5, 1.).is_err());
    assert!(r.restore(1.01, 0.).is_err());
    assert!(r.restore(1., f64::NAN).is_err());
    let mut d = r.open(r.initial(0.).unwrap()).unwrap();
    let mut stock = 0.1;
    for x in [-1., 0.2, f32::NAN, f32::INFINITY] {
        assert!(d.drain_hour(&mut stock, x).is_err());
        assert_eq!(stock, 0.1);
    }
    assert!(d.close(0.).is_err());
    assert!(Aquifer::new(1., 1.).unwrap().advance(-1., &[]).is_err());
}

#[test]
fn unequal_tributaries_feed_one_regional_release_in_reach_order() {
    let aq = Aquifer::new(1000., 0.025).unwrap();
    let tributary = Reach::new(10., 1., 1., 1., 0.).unwrap();
    let other = Reach::new(25., 2., 2., 4., 0.75).unwrap();
    let first = step(&tributary, tributary.initial(1.).unwrap(), 20.);
    let second = step(&other, other.initial(0.5).unwrap(), 0.);
    let total = 10. * (1. - (-1_f64).exp()) + 12.5 * (1. - (-0.25_f64).exp());
    let result = aq.advance(40., &[first, second]).unwrap();
    assert_eq!(result.gain, 20.);
    close(result.seepage, total, 60., 12);
    close(result.closing, 20. + total, 100., 16);
    // Preserve collectively resolvable small seepage below the first
    // addend's precision, despite mixed tributary sizes.
    let burst = Reach::new(1., 1., 1., 0.001, 0.).unwrap();
    let small = 2_f64.powi(-54);
    let rows: Vec<_> = (0..=128)
        .map(|i| {
            step(
                &burst,
                burst.initial(if i == 0 { 1. } else { small }).unwrap(),
                0.,
            )
        })
        .collect();
    assert_eq!(aq.advance(0., &rows).unwrap().closing, 1. + 128. * small);
}

#[test]
fn representable_room_either_side_of_one_bed_increment() {
    // An exact binary fraction in m over 1 m². The initial hour frees
    // this much space when the entire storage drains to the aquifer.
    let start = 0.125_f32;
    let increment = f64::from(start - start.next_down());
    for (cap, expected) in [
        (increment.next_down(), 0.),
        (increment, increment),
        (increment.next_up(), increment),
    ] {
        let r = Reach::new(1., 1., cap, 0.001, 0.).unwrap();
        let mut day = r.open(r.initial(1.).unwrap()).unwrap();
        let mut liquid = start;
        let debit = day.drain_hour(&mut liquid, 0.003).unwrap();
        assert_eq!(debit, expected);
        assert_eq!(debit, f64::from(start - liquid));
        for _ in 1..24 {
            day.drain_hour(&mut liquid, 0.).unwrap();
        }
        let b = day.close(0.).unwrap();
        assert_eq!(b.closing.shallow(), expected);
        assert_eq!(b.closing.pending(), 0.);
    }
}

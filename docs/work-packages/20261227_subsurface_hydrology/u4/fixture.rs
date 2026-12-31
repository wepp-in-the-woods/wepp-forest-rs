// A three-column problem with a closed middle receiver. Measure the
// transfer against a known volume, independent of the depth credit map.
fn scenario(fixed: bool, reverse: bool, frozen: bool, late: bool) -> Vec<Vec<u64>> {
    use std::task::{Context, Waker};
    let areas = if reverse { [3., 5., 2.] } else { [5., 3., 2.] };
    let mut columns: Vec<_> = (0..3).map(|i| soil::fixture(i, reverse, frozen)).collect();
    let mut carry = [wave::Arrival::default(); 3];
    let mut surface: Vec<_> = (0..3).map(|_| wave::Wave::new(2)).collect();
    let mut prefix = Vec::new();
    let mut tied = 0;
    let mut total_return = 0.;
    let mut midnight = 0.;
    let mut peak = 0_f64;
    let stock = |cols: &[soil::Column], waves: &[wave::Wave], queue: &[wave::Arrival]| {
        (0..3)
            .map(|i| {
                let w = waves[i].mean();
                (soil::stock(&cols[i]) + w.retained_m + w.mobile_m) * areas[i] + queue[i].volume()
            })
            .sum::<f64>()
    };
    let mut residual = 0.;
    let mut advances = 0;
    for d in 0..2 {
        let opening = stock(&columns, &surface, &carry);
        let mut supply = [0.; 24];
        if d == 0 {
            supply[0] = 1. / 131072.;
            if late {
                supply[23] = supply[0];
            }
        }
        let stations: Vec<_> = (0..4).map(|_| Station::default()).collect();
        let mut tasks: Vec<_> = columns
            .iter_mut()
            .enumerate()
            .map(|(i, column)| {
                let station = &stations[i];
                let outlet = &stations[i + 1].arrivals;
                let a = areas[i];
                let room = |c: &soil::Column| {
                    c.layers
                        .iter()
                        .take(2)
                        .map(|l| (f64::from(l.ul) - l.ice - l.st).max(0.))
                        .sum::<f64>()
                };
                let initial = room(column);
                let rates = if i == 0 { supply } else { [0.; 24] };
                let plane = crate::event::ponding::Plane {
                    ks: if i == 2 { 1e-6 } else { 0. },
                    percolation: 0.,
                    suction: 0.05,
                    depression: 0.,
                    length: 1.,
                    alpha: 0.1,
                };
                let wave = Routing::begin(
                    surface[i].clone(),
                    plane,
                    initial,
                    hourly::Forcing::MeltRates(&rates),
                    rates.iter().sum::<f64>() * 3600.,
                    a,
                    carry[i],
                    fixed,
                );
                let mut entered = 0.;
                let post = async move |h: usize, packet: Receipt| {
                    let input = packet.depth_on(a);
                    // The common-footprint path must preserve the exact
                    // debit. Independently test its conversion to a
                    // different receiving area without applying it twice.
                    let other = areas[(i + 1) % 3];
                    assert_eq!(packet.entry_m3, input * a);
                    let converted = packet.depth_on(other) * other;
                    assert!(
                        (converted - packet.entry_m3).abs()
                            <= f64::EPSILON * (converted + packet.entry_m3)
                    );
                    entered += input;
                    column.prepare_hour(0.25, 1.);
                    let basal = exchange(station, column, input, a, None, h).await;
                    assert_eq!(basal, 0.);
                    let flux = column.drain_link(&mut [0.; 10], entered, 0.25, 1., None);
                    send_return(outlet, h, flux.1 * a);
                    let mut book = station.book.borrow_mut();
                    let f = &mut book.hours[h];
                    f.lateral = flux.0 * a;
                    f.returned = flux.1 * a;
                    f.closing = soil::stock(column) * a;
                    room(column)
                };
                Box::pin(route_hours(wave, initial, station, outlet, carry[i], post))
            })
            .collect();
        let mut ctx = Context::from_waker(Waker::noop());
        for _ in 0..24 {
            for task in &mut tasks {
                assert!(task.as_mut().poll(&mut ctx).is_pending());
            }
            let mut held: Vec<_> = stations[..3].iter().map(|s| s.soil.borrow_mut()).collect();
            let mut line: Vec<_> = held.iter_mut().map(|v| &mut **v).collect();
            soil::sweep(&mut line, 8, true, true);
        }
        for (i, mut task) in tasks.into_iter().enumerate() {
            let std::task::Poll::Ready((day, _, _, _)) = task.as_mut().poll(&mut ctx) else {
                panic!("extra barrier")
            };
            surface[i] = day.closing;
            carry[i] = day.transit;
        }
        let toe = stations[3]
            .arrivals
            .take()
            .iter()
            .map(|p| p.volume())
            .sum::<f64>();
        let water = opening + areas[0] * supply.iter().sum::<f64>() * 3600.;
        let gap = water - toe - stock(&columns, &surface, &carry);
        let mut steps = 0;
        for h in 0..24 {
            let [a, b, c] = std::array::from_fn(|i| stations[i].book.borrow().hours[h]);
            let scale = a.closing + b.closing + c.closing;
            let tol = (24 * 8 + 8) as f64 * f64::EPSILON * scale;
            assert_eq!(b.surface.room, 0.);
            assert!(a.lateral > 0. && b.returned > 0.);
            assert!((a.lateral - b.returned).abs() <= tol);
            assert_eq!(b.lateral, 0.);
            if d == 0 && h == 0 {
                assert_eq!(c.surface.received_return, 0.);
            }
            if h > 0 {
                assert_eq!(
                    c.surface.received_return,
                    stations[1].book.borrow().hours[h - 1].returned
                );
            }
            if d == 1 && h == 0 {
                assert_eq!(c.surface.received_return, midnight);
            }
            tied += usize::from(c.surface.tied);
            peak = peak.max((a.lateral - b.returned).abs());
            total_return += b.returned;
            for f in [a, b, c] {
                let p = f.surface;
                steps += p.steps;
                if d == 0 && h < 23 {
                    prefix.push(
                        [
                            p.local,
                            p.received,
                            p.received_return,
                            p.entry_m3,
                            p.direct,
                            p.close,
                            f.lateral,
                            f.returned,
                            f.closing,
                        ]
                        .map(f64::to_bits)
                        .to_vec(),
                    );
                }
            }
        }
        midnight = stations[1].book.borrow().hours[23].returned;
        assert_eq!(carry[2].return_m3, midnight);
        assert!(gap.abs() <= (steps + 24 * 8 * 3) as f64 * f64::EPSILON * water);
        residual += gap;
        advances += steps;
    }
    assert!(tied > 0);
    println!(
        "{fixed},{reverse},{frozen},{late},{advances},{tied},{total_return},{midnight},{peak},{residual}"
    );
    prefix
}
pub(crate) fn cases() {
    println!(
        "fixed,reverse,frozen,late,steps,ties,return_m3,closing_return_m3,worst_transfer_m3,drift_m3"
    );
    for fixed in [false, true] {
        for reverse in [false, true] {
            for frozen in [false, true] {
                let dry = scenario(fixed, reverse, frozen, false);
                let pulse = scenario(fixed, reverse, frozen, true);
                assert_eq!(dry, pulse);
            }
        }
    }
}

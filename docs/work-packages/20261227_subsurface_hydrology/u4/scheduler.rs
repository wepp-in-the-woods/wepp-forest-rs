use hourly::live::{Receipt, Routing};

#[derive(Default, Clone, Copy)]
struct Frame {
    surface: Receipt,
    opening: f64,
    closing: f64,
    ice: f64,
    incoming: f64,
    lateral: f64,
    basal: f64,
    returned: f64,
    evaporation: f64,
    uptake: f64,
}
#[derive(Default)]
struct Journal {
    hours: [Frame; 24],
    carry: wave::Arrival,
    transit: wave::Arrival,
}

// Each column is polled once per interval, upslope first. The existing
// D6 barrier runs one synchronized soil sweep after the final submission.
async fn route_hours(
    mut wave: Routing,
    mut room: f64,
    station: &Station,
    outlet: &RefCell<Vec<wave::Arrival>>,
    carry: wave::Arrival,
    mut post: impl AsyncFnMut(usize, Receipt) -> f64,
) -> (hourly::Timed, Vec<crate::event::Row>, f32, f32) {
    station.book.borrow_mut().carry = carry;
    for h in 0..24 {
        let batch = station.arrivals.take();
        let (accepted, sent) = wave.advance(h, room, &batch);
        outlet.borrow_mut().extend_from_slice(sent);
        station.book.borrow_mut().hours[h].surface = accepted;
        room = post(h, accepted).await;
    }
    let result = wave.finish(&station.arrivals.take());
    station.book.borrow_mut().transit = result.0.transit;
    result
}

#[derive(Default, Clone, Copy)]
struct Check {
    worst: f64,
    drift: f64,
    at: (i32, i32, usize, usize),
}
impl Check {
    fn close(&mut self, name: &str, id: (i32, i32, usize, usize), a: f64, b: f64, n: usize) {
        let r = a - b;
        let bound = (a.abs() + b.abs()) * f64::EPSILON * n as f64;
        assert!(
            r.abs() <= bound,
            "{name} {id:?} {a} - {b} = {r} bound {bound}"
        );
        self.drift += r;
        if r.abs() > self.worst.abs() {
            self.worst = r;
            self.at = id;
        }
    }
}

#[derive(Default)]
struct Exchanges {
    surface: Check,
    soil: Check,
    queue: Check,
    lateral: Check,
    consumer: Check,
    n: usize,
    ice: usize,
    full: usize,
    mixed: usize,
    ties: usize,
    carries: usize,
    steps: usize,
    prior: Vec<wave::Arrival>,
}
impl Exchanges {
    fn verify(&mut self, y: i32, j: i32, stations: &[Station], days: &[Daily], last: bool) {
        self.prior.resize(days.len(), wave::Arrival::default());
        let mut direct = [0.; 24];
        let mut returned = [0.; 24];
        let mut lateral = [0.; 24];
        for (x, day) in days.iter().enumerate() {
            let book = stations[x].book.borrow();
            assert_eq!(self.prior[x], book.carry);
            self.prior[x] = book.transit;
            self.carries += usize::from(book.transit.volume() > 0.);
            let mut pending = book.carry.direct_m3;
            let mut ret = book.carry.return_m3;
            for (h, f) in book.hours.iter().enumerate() {
                let id = (y, j, x + 1, h + 1);
                let p = f.surface;
                assert!(p.area > 0. && p.entry_m3 >= 0. && p.room >= 0.);
                let ops = (p.steps + 1) * (p.strips + 32) + p.arrivals + 60;
                self.surface.close(
                    "surface",
                    id,
                    p.opening + p.local + p.received + p.received_return,
                    p.entry_m3 + p.direct + p.close,
                    ops,
                );
                self.queue.close(
                    "direct",
                    id,
                    direct[h] + pending,
                    p.received + p.retained_packet,
                    p.arrivals + 3,
                );
                assert_eq!(p.received_return, ret, "return at {id:?}");
                pending = p.retained_packet;
                ret = returned[h];
                self.lateral
                    .close("lateral", id, lateral[h], f.incoming, 8 * (10 + 3));
                self.soil.close(
                    "soil",
                    id,
                    f.opening + p.entry_m3 + f.incoming,
                    f.closing + f.lateral + f.basal + f.returned + f.evaporation + f.uptake,
                    24 * 8 + 8,
                );
                let bins = day.flow.as_ref().unwrap();
                self.consumer
                    .close("direct bin", id, p.direct, bins.u4_direct(h) * p.area, ops);
                self.consumer.close(
                    "total bin",
                    id,
                    p.direct + f.returned,
                    bins.water[h] * p.area,
                    ops,
                );
                assert_eq!(day.history.as_ref().unwrap().returns_m3[h], f.returned);
                self.n += 1;
                self.ice += usize::from(f.ice > 0.);
                self.full += usize::from(p.room == 0.);
                self.mixed += usize::from(p.received > 0. && p.received_return > 0.);
                self.ties += usize::from(p.tied);
                self.steps += p.steps;
                if selected(y, j) {
                    eprintln!(
                        "LIVE,{y},{j},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                        x + 1,
                        h + 1,
                        p.area,
                        p.room,
                        p.opening,
                        p.local,
                        p.received,
                        p.received_return,
                        p.entry_m3,
                        p.direct,
                        p.close,
                        pending,
                        f.opening,
                        f.ice,
                        f.incoming,
                        f.lateral,
                        f.basal,
                        f.returned,
                        f.evaporation,
                        f.uptake,
                        f.closing,
                        p.steps,
                        p.tied,
                        ret
                    );
                }
                direct[h] = p.direct;
                returned[h] = f.returned;
                lateral[h] = f.lateral;
            }
            assert_eq!(
                (pending, ret),
                (book.transit.direct_m3, book.transit.return_m3)
            );
            assert!(stations[x].arrivals.borrow().is_empty());
        }
        // The last station is the toe. Its packets are external even at
        // midnight and must not persist into tomorrow's first strip.
        let mut toe = [0.; 24];
        let mut back = [0.; 24];
        for p in stations[days.len()].arrivals.take() {
            let h = (p.at_s / hourly::HOUR).ceil() as usize - 1;
            toe[h] += p.direct_m3;
            back[h] += p.return_m3;
        }
        assert_eq!((toe, back), (direct, returned));
        if last {
            for (name, a) in [
                ("surface", self.surface),
                ("soil", self.soil),
                ("queue", self.queue),
                ("lateral", self.lateral),
                ("consumer", self.consumer),
            ] {
                eprintln!(
                    "CLOSE,{name},{},{},{},{},{},{}",
                    a.worst, a.drift, a.at.0, a.at.1, a.at.2, a.at.3
                );
            }
            eprintln!(
                "COUNT,{},{},{},{},{},{},{}",
                self.n, self.ice, self.full, self.mixed, self.ties, self.carries, self.steps
            );
        }
    }
}

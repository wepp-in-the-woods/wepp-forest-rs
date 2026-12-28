// Compiled beside the U3 surface state. Only the scheduler can request
// the next committed hour. Retain the original downstream consumer history.
#[derive(Default, Clone, Copy)]
pub(crate) struct Receipt {
    pub area: f64,
    pub room: f64,
    pub opening: f64,
    pub local: f64,
    pub received: f64,
    pub received_return: f64,
    pub retained_packet: f64,
    pub entry_m3: f64,
    depth: f64,
    pub direct: f64,
    pub close: f64,
    pub steps: usize,
    pub strips: usize,
    pub arrivals: usize,
    pub tied: bool,
}
impl Receipt {
    pub fn depth_on(self, area: f64) -> f64 {
        // For the original common footprint both representations are
        // already available. Retain D6 rounding on that footprint.
        if self.area == area {
            self.depth
        } else {
            self.entry_m3 / area
        }
    }
}

pub(crate) struct Routing {
    day: SurfaceDay,
    partition: Partition,
    history: History,
    departures: Vec<Arrival>,
    rows: Vec<Row>,
}
fn volume(w: &Wave, area: f64) -> f64 {
    let m = w.mean();
    (m.mobile_m + m.retained_m) * area
}
impl Routing {
    pub fn begin(
        surface: Wave,
        plane: Plane,
        room: f64,
        forcing: Forcing<'_>,
        net: f64,
        area: f64,
        carry: Arrival,
        fixed: bool,
    ) -> Self {
        let mut day = SurfaceDay::begin(
            surface,
            plane,
            room,
            forcing,
            net,
            area,
            carry,
            Recording::Sparse,
        );
        day.fixed = fixed;
        Self {
            day,
            history: History {
                area_m2: area,
                ..Default::default()
            },
            partition: Partition::default(),
            departures: Vec::new(),
            rows: Vec::new(),
        }
    }

    pub fn advance(&mut self, h: usize, room: f64, batch: &[Arrival]) -> (Receipt, &[Arrival]) {
        let area = self.day.area;
        assert_eq!(h, self.day.state.hour);
        let opening = volume(&self.day.state.surface, area);
        let out = self.day.trial(room, batch).commit();
        let mut received = 0.;
        let mut received_return = 0.;
        let mut previous = None;
        let mut tied = false;
        for &p in &out.history.intake {
            assert!(p.volume() > 0. && p.at_s >= h as f64 * HOUR && p.at_s < (h + 1) as f64 * HOUR);
            if p.return_m3 > 0. {
                assert_eq!(p.at_s, h as f64 * HOUR);
                tied = previous == Some(p.at_s);
            }
            received += p.direct_m3;
            received_return += p.return_m3;
            previous = Some(p.at_s);
        }
        let retained_packet = self.day.state.pending.iter().map(|a| a.direct_m3).sum();
        let direct = out.departures.iter().map(|a| a.direct_m3).sum();
        let receipt = Receipt {
            area,
            room,
            opening,
            local: out.supply * area,
            received,
            received_return,
            retained_packet,
            entry_m3: out.entry_m3,
            depth: out.infiltration,
            direct,
            close: volume(&self.day.state.surface, area),
            steps: out.history.water_steps,
            strips: out.room.len(),
            arrivals: out.history.intake.len(),
            tied,
        };
        self.partition.direct[h] = out.direct;
        self.partition.excess[h] = out.excess;
        self.partition.rain[h] = out.supply;
        self.partition.soil[h] = out.infiltration as f32;
        self.history.water_steps += out.history.water_steps;
        self.history.minute.extend(out.history.minute);
        self.history.intake.extend(out.history.intake);
        for step in out.history.steps.iter() {
            self.history.steps.push(step);
        }
        self.rows.extend(out.rows);
        let start = self.departures.len();
        self.departures.extend(out.departures);
        (receipt, &self.departures[start..])
    }

    pub fn finish(self, tail: &[Arrival]) -> (Timed, Vec<Row>, f32, f32) {
        let (s, transit) = self.day.finish(tail);
        let timed = Timed {
            history: self.history,
            closing: s.surface,
            partition: self.partition,
            departures: self.departures,
            accepted_m3: s.accepted_m3,
            transit,
            reinfiltration: s.reinfiltration,
            capture: s.capture,
        };
        (timed, self.rows, s.excess as f32, s.runoff as f32)
    }
}

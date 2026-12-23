// The lane ID owns its cross-hour and midnight carry, even as duration changes.
const LANES: [&str; 6] = ["fixed5", "fixed1", "forcing", "edges", "pulse", "outlet"];

pub(crate) fn durations(days: &[Daily]) -> [[usize; LANES.len()]; 24] {
    std::array::from_fn(|h| {
        let mut forced = false;
        let mut edge = false;
        let mut pulse = false;
        for day in days {
            let Some(history) = day.history.as_ref() else {
                continue;
            };
            let minute = &history.minute[h * 60..(h + 1) * 60];
            forced |= minute.iter().any(|x| x[1] > 0. || x[2] > 0.);
            // A pulse contains at least one positive minute strictly
            // between two zero-discharge minutes on the same OFE.
            if let Some(first) = minute.iter().position(|x| x[0] == 0.) {
                edge |= minute.iter().any(|x| x[0] > 0.);
                let last = minute.iter().rposition(|x| x[0] == 0.).unwrap();
                pulse |= minute[first..last].iter().any(|x| x[0] > 0.);
            }
        }
        let outlet = days
            .last()
            .unwrap()
            .history
            .as_ref()
            .is_some_and(|history| {
                history.minute[h * 60..(h + 1) * 60]
                    .iter()
                    .any(|x| x[0] > 0.)
            });
        let rain = if forced { 5 } else { 60 };
        let bounded = if pulse {
            1
        } else if edge {
            5
        } else {
            rain
        };
        [
            5,
            1,
            rain,
            if edge { 1 } else { rain },
            bounded,
            if outlet { bounded.min(5) } else { bounded },
        ]
    })
}

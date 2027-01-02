//! Connected D6 elements share six finite-volume intervals per soil hour.
//! Each boundary carries the integral over that interval. Its timestamp is
//! the left edge, so a shared flux is debited and credited together.
use super::*;
use crate::continuous::wave::Face;

// Four-year Blackwood refinement, docs/work-packages/20261231_wbt_variable_width_mofe/
// stage4c/hourly.md. Six steps resolve recession and rising limbs at hourly scale.
const STEPS: usize = crate::pass_day::PER_HOUR;
const DT: f64 = HOUR / STEPS as f64;

#[derive(Default)]
pub(super) struct Supply {
    net: f64,
    wet: bool,
    dated: Option<[f64; STEPS]>,
}

// Spend interception in forcing order. The last wet hour receives the
// remainder. Unclocked canopy release is handled separately as bypass.
pub(super) fn supply(
    origin: f64,
    intervals: impl Iterator<Item = (f64, f64)>,
    mut loss: f64,
    mut net: f64,
    last_wet: f64,
    dated: bool,
) -> [Supply; N] {
    let mut hours = std::array::from_fn(|_| Supply::default());
    let mut t = origin;
    for (stop, rate) in intervals {
        while t < stop {
            let h = (t / HOUR) as usize;
            let j = (t / DT) as usize;
            let end = if dated {
                stop.min((j + 1) as f64 * DT)
            } else {
                stop.min((h + 1) as f64 * HOUR)
            };
            let raw = rate * (end - t);
            let take = raw.min(loss);
            loss -= take;
            let water = if end == last_wet {
                net
            } else {
                (raw - take).min(net)
            };
            net -= water;
            hours[h].net += water;
            if dated && water > 0. {
                hours[h].dated.get_or_insert([0.; STEPS])[j % STEPS] += water;
            }
            hours[h].wet |= rate > 0.;
            t = end;
        }
    }
    hours
}

// The column returns a mean available depth. Preserve within-hour
// differences in strip intake. Add newly drained space uniformly, or
// reduce remaining space proportionally when subsurface runon fills it.
fn update_room(strips: &mut [f64], room: f64) {
    let remaining = strips.iter().sum::<f64>() / strips.len() as f64;
    if room >= remaining {
        for r in strips {
            *r += room - remaining;
        }
    } else {
        for r in strips {
            *r *= room / remaining;
        }
    }
}

#[allow(clippy::too_many_arguments)]
pub(super) async fn route(
    mut surface: Wave,
    plane: Plane,
    storage: f64,
    hours: [Supply; N],
    bypass: f64,
    area: f64,
    opening: Arrival,
    link: &SurfaceLink<'_>,
    mineral: f64,
    mut post: impl AsyncFnMut(usize, f64) -> Result<Option<f64>, String>,
) -> Result<(Timed, Vec<Row>, f32, f32), String> {
    let mut work = Workspace::new(vec![storage; surface.len()]);
    let mut partition = Partition::default();
    let mut rows = vec![Row::default()];
    let mut history = History {
        connected: true,
        area_m2: area,
        ..Default::default()
    };
    let mut departures = Vec::new();
    if let Some(clock) = link.refinement {
        let mut previous = 0.;
        for (h, input) in hours.iter().enumerate() {
            if input.net > previous {
                clock.trigger(h);
            }
            previous = input.net;
        }
        // Register every OFE's forcing before choosing the first exchange.
        crate::continuous::d6::synchronize().await;
    }
    let mut incoming = link.inbox.take();
    if opening.volume() > 0. {
        incoming.push_front(opening);
    }
    let mut accepted_m3 = 0.;
    let (mut rain, mut entry, mut excess, mut runoff) = (0., 0., 0., 0.);
    let (mut reinfiltration, mut capture) = (0., 0.);
    let mut periods = usize::from(surface.mean().ponded);
    for (h, input) in hours.into_iter().enumerate() {
        let t = h as f64 * HOUR;
        let water = input.net * mineral;
        let rock = (input.net + bypass) * (1. - mineral);
        history.rock_m[h] = rock;
        let mut clean = 0.;
        let mut soil = 0.;
        let ponded = surface.mean().ponded;
        let mut active = surface.active() || input.wet;
        let refined = link.refinement.is_some_and(|r| r.active(h));
        let mut first = departures.len();
        let mut block = 0.;
        if rock > 0. && input.dated.is_none() {
            departures.push(Arrival {
                at_s: t,
                direct_m3: 0.,
                return_m3: rock * area,
            });
        }
        for j in 0..STEPS {
            let start = t + j as f64 * DT;
            let net = input
                .dated
                .as_ref()
                .map_or(input.net / STEPS as f64, |v| v[j]);
            if input.dated.is_some() && net > 0. && mineral < 1. {
                let a = Arrival {
                    at_s: start,
                    direct_m3: net * (1. - mineral) * area,
                    return_m3: 0.,
                };
                history.rock_intervals.push(a);
                departures.push(a);
            }
            let mut direct = 0.;
            while incoming.front().is_some_and(|a| a.at_s == start) {
                let a = incoming.pop_front().unwrap();
                debug_assert!(a.return_m3 == 0. || j == 0);
                accepted_m3 += a.volume();
                direct += a.direct_m3;
                clean += a.return_m3;
                history.intake.push(a);
            }
            active |= direct > 0. || clean > 0.;
            if active {
                let inlet = (direct + clean / STEPS as f64) / area;
                let f = surface.interval(plane, DT, net * mineral, !input.wet, inlet, &mut work);
                soil += f.entry;
                block += f.entry;
                partition.direct[h] += f.runoff;
                partition.excess[h] += f.excess;
                reinfiltration += f.reinfiltration;
                capture += f.capture;
                history.water_steps += 1;
                let end = start + DT;
                if surface.track_runon {
                    history
                        .steps
                        .push(work.step(start, end, net * mineral / DT));
                } else {
                    history.steps.faces.push(Face {
                        start,
                        end,
                        dt: DT,
                        depth: f.runoff,
                    });
                }
                if f.runoff > 0. {
                    departures.push(Arrival {
                        at_s: start,
                        direct_m3: f.runoff * area,
                        return_m3: 0.,
                    });
                }
            }
            let end_hour = j + 1 == STEPS;
            if !refined && !end_hour {
                continue;
            }
            if let Some(outlet) = link.outlet {
                outlet.borrow_mut().extend(&departures[first..]);
            }
            first = departures.len();
            debug_assert!(incoming.is_empty());
            if end_hour && let Some(clock) = link.refinement {
                let previous = if h == 0 { 0. } else { partition.direct[h - 1] };
                clock.finish_hour(h, previous, partition.direct[h], mineral);
            }
            let input = if refined {
                block + bypass * mineral / STEPS as f64
            } else {
                soil + bypass * mineral
            };
            if let Some(room) = post(h, input).await? {
                if end_hour {
                    work.room.fill(room);
                } else {
                    update_room(&mut work.room, room);
                }
            }
            block = 0.;
            // The upstream task has already published the next interval.
            incoming.append(&mut link.inbox.borrow_mut());
        }
        partition.rain[h] = water + bypass;
        partition.soil[h] = (soil + bypass * mineral) as f32;
        rain += water;
        entry += soil;
        excess += partition.excess[h];
        runoff += partition.direct[h];
        if active {
            periods += usize::from(!ponded && surface.mean().ponded);
            if rows.last().unwrap().time < t as f32 {
                rows.push(Row {
                    time: t as f32,
                    ..*rows.last().unwrap()
                });
            }
            rows.last_mut().unwrap().rainfall_rate = (water / HOUR) as f32;
            rows.push(Row {
                time: (t + HOUR) as f32,
                liquid: rain as f32,
                infiltration: entry as f32,
                excess: excess as f32,
                ponding_periods: periods,
                ..Default::default()
            });
        }
    }
    let mut transit = Arrival::default();
    for a in incoming {
        debug_assert_eq!(a.at_s, 24. * HOUR);
        debug_assert_eq!(a.direct_m3, 0.);
        transit.return_m3 += a.return_m3;
    }
    Ok((
        Timed {
            history,
            closing: surface,
            partition,
            departures,
            accepted_m3,
            transit,
            reinfiltration,
            capture,
        },
        rows,
        excess as f32,
        runoff as f32,
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn all_elements_follow_rising_input_and_completed_outflow() {
        check_schedule(true);
    }

    #[test]
    fn rectangular_recession_extends_both_elements_until_first_dry_hour() {
        check_schedule(false);
    }

    fn check_schedule(variable_width: bool) {
        use crate::continuous::d6::{Line, synchronize};
        use std::cell::Cell;

        let line = Line::new(2, variable_width);
        // Only the downstream OFE has rain. Its first rise selects the
        // same hour on both OFEs. The second day supplies no water.
        for wet in [true, false] {
            let counts = [Cell::new([0; N]), Cell::new([0; N])];
            let mut tasks = [0, 1]
                .map(|i| {
                    let link = line.link(i).unwrap();
                    let records = &counts[i];
                    async move {
                        let mut hours = std::array::from_fn(|_| Supply::default());
                        if wet && i == 1 {
                            let rain = if variable_width {
                                [(4, 0.006), (5, 0.006), (6, 0.006), (23, 0.006)]
                            } else {
                                [(20, 0.06), (21, 0.03), (22, 0.015), (23, 0.0075)]
                            };
                            for (h, depth) in rain {
                                hours[h].net = depth;
                                hours[h].wet = true;
                            }
                        }
                        // No local input at midnight. Direct water on the
                        // upstream element first triggers the following hour.
                        let opening = Arrival {
                            direct_m3: if variable_width && wet && i == 0 {
                                0.1
                            } else {
                                0.
                            },
                            ..Default::default()
                        };
                        route(
                            Wave::new(1),
                            Plane {
                                length: 2.,
                                alpha: 1.,
                                ks: 0.,
                                suction: 0.,
                                percolation: 0.,
                                depression: 0.,
                            },
                            0.,
                            hours,
                            0.,
                            10.,
                            opening,
                            &link,
                            if variable_width && i == 1 { 0. } else { 1. },
                            async |h, _| {
                                let mut calls = records.get();
                                calls[h] += 1;
                                records.set(calls);
                                synchronize().await;
                                Ok(Some(0.))
                            },
                        )
                        .await
                        .map(|_| ())
                    }
                })
                .map(Box::pin);
            line.advance_day(&mut tasks).unwrap();
            for task in tasks {
                complete(task).unwrap();
            }
            for calls in counts {
                assert_eq!(
                    calls.get(),
                    std::array::from_fn(|h| {
                        let selected = match (variable_width, wet) {
                            (true, true) => matches!(h, 1 | 2 | 4 | 5 | 23),
                            (true, false) => false,
                            // The initial rise selects hours 20–22. Falling
                            // outflow renews hour 23 and then midnight only.
                            (false, true) => h >= 20,
                            (false, false) => h == 0,
                        };
                        if selected { STEPS } else { 1 }
                    })
                );
            }
        }
    }

    #[test]
    fn subhour_room_preserves_strip_differences_and_mean() {
        let mut room = [0., 0.002];
        update_room(&mut room, 0.0005);
        assert_eq!(room, [0., 0.001]);
        update_room(&mut room, 0.0015);
        assert_eq!(room, [0.001, 0.002]);
        update_room(&mut room, 0.);
        assert_eq!(room, [0., 0.]);
        update_room(&mut room, 0.);
        assert_eq!(room, [0., 0.]);
    }

    #[test]
    fn rock_follows_supplied_rain_and_soil_waits_for_its_receiving_hour() {
        let link = SurfaceLink {
            inbox: &Arrivals::default(),
            outlet: None,
            refinement: None,
        };
        let rain = 0.006;
        let hours = supply(
            1800.,
            [(3600., rain / 1800.)].into_iter(),
            0.,
            rain,
            3600.,
            true,
        );
        let plane = Plane {
            length: 1.,
            alpha: 0.,
            ks: 0.,
            suction: 0.,
            percolation: 0.,
            depression: 0.,
        };
        let area = 10.;
        let day = complete(route(
            Wave::new(1),
            plane,
            0.,
            hours,
            0.,
            area,
            Arrival::default(),
            &link,
            0.,
            async |h, _| {
                if h == 0 || h == 23 {
                    link.inbox.borrow_mut().push_back(Arrival {
                        at_s: (h + 1) as f64 * HOUR,
                        return_m3: 1.,
                        direct_m3: 0.,
                    });
                }
                Ok(Some(0.))
            },
        ))
        .unwrap()
        .0;
        assert_eq!(day.departures.len(), 3);
        for (j, a) in day.departures.iter().enumerate() {
            assert_eq!(a.at_s, 1800. + j as f64 * DT);
            assert!((a.direct_m3 - area * rain / 3.).abs() < f64::EPSILON);
        }
        assert_eq!(day.history.rock_intervals, day.departures);
        assert_eq!(day.accepted_m3, 1.);
        assert_eq!(day.transit.return_m3, 1.);
        assert_eq!(day.history.intake[0].at_s, HOUR);
        assert!((day.closing.mean().mobile_m * area - 1.).abs() < 2. * f64::EPSILON);
    }

    #[test]
    fn uniform_return_supplies_each_step_and_only_its_own_hour() {
        let link = SurfaceLink {
            inbox: &Arrivals::default(),
            outlet: None,
            refinement: None,
        };
        let plane = Plane {
            length: 2.,
            alpha: 1.,
            ks: 0.,
            suction: 0.,
            percolation: 0.,
            depression: 0.,
        };
        let area = 20.;
        let mut surface = Wave::new(1);
        surface.track_runon = true;
        let opening = Arrival {
            return_m3: 0.12,
            ..Default::default()
        };
        let day = complete(route(
            surface,
            plane,
            0.,
            std::array::from_fn(|_| Supply::default()),
            0.,
            area,
            opening,
            &link,
            1.,
            async |_, _| Ok(Some(0.)),
        ))
        .unwrap()
        .0;
        let mut stored = 0.;
        let mut exported = 0.;
        for step in day.history.steps.iter() {
            let strip = step.strips[0];
            let expected = if step.start < HOUR {
                opening.volume() / STEPS as f64
            } else {
                0.
            };
            assert!(((strip.mobile - stored) * area - expected).abs() < f64::EPSILON);
            stored = strip.mobile - strip.out;
            exported += strip.out * area;
        }
        assert!(day.partition.direct[1] > 0.);
        assert!(
            (exported + day.closing.mean().mobile_m * area - opening.volume()).abs()
                < 32. * f64::EPSILON
        );
    }
}

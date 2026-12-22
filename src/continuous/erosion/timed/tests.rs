use super::*;
use crate::continuous::{
    hourly::Timed,
    precipitation::EventState,
    wave::{Arrival, Wave},
};
use crate::event::ponding::Plane;

const MASS: Classes = [0.02, 0.04, 0.06, 0.08, 0.20];

fn receiver() -> Physics {
    let particles = std::array::from_fn(|k| {
        let dia_m = [2e-6, 3e-5, 7e-5, 3e-4, 5e-4][k];
        let spg = [2.6, 2.65, 1.8, 1.6, 2.65][k];
        ErosionParticleClass {
            dia_m,
            spg,
            frac: MASS[k] / 0.4,
            fall_m_s: erosion_falvel(spg, dia_m),
            frcly: 0.,
            frslt: 0.,
            frsnd: 0.,
            frorg: 0.,
        }
    });
    Physics {
        particles,
        cover: ErosionRillCoverInputs {
            rilcov: 0.,
            canhgt_m: 0.,
            hmax_m: 1.,
            flivmx: 0.,
        },
        delivery: InterrillDelivery {
            ratio: 1.,
            fractions: MASS.map(|m| m / 0.4),
        },
        slopes: vec![0.1; CELLS],
        sand: 0.4,
        spacing: 1.,
        width: 4.,
        area: 40.,
        critical: 3.5,
        kr: 0.,
        ki: 1e6,
        temporary: true,
    }
}

fn crossing(at_s: f64, mass: Classes) -> Crossing {
    Crossing {
        at_s,
        volume: 0.4,
        duration: 1.,
        slope: 0.1,
        load: Load(vec![((1, 59), mass)]),
    }
}

#[test]
fn mr09_native_operands() {
    let p = receiver();
    let h = erosion_rill_hydraulics(
        0.002,
        &ErosionShearSlopes {
            cnslp: 0.1,
            slpend: 0.1,
        },
        &p.cover,
        0.15,
        1.,
        true,
    )
    .unwrap();
    let (tc, shares) = erosion_yalin_with_class_shares(h.shrsol_pa, &p.particles, p.sand).unwrap();
    eprintln!(
        "width={} shear={} tc={tc} shares={shares:?}",
        h.width_m, h.shrsol_pa
    );
    // check-transport.sh, native REAL. Per class, bound the shear
    // iteration's relative stopping error and the five YALIN contributions.
    let check =
        |x: f64, y: f64| assert!((x - y).abs() <= (5e-6 + 5. * 32. * f64::from(f32::EPSILON)) * y);
    check(h.width_m, 0.171905801);
    check(h.shrsol_pa, 21.4429588);
    check(tc, 3.01923060);
    for (x, y) in shares.into_iter().zip([
        0.142225862,
        0.191621050,
        0.465185612,
        0.161039472,
        0.039927993,
    ]) {
        check(x, y);
    }
}

#[test]
fn mr09_adjusted_shear_and_capacity() {
    let mut p = receiver();
    p.kr = 0.02;
    let tc = p.critical;
    for load in [0., 0.4] {
        assert_eq!(p.rill(tc.next_down(), 1., load, 1., 1.), 0.);
        assert_eq!(p.rill(tc, 1., load, 1., 1.), 0.);
        let m = p.rill(tc.next_up(), 1., load, 1., 1.);
        assert!(m > 0.);
        // First-order limit at onset is Kr times excess shear and deficit.
        let expected = p.kr * (tc.next_up() - tc) * (1. - load);
        assert!((m - expected).abs() <= 4. * f64::EPSILON * expected);
    }
    assert_eq!(p.rill(2. * tc, 1., 1., 1., 1.), 0.);
    assert_eq!(p.rill(2. * tc, 1., 2., 1., 1.), 0.);
}

#[test]
fn mr09_arrival_bookkeeping_and_deposition() {
    let p = receiver();
    let mut event = EventState::new(2);
    let mut top = 0.15;
    assert_eq!(total(MASS) / 10., 0.04);
    assert_eq!(total(MASS) / p.width, 0.10);
    let day = 24. * HOUR;
    let mut link = State::new(CELLS);
    let due = link.receive(vec![crossing(day - 1., MASS), crossing(day, MASS)]);
    assert_eq!(due.len(), 1);
    assert_eq!(due[0].at_s, day - 1.);
    let mut other = MASS;
    other.reverse();
    let due = link.receive(vec![crossing(1., other)]);
    assert_eq!(due.len(), 2);
    assert_eq!((due[0].at_s, due[1].at_s), (0., 1.));
    assert_eq!(due[0].load.classes(), MASS);
    assert_eq!(due[1].load.classes(), other);
    assert!(link.receive(vec![]).is_empty());

    for ks in [1., 1e-6] {
        let state = &mut event.sediment;
        assert!(state.receive(vec![crossing(day, MASS)]).is_empty());
        assert_eq!(state.stocks().1, MASS);
        let before = event.clone();
        event.report(1, &mut std::io::sink()).unwrap();
        assert_eq!(event, before);
        let state = &mut event.sediment;
        let opening_bed = state.bed;
        let due = state.receive(vec![]);
        assert_eq!(due.len(), 1);
        p.accept(&due[0], &mut top).unwrap();
        assert!(top > 0.15);
        let water = Timed::solve(
            Wave::default(),
            Plane {
                ks,
                percolation: 0.,
                suction: 0.,
                depression: 0.,
                length: 10.,
                alpha: 1.,
            },
            2.,
            0.,
            &[],
            0.,
            p.area,
            Arrival {
                direct_m3: 0.4,
                ..Default::default()
            },
            &[],
        )
        .0;
        let mut gross = [[0.; 2]; CELLS];
        let mut exchange = Exchange::default();
        let mut exported = [0.; 5];
        let steps = &water.history.steps;
        for (i, step) in steps.iter().enumerate() {
            let arrivals = if i == 0 { due.as_slice() } else { &[] };
            let (b, _) = state
                .advance::<false>(
                    &p,
                    &step,
                    (2, 60),
                    (0.15, top),
                    arrivals,
                    &mut exchange,
                    &mut gross,
                )
                .unwrap();
            assert_eq!(b.interrill, [0.; 5]);
            if step.strips[CELLS - 1].out == 0. {
                assert_eq!(b.exported, [0.; 5]);
            }
            add(&mut exported, b.exported);
        }
        assert_eq!(exchange.accepted.classes(), MASS);
        assert!(!state.unfinished());
        for k in 0..5 {
            let deposited = state.bed[k] - opening_bed[k];
            assert!(
                (MASS[k] - exported[k] - deposited).abs()
                    <= (steps.len() * CELLS * 16) as f64 * f64::EPSILON * MASS[k]
            );
        }
        if ks == 1. {
            assert_eq!(exported, [0.; 5]);
            assert_eq!(state.bed, MASS);
            assert_eq!(gross[0], [0., -0.1]);
        } else {
            assert!(total(exported) > 0. && total(exported) < 0.4);
        }
    }
}

#[test]
fn mr09_reports_leave_two_mixtures_and_shower_unchanged() {
    let p = receiver();
    let mut second = MASS;
    second.reverse();
    let incoming = [crossing(0., MASS), crossing(1., second)];
    let arrivals = incoming.clone().map(|c| Arrival {
        at_s: c.at_s,
        direct_m3: c.volume,
        ..Default::default()
    });
    let water = Timed::solve(
        Wave::default(),
        Plane {
            ks: 1e-6,
            percolation: 0.,
            suction: 0.,
            depression: 0.,
            length: 10.,
            alpha: 1.,
        },
        2.,
        0.,
        &[(60., 0.001 / 60.)],
        0.001,
        p.area,
        Arrival::default(),
        &arrivals,
    )
    .0;
    let run = |report| {
        let mut event = EventState::new(2);
        let mut top = 0.15;
        let mut gross = [[0.; 2]; CELLS];
        let mut x = Exchange::default();
        let mut history = vec![];
        let mut index = 0;
        for step in water.history.steps.iter() {
            let first = index;
            if index < incoming.len() && incoming[index].at_s == step.start {
                p.accept(&incoming[index], &mut top).unwrap();
                index += 1;
            }
            let (b, out) = event
                .sediment
                .advance::<false>(
                    &p,
                    &step,
                    (2, 60),
                    (0.15, top),
                    &incoming[first..index],
                    &mut x,
                    &mut gross,
                )
                .unwrap();
            if report {
                let before = event.clone();
                event.report(1, &mut std::io::sink()).unwrap();
                assert_eq!(event, before);
            }
            history.push((step.end, b, out, top, event.sediment.stocks()));
        }
        assert_eq!(index, 2);
        assert!(!event.sediment.unfinished());
        assert!(history.iter().any(|r| total(r.1.interrill) > 0.));
        (history, gross)
    };
    assert_eq!(run(false), run(true));
}

#[test]
fn furrow_midnight_matches_uninterrupted_transport() {
    for spatial in [false, true] {
        check_furrow_midnight(spatial);
    }
}

fn check_furrow_midnight(spatial: bool) {
    use crate::continuous::furrow::{Event, Recession};
    let day = 24. * HOUR;
    let mut p = receiver();
    p.kr = 0.02;
    p.area = 135.9 * p.width;
    p.critical = 0.;
    for arrival in [84600., 86400., 86401.] {
        let event = Event {
            applied: 0.010,
            runoff: 0.006,
            supply_seconds: 7200.,
            arrival,
            duration: 3600.,
            ..Default::default()
        };
        let uninterrupted = Recession::default()
            .advance_to(366, 79200., event, day * 2.)
            .unwrap();
        let mut reference = State::new(CELLS);
        let mut split = EventState::new(1);
        let mut reference_exchange = Exchange::default();
        let mut prior = 0.;
        let mut count = 0;
        let mut b = Budget::default();
        let mut width = 0.05;
        for date in [366, 367] {
            let (start, input) = if date == 366 {
                (79200., event)
            } else {
                (0., Event::default())
            };
            let steps = split.furrow.advance(date, start, input).unwrap();
            let mut x = Exchange::default();
            let mut hourly = 0.;
            for mut s in steps {
                if date == 367 {
                    s.end += day;
                    assert_eq!((s.head, s.entry), (0., 0.));
                }
                assert_eq!(s, uninterrupted[count]);
                count += 1;
                let residual = prior + s.head - s.entry - s.outlet - s.closing;
                assert!(residual.abs() <= 16. * f64::EPSILON * f64::from(event.applied));
                prior = s.closing;
                let source = (1, date);
                let advance = |state: &mut State, step: &Interval, x: &mut Exchange| {
                    if spatial {
                        state.spatial_furrow(&p, step, source, width, x, &mut [[0.; 2]; CELLS])
                    } else {
                        state.mixed_furrow(&p, step, source, width, x, &mut [0.; 2])
                    }
                    .unwrap()
                };
                let expected = advance(
                    &mut reference,
                    &uninterrupted[count - 1],
                    &mut reference_exchange,
                );
                let actual = advance(&mut split.sediment, &s, &mut x);
                if spatial && s.closing > 0. {
                    let water = split.sediment.furrows[&s.source_day].water;
                    assert!(water.iter().all(|v| *v >= 0.));
                    assert!(
                        (water.iter().sum::<f64>() - s.closing).abs()
                            <= (CELLS * count) as f64 * f64::EPSILON * f64::from(event.applied)
                    );
                }
                assert_eq!(expected, actual);
                assert_eq!(reference, split.sediment);
                assert_eq!(actual.interrill, [0.; 5]);
                if s.outlet == 0. {
                    assert_eq!(actual.exported, [0.; 5]);
                }
                b.accumulate(&actual);
                hourly += s.outlet;
                if s.end % HOUR == 0. && hourly > 0. {
                    width = erosion_rill_hydraulics(
                        hourly * p.area / p.width / HOUR * p.spacing,
                        &ErosionShearSlopes {
                            cnslp: 0.1,
                            slpend: 0.1,
                        },
                        &p.cover,
                        width,
                        p.spacing,
                        p.temporary,
                    )
                    .unwrap()
                    .width_m;
                    hourly = 0.;
                }
            }
            if date == 366 {
                assert!(split.unfinished());
                assert!(split.sediment.stocks().0.iter().all(|&m| m > 0.));
                let before = split.clone();
                let mut report = Vec::new();
                split.report(1, &mut report).unwrap();
                assert_eq!(before, split);
                assert!(
                    String::from_utf8(report)
                        .unwrap()
                        .contains("furrow_mobile_m=")
                );
            } else {
                assert!(!split.unfinished());
                assert!(x.exported.0.iter().any(|(k, _)| *k == (1, 366)));
            }
        }
        assert_eq!(count, uninterrupted.len());
        assert_eq!(prior, 0.);
        for k in 0..5 {
            assert!(b.exported[k] > 0.);
            assert_eq!(b.deposited[k], split.sediment.bed[k]);
            assert!(
                (b.rill[k] - b.deposited[k] - b.exported[k]).abs()
                    <= (count * 8) as f64 * f64::EPSILON * b.rill[k]
            );
        }
    }
}

#[test]
fn departure_starting_at_hour_boundary_stays_in_that_hour() {
    let mut rows = [[0.; 6]; 144];
    let start = 36_000.;
    let dt = 0.1;
    // Subtracting this boundary from the rounded end loses part of dt.
    record_departure(&mut rows, start, start + dt, dt, 1., MASS);
    assert_eq!(rows[59], [0.; 6]);
    assert_eq!(rows[60][0], 1.);
    assert_eq!(rows[60][1..], MASS);

    // A genuine overlap, even one representable instant, must survive.
    for at in [start.next_down(), start, start.next_up()] {
        let mut rows = [[0.; 6]; 144];
        let end = start + 1.;
        let dt = end - at;
        record_departure(&mut rows, at, end, dt, dt, [dt; 5]);
        assert_eq!(rows[59], [(start - at).max(0.); 6]);
        assert_eq!(rows[60], [end - at.max(start); 6]);
    }
}

#[test]
fn receiving_steps_use_only_departure_overlap() {
    let mut r = [[0.; 6]; 144];
    record_departure(&mut r, 599., 601., 2., 8., MASS);
    record_departure(&mut r, 84600., 86400., 1800., 9., MASS);
    for (i, row) in r.iter().enumerate() {
        let (v, portion) = match i {
            0 | 1 => (4., 0.5),
            141..=143 => (3., 1. / 3.),
            _ => (0., 0.),
        };
        assert_eq!(row[0], v);
        assert_eq!(row[1..], MASS.map(|m| m * portion));
    }
}

#[test]
fn furrow_load_must_cross_the_downstream_grade() {
    use crate::continuous::furrow::{Event, Recession};
    let export = |reversed: bool| {
        let mut p = receiver();
        p.kr = 0.02;
        // Same mean slope and constant throughflow. Only the location of
        // the low-capacity reach changes. There is no prescribed inflow load.
        for (i, s) in p.slopes.iter_mut().enumerate() {
            *s = if (i < CELLS / 2) ^ reversed {
                0.125
            } else {
                1. / 1024.
            };
        }
        let event = Event {
            applied: 0.006,
            runoff: 0.006,
            supply_seconds: 60.,
            duration: 60.,
            ..Default::default()
        };
        let mut state = State::new(CELLS);
        let steps = Recession::default().advance(1, 0., event).unwrap();
        let mut x = Exchange::default();
        for s in steps {
            state
                .spatial_furrow(&p, &s, (1, 1), 0.05, &mut x, &mut [[0.; 2]; CELLS])
                .unwrap();
        }
        assert!(!state.unfinished());
        total(x.exported.classes())
    };
    let flat_toe = export(false);
    let steep_toe = export(true);
    assert!(flat_toe < steep_toe, "flat {flat_toe}, steep {steep_toe}");
}

#[test]
fn overlapping_sources_preserve_order_and_mass_by_class() {
    let a = (1, 365);
    let b = (1, 366);
    let c = (2, 366);
    let d = (3, 366);
    let mut x = Load(vec![(a, [1.; 5]), (b, [2.; 5]), (c, [3.; 5])]);
    x.mix(&Load(vec![
        (a, [1.; 5]),
        (c, [4.; 5]),
        (d, [5.; 5]),
        (b, [6.; 5]),
    ]));
    let expected = vec![(a, [2.; 5]), (b, [8.; 5]), (c, [7.; 5]), (d, [5.; 5])];
    assert_eq!(x.0, expected);
    let mut out = x.withdraw([0., 1., 0.25, 0.5, 0.75]);
    assert_eq!(out.0[2], (c, [0., 7., 1.75, 3.5, 5.25]));
    out.mix(&x.withdraw([1.; 5]));
    assert_eq!(out.0, expected);
    assert!(x.0.is_empty());
}

#[test]
fn return_pulse_erodes_only_after_receiver_contact() {
    let mut p = receiver();
    p.kr = 0.02;
    // Same clear water and dry receiver as MR09. No local rain or
    // direct runoff. The return at hour close carries no sediment.
    for (ks, volume) in [(0., 0.), (1., 0.4), (0., 0.4)] {
        let packet = Arrival {
            at_s: HOUR,
            direct_m3: 0.,
            return_m3: volume,
        };
        let day = Timed::solve(
            Wave::default(),
            Plane {
                ks,
                percolation: 0.,
                suction: 0.,
                depression: 0.,
                length: 10.,
                alpha: 1.,
            },
            2.,
            0.,
            &[],
            0.,
            p.area,
            Arrival::default(),
            if volume > 0. {
                std::slice::from_ref(&packet)
            } else {
                &[]
            },
        )
        .0;
        let mut state = State::new(CELLS);
        let mut exchange = Exchange::default();
        let mut gross = [[0.; 2]; CELLS];
        let mut budget = Budget::default();
        let mut crossing = crossing(HOUR, [0.; 5]);
        crossing.duration = HOUR;
        crossing.load = Load::default();
        for step in day.history.steps.iter() {
            assert!(step.start >= HOUR);
            let due = if step.start == HOUR {
                std::slice::from_ref(&crossing)
            } else {
                &[]
            };
            let (b, _) = state
                .advance::<false>(
                    &p,
                    &step,
                    (2, 60),
                    (0.15, 0.15),
                    due,
                    &mut exchange,
                    &mut gross,
                )
                .unwrap();
            budget.accumulate(&b);
        }
        assert_eq!(budget.interrill, [0.; 5]);
        assert_eq!(budget.accepted, [0.; 5]);
        let active = volume > 0. && ks == 0.;
        assert_eq!(budget.shear > p.critical, active);
        assert_eq!(total(budget.rill) > 0., active);
        let (mobile, _, bed) = state.stocks();
        for k in 0..5 {
            let recovered = mobile[k] + bed[k] + exchange.exported.classes()[k];
            assert!(
                (budget.rill[k] - recovered).abs()
                    <= (day.history.steps.len() * CELLS * 16) as f64
                        * f64::EPSILON
                        * budget.rill[k]
            );
        }
        eprintln!(
            "return_m3={volume} ks={ks} shear_pa={} rill_kg={} export_kg={} bed_kg={} mobile_kg={}",
            budget.shear,
            total(budget.rill),
            total(budget.exported),
            total(bed),
            total(mobile)
        );
    }
}

#[test]
fn slope_samples_preserve_breaks_on_short_and_refined_planes() {
    use openwepp_input_contract::parsers::slope::SlopePoint;
    for length in [1., 16.] {
        let points = [(0., 0.), (0.25, 0.375), (1., 0.)].map(|(x, slpinp)| SlopePoint {
            xinput: x * length,
            slpinp,
        });
        assert_eq!(strip_slope(&points, 0, 1), 0.25);
        assert_eq!(strip_slope(&points, 0, 2), 0.375);
        assert_eq!(strip_slope(&points, 1, 2), 0.125);
        assert_eq!(strip_slope(&points, 0, 4), 0.1875);
        assert_eq!(strip_slope(&points, 3, 4), 0.0625);
    }
}

#[test]
fn distributed_interrill_uses_runoff_over_the_whole_ofe() {
    // Two equal strips, 20 m² each. Only the last face leaves the OFE.
    // With 0.2 mm leaving that strip, PARAM gets 0.1 mm over 40 m².
    let mut p = receiver();
    p.slopes.truncate(2);
    let run = |spill: f64, toe: f64, rain_rate: f64| {
        let mut strips = [Strip {
            spill,
            mobile: 0.002,
            out: 0.0005,
        }; 2];
        strips[1].out = toe;
        let step = Step {
            start: 0.,
            end: 60.,
            dt: 60.,
            rain_rate,
            strips: &strips,
            mixing: None,
        };
        let (budget, _) = State::new(2)
            .advance::<true>(
                &p,
                &step,
                (1, 1),
                (0.15, 0.),
                &[],
                &mut Exchange::default(),
                &mut [[0.; 2]; 2],
            )
            .unwrap();
        total(budget.interrill)
    };
    let rain = 0.001 / 60.;
    let runoff: f64 = 0.0001;
    for spill in [0.001, runoff.next_down(), runoff, runoff.next_up(), 0.] {
        let expected = p.ki * rain * spill.min(runoff) * p.area;
        let actual = run(spill, 0.0002, rain);
        assert!(
            (actual - expected).abs() <= 8. * f64::EPSILON * expected,
            "{actual} vs {expected}"
        );
    }
    assert_eq!(run(0.001, 0., rain), 0.);
    assert_eq!(run(0.001, 0.0002, 0.), 0.);
}

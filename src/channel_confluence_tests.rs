use super::*;
const EPS: f32 = 1e-8; // Historical WSHCHR trace cutoff in m³/s.

// Boundary hydrographs from b96bfced, 1986 days 1 and 2, replayed with
// corrected parabolic WSHCHR celerity. Element 43 receives
// the endpoint hydrographs of elements 38 and 39 through its left and
// right channel slots, and slow flow from hillslopes 21 and 22.
#[test]
fn subtle_shipowner_first_confluence() {
    let geometry = Geometry {
        width: 0.305,
        length: 187.3,
        slope: 0.028655,
        rough: 0.04,
        focal: 0.305 * 19.99 / 8.,
        critical_outlet: true,
    };
    let continued = |initial: &[f32]| {
        let mut flow = [*initial.last().unwrap(); N + 1];
        flow[..initial.len()].copy_from_slice(initial);
        flow
    };
    let hills = |left, right| {
        [left, right, (0., 0.)].map(|(lateral, base)| Hill {
            lateral,
            base,
            ..Hill::default()
        })
    };
    let mut reach = Reach::default();
    let mut manning = Manning::default();
    let left = continued(&[0.000429929525, 0.000429929525, 0.000429929583]);
    let right = continued(&[0.000344809116, 0.000344809087]);
    let (first, volume, change) = reach
        .route_network(
            &geometry,
            &hills((5.91537905, 0.273134679), (4.21871042, 0.141037285)),
            0.,
            0.97959137,
            &[&left, &right],
            &mut manning,
        )
        .unwrap();
    // The two external hydrographs supply the opening rate. The dated
    // slow sources supply their full daily amounts, with no opening stock.
    let integral = |q: &Rates| {
        q.windows(2)
            .map(|w| 300. * (f64::from(w[0]) + f64::from(w[1])))
            .sum::<f64>()
    };
    check_supply(
        &first,
        change,
        integral(&left) + integral(&right) + 5.91537905 + 0.273134679 + 4.21871042 + 0.141037285
            - 0.97959137,
    );
    assert!((volume - 76.58532).abs() < 0.0002);
    let left = continued(&[
        0.000429929583,
        0.000495929387,
        0.000627923117,
        0.000760168536,
        0.0008872092,
        0.00106329424,
        0.00108900468,
        0.0010914153,
        0.00109159737,
        0.00109160948,
        0.00109161017,
        0.00109161029,
    ]);
    let right = continued(&[
        0.000344809087,
        0.000401207013,
        0.000514002924,
        0.000626798836,
        0.000739538751,
        0.000881837681,
        0.000882508582,
        0.000882510561,
    ]);

    let (flow, volume, delta) = reach
        .route_network(
            &geometry,
            &hills((13.8719206, 0.535343945), (9.89386272, 0.27643308)),
            0.,
            0.698669434,
            &[&left, &right],
            &mut manning,
        )
        .unwrap();
    assert_eq!(first[N], flow[0]);
    // The fourth step now sees the rising inflows through step 4.
    // Using the eventual peak here gave 0.0016564139 m³/s.
    for (index, expected) in [(0, 0.000885487185), (4, 0.001712677), (12, 0.00225049676)] {
        assert!(
            (flow[index] - expected).abs() < 1e-8,
            "{index}: {}",
            flow[index]
        );
    }
    assert!((volume - 191.73523).abs() < 0.001);
    let lateral = 13.8719206 + 0.535343945 + 9.89386272 + 0.27643308 - 0.698669434;
    check_supply(&flow, delta, integral(&left) + integral(&right) + lateral);
}

#[test]
fn manning_cache_tracks_exact_discharge_and_geometry() {
    // Forest's element160.in: Fractious-injustice channel 15, 1986 day 1.
    let g = Geometry {
        width: 0.305,
        length: 100.,
        slope: 4.48701382e-2,
        rough: 0.04,
        focal: 0.762118757,
        critical_outlet: false,
    };
    let mut manning = Manning::default();
    manning.select(15);
    let inlet = 5.46354443e-7;
    for q in [1.09270889e-6, 2.27373675e-13] {
        manning.depth(&g, q);
    }
    let inlet_depth = manning.depth(&g, inlet);
    assert!((inlet_depth - 0.000457412).abs() < 1e-9);
    assert!((g.celerity(inlet, inlet_depth) - 0.03465145).abs() < 1e-7);
    assert_eq!(inlet_depth, g.normal_depth(inlet));
    assert_eq!(manning.depth(&g, 0.), 0.);
    // Same channel, same flow, different rating inputs.
    for changed in [
        Geometry { slope: 0.001, ..g },
        Geometry { rough: 0.02, ..g },
        Geometry { focal: 0.375, ..g },
    ] {
        assert_eq!(manning.depth(&g, inlet), inlet_depth);
        assert_eq!(manning.depth(&changed, inlet), changed.normal_depth(inlet));
    }
    manning.select(42);
    assert_eq!(manning.depth(&g, inlet), inlet_depth);
}

#[test]
fn parabolic_trace_depth_and_perimeter_match_forest_controls() {
    let g = Geometry {
        width: 0.305,
        length: 100.,
        slope: 0.001,
        rough: 0.05,
        focal: 0.375,
        critical_outlet: false,
    };
    for q in [
        0.,
        f32::from_bits(1),
        1.25816648e-38,
        2.27373675e-13,
        0.1,
        15.,
    ] {
        let y = f64::from(g.normal_depth(q));
        if q == 0. {
            assert_eq!(y, 0.);
            continue;
        }
        // Integrate the arc length independently in horizontal coordinates.
        let half_width = 2. * (f64::from(g.focal) * y).sqrt();
        let perimeter = 2. * half_width / 1024.
            * (0..1024)
                .map(|i| {
                    let x = (f64::from(i) + 0.5) * half_width / 1024.;
                    (1. + (x / (2. * f64::from(g.focal))).powi(2)).sqrt()
                })
                .sum::<f64>();
        let area = 4. / 3. * half_width * y;
        let rated = f64::from(g.slope).sqrt() / f64::from(g.rough)
            * area
            * (area / perimeter).powf(2. / 3.);
        assert!((rated / f64::from(q) - 1.).abs() < 1e-6);
    }
    let y = 3.59157727e-18;
    assert!((g.perimeter(y) / 4.64213999e-9 - 1.).abs() < 1e-7);
    assert!((g.celerity(1.25816648e-38, y as f32) / 1.63503408e-12 - 1.).abs() < 1e-6);
}

#[test]
fn palouse_shaped_hill_inflow_on_2009_day_349() {
    // CHRQIN and WSHCHR at the head of the original harvest channel.
    let hill = Hill {
        surface: 159.707763672,
        duration: 14400.,
        peak: 0.015020401217,
        lateral: 4.69304990768,
        base: 7.05019378662,
        ..Hill::default()
    };
    let mut q = [0.; N + 1];
    hill.distribute(hill.surface, 1, &mut q, SourceSampling::Point)
        .unwrap();
    let endpoint = |i: usize| q[i] + hill.lateral / 86400. + hill.base / 86400.;
    assert_eq!(endpoint(1), 0.00863360147923);
    assert_eq!(endpoint(2), 0.00926137901843);
}

#[test]
fn empty_confluence_with_lateral_loss_before_a_short_pulse() {
    // Subtle-shipowner 1987 day 116. WSHCHR at element 43 starts with
    // 31 dry segments after day 115. Element 38 supplies one wet endpoint.
    let geometry = Geometry {
        width: 0.305,
        length: 187.3,
        slope: 0.028655,
        rough: 0.04,
        focal: 0.305 * 19.99 / 8.,
        critical_outlet: true,
    };
    let mut reach = Reach {
        nodes: vec![0.; 32],
        prev_ref: 1.04523181221e-8,
        ..Reach::default()
    };
    let mut upstream = [0.; N + 1];
    upstream[47] = 1.07876037e-8;
    let hills = [0.007176004, 0.00196636, 0.].map(|base| Hill {
        base,
        ..Hill::default()
    });
    let (out, volume, _) = reach
        .route_network(
            &geometry,
            &hills,
            0.,
            0.00914883614,
            &[&upstream],
            &mut Manning::default(),
        )
        .unwrap();
    // The attenuated positive samples carry a small accepted export.
    assert!(out.iter().all(|&q| (0. ..1e-8).contains(&q)));
    assert!(volume > 0. && volume < upstream[47] * DT);
}

#[test]
fn native_parabolic_mc4_routes_late_pulse_through_midnight() {
    // Forest 9a5d097fc tests/native/mc_reference_driver.for, input "4 1 0 144",
    // with ishape(1)=3 and chnz(1)=1. Day 3 samples are q1(step,1) in m³/s.
    let g = Geometry {
        width: 3.,
        length: 5000.,
        slope: 0.001,
        rough: 0.05,
        focal: 0.375,
        critical_outlet: false,
    };
    let mut reach = Reach::default();
    let mut manning = Manning::default();
    let hills = std::array::from_fn(|_| Hill::default());
    for day in 1..=6 {
        let mut inlet = [0.; N + 1];
        if day == 2 {
            inlet[138..144].fill(100. / 3600.);
        }
        let (out, volume, _) = reach
            .route_network(&g, &hills, 0., 0., &[&inlet], &mut manning)
            .unwrap();
        let expected_store = if day == 2 { 100. } else { 0. };
        assert!(
            (reach.storage - expected_store).abs() < 0.001,
            "day {day}: {}",
            reach.storage
        );
        if day == 3 {
            assert!(
                (volume - 99.9999008).abs() < 0.0002,
                "day {day} volume {volume}"
            );
            for (step, expected) in [
                (15, 4.04410194e-8),
                (30, 2.36827577e-3),
                (40, 1.19551979e-2),
                (50, 2.34556105e-3),
                (65, 2.73734668e-6),
                (72, 3.35092771e-8),
            ] {
                assert!(
                    (out[step] / expected - 1.).abs() < 5e-5,
                    "day {day} step {step}: {} vs {expected}",
                    out[step]
                );
            }
        } else {
            assert!(out.iter().all(|&q| (0. ..1e-8).contains(&q)), "day {day}");
            assert!(volume < 0.0002, "day {day} volume {volume}");
        }
    }
}

#[test]
fn midnight_only_mc4_export_counts_half_an_interval() {
    // Forest test_channel_interfaces.py seeds the entering outlet at 1.1e-8
    // m³/s with no new water. MC4 publishes half the boundary interval.
    let g = Geometry {
        width: 3.,
        length: 5000.,
        slope: 0.001,
        rough: 0.05,
        focal: 0.375,
        critical_outlet: false,
    };
    let mut reach = Reach {
        nodes: vec![0.; 102],
        prev_ref: 0.5,
        prev_outlet: 1.1e-8,
        storage: 300. * f64::from(1.1e-8_f32),
        ..Reach::default()
    };
    *reach.nodes.last_mut().unwrap() = reach.prev_outlet;
    let hills = std::array::from_fn(|_| Hill::default());
    let (out, volume, _) = reach.route(&g, &hills, 0., 0.).unwrap();
    assert_eq!(out[0], 1.1e-8);
    assert!(out[1..].iter().all(|&q| q == 0.));
    assert_eq!(volume, 0.5 * DT * out[0]);
    assert_eq!(peak_time(&out, out[0]), 0);
}

#[test]
fn trace_pulse_crosses_old_threshold_without_instant_outflow() {
    let geometry = Geometry {
        width: 3.,
        length: 5000.,
        slope: 0.001,
        rough: 0.05,
        focal: 0.375,
        critical_outlet: false,
    };
    let hills = std::array::from_fn(|_| Hill::default());
    // Native MC4 driver cases 12, 14, 13, respectively (600-second grid).
    for (volume, store) in [
        (7.19999e-5, 7.19283271e-5),
        (7.2e-5, 7.19285745e-5),
        (7.20001e-5, 7.19286400e-5),
    ] {
        let mut reach = Reach::default();
        let mut manning = Manning::default();
        reach.route(&geometry, &hills, 0., 0.).unwrap();
        let mut inlet = [0.; N + 1];
        inlet[138..144].fill(volume / 3600.);
        let (out, exported, _) = reach
            .route_network(&geometry, &hills, 0., 0., &[&inlet], &mut manning)
            .unwrap();
        assert!(out.iter().all(|&q| (0. ..1e-8).contains(&q)));
        assert!(exported < 0.002 * volume);
        assert!((f64::from(exported) + reach.storage - f64::from(volume)).abs() < 2e-10);
        // Native MC4OUT reports "store" after an oscillatory trace.
        // At 0.00259 m/s, six steps travel only 9.3 m in this 5 km reach.
        assert!(reach.storage >= store);
        assert_eq!(exported, 0.);
        assert_eq!(reach.storage, 6. * f64::from(DT) * f64::from(inlet[138]));
        assert_eq!(reach.prev_ref, inlet[138] * 0.5);
        let interior = reach.nodes.clone();
        reach.route(&geometry, &hills, 0., 0.).unwrap();
        assert_eq!(reach.prev_ref, inlet[138] * 0.5);
        assert_ne!(reach.nodes, interior);
    }
}

#[test]
fn short_reach_delivers_trace_pulse_after_transit() {
    let geometry = Geometry {
        width: 3.,
        length: 6.,
        slope: 0.001,
        rough: 0.05,
        focal: 0.375,
        critical_outlet: false,
    };
    let hills = std::array::from_fn(|_| Hill::default());
    let mut inlet = [0.; N + 1];
    inlet[138..144].fill(7.19999e-5 / 3600.);
    let mut reach = Reach::default();
    let (out, volume, _) = reach
        .route_network(
            &geometry,
            &hills,
            0.,
            0.,
            &[&inlet],
            &mut Manning::default(),
        )
        .unwrap();
    assert!((volume - 3.17711165e-5).abs() < 2e-10);
    assert!((f64::from(volume) + reach.storage - 7.19999e-5).abs() < 2e-10);
    let (recession, drained, _) = reach.route(&geometry, &hills, 0., 0.).unwrap();
    assert_eq!(recession[0], out[N]);
    assert!(recession.iter().any(|&q| q > 0. && q < EPS));
    assert!((f64::from(volume + drained) + reach.storage - 7.19999e-5).abs() < 2e-10);
    let first = out.iter().position(|&rate| rate > 0.).unwrap();
    assert_eq!(first, 139);
}

#[test]
fn midnight_trace_undershoot_leaves_only_supplied_water_for_recession() {
    // Forest native case 16 puts only the last half-interval on the first day.
    let g = Geometry {
        width: 3.,
        length: 6.,
        slope: 0.001,
        rough: 0.05,
        focal: 0.375,
        critical_outlet: false,
    };
    let hills = std::array::from_fn(|_| Hill::default());
    let mut reach = Reach::default();
    let mut manning = Manning::default();
    reach.route(&g, &hills, 0., 0.).unwrap();
    let mut inlet = [0.; N + 1];
    let rate = 7.19999e-5 / 3600.;
    inlet[N] = rate;
    let (first, volume, _) = reach
        .route_network(&g, &hills, 0., 0., &[&inlet], &mut manning)
        .unwrap();
    assert_eq!(volume, 0.);
    assert!((reach.storage - 300. * f64::from(rate)).abs() < 1e-11);
    inlet.fill(0.);
    inlet[..6].fill(rate);
    let (second, volume, _) = reach
        .route_network(&g, &hills, 0., 0., &[&inlet], &mut manning)
        .unwrap();
    assert_eq!(first[N], second[0]);
    assert!((volume - 7.19999e-5).abs() < 2e-10);
    assert!(reach.storage < 2e-10);
}

#[test]
fn mc4_acceptance_preserves_positive_rates_and_shared_midnight() {
    let mut trace = [1e-10; N + 1];
    let original = trace;
    assert_eq!(accept_mc4_outlet(original[0], &mut trace, 1.), 1.);
    assert_eq!(trace, original);

    // Only the already accepted midnight half-step can leave this reach.
    let mut dry = [0.; N + 1];
    dry[0] = 0.25;
    assert_eq!(accept_mc4_outlet(0., &mut dry, 80.), 5.);
    assert_eq!(dry[0], 0.25);
    assert!(dry[1..].iter().all(|&q| q == 0.));
}

#[test]
fn baseflow_is_reported_once_at_the_admitting_channel() {
    let hills = |base| {
        [base, 0., 0.].map(|base| Hill {
            base,
            lateral: 12.,
            ..Hill::default()
        })
    };
    for pulse in [100., 0., 200.] {
        let mut head = hills(pulse);
        let (held, admitted) = channel_baseflow(&mut head, 0., 40000., Some(5.));
        assert_eq!((held, admitted), (pulse, 0.));
        assert_eq!(head[0].base, 0.);
        let mut middle = hills(0.4 * pulse);
        let (held, admitted) = channel_baseflow(&mut middle, held, 50000., Some(5.));
        assert_eq!((held, admitted), (0., 1.4 * pulse));
        assert_eq!(middle[2].base, pulse);
        assert_eq!(
            channel_baseflow(&mut hills(0.), held, 60000., Some(5.)),
            (0., 0.)
        );
    }
    let mut disabled = hills(100.);
    assert_eq!(channel_baseflow(&mut disabled, 0., 50000., None), (0., 0.));
    assert_eq!(disabled[0].base, 0.);
}

// Grand Lake, element 2. Distinguish hourly volume inputs from accepted
// upstream endpoint samples, including on the dry date after a late pulse.
pub(super) fn grand_lake() -> Geometry {
    Geometry {
        width: 0.7,
        length: 894.,
        slope: 0.03,
        rough: 0.04,
        focal: 0.7 * 19.99 / 8.,
        critical_outlet: true,
    }
}

pub(super) fn check_supply(out: &Rates, delta: f32, supply: f64) {
    let export = out
        .windows(2)
        .map(|pair| 0.5 * f64::from(DT) * (f64::from(pair[0]) + f64::from(pair[1])))
        .sum::<f64>();
    // Allow one REAL rounding per time step at the transported volume scale.
    let bound =
        N as f64 * f64::from(f32::EPSILON) * (export + f64::from(delta).abs() + supply.abs());
    assert!(
        (export + f64::from(delta) - supply).abs() <= bound,
        "export {export}, storage change {delta}, supplied {supply}"
    );
}

#[test]
fn grand_lake_hourly_head_budget() {
    let mut hills = std::array::from_fn(|_| Hill::default());
    let mut hours = [0.; 24];
    hours[..2].copy_from_slice(&[3352.212, 46.415894]);
    hills[2] = Hill {
        hourly: Some(&hours),
        surface: 3398.6277,
        lateral: 154.24696,
        ..Default::default()
    };
    let mut reach = Reach::default();
    let local = 46.852024;
    let loss = 2.4282227;
    let (out, _, delta) = reach.route(&grand_lake(), &hills, local, loss).unwrap();
    check_supply(
        &out,
        delta,
        f64::from(hills[2].surface) + f64::from(hills[2].lateral) + f64::from(local)
            - f64::from(loss),
    );
}

#[test]
fn grand_lake_hourly_pulse_and_tributary() {
    for slot in 0..3 {
        for sampling in [SourceSampling::Point, SourceSampling::IntervalAverage] {
            let mut reach = Reach {
                sampling,
                ..Default::default()
            };
            let mut prior = 0.;
            for day in 0..3 {
                let mut hills = std::array::from_fn(|_| Hill::default());
                let mut hours = [0.; 24];
                let mut parent = [0.; N + 1];
                if day == 1 {
                    hours[23] = 360.;
                    parent[N] = 0.01;
                } else if day == 2 {
                    parent[0] = 0.01;
                }
                hills[slot].surface = hours[23];
                hills[slot].hourly = Some(&hours);
                let (out, _, delta) = reach
                    .route_network(
                        &grand_lake(),
                        &hills,
                        0.,
                        0.,
                        &[&parent],
                        &mut Manning::default(),
                    )
                    .unwrap();
                assert_eq!(out[0], prior);
                prior = out[N];
                let tributary = if day == 0 { 0. } else { 3. };
                check_supply(&out, delta, f64::from(hours[23]) + tributary);
            }
        }
    }
}

#[test]
fn a_future_pulse_cannot_change_the_accepted_prefix() {
    for length in [894., 5000.] {
        let g = Geometry {
            length,
            ..grand_lake()
        };
        for slot in [0, 2] {
            let run = |last: f64| {
                let mut hills: [Hill; 3] = Default::default();
                let mut amounts = Box::new([[0.; 6]; N]);
                amounts[0][0] = 600.;
                amounts[N - 1][0] = last;
                hills[slot].surface = (600. + last) as f32;
                hills[slot].intervals = Some(crate::pass_store::Intervals::Full(&amounts));
                let mut r = Reach {
                    interval: Some(Box::default()),
                    ..Default::default()
                };
                let (q, vol, _) = r.route(&g, &hills, 0., 0.).unwrap();
                let grid = r.interval.unwrap();
                let total = 600. + last;
                assert!(
                    (f64::from(vol) + r.storage - total).abs() <= f64::from(f32::EPSILON) * total
                );
                (q, grid.storage)
            };
            let (q0, s0) = run(0.);
            let (q1, s1) = run(1200.);
            for i in 1..N {
                assert_eq!(q0[i], q1[i], "step {i}, length {length}, slot {slot}");
                assert_eq!(s0[i - 1], s1[i - 1]);
            }
        }
    }
}

#[test]
fn reference_expires_by_elapsed_steps_even_across_a_report() {
    let mut history = Reference::default();
    let mut q = history.next(2., 0., true);
    assert_eq!(q, 1.);
    for _ in 1..N {
        q = history.next(0.25, q, false);
        assert_eq!(q, 1.);
    }
    q = history.next(0.25, q, false);
    assert_eq!(q, 0.125);
    assert_eq!(history.next(0.25, q, false), 0.125);
    for _ in 0..=N {
        assert_eq!(history.next(0., q, false), q);
    }
    assert_eq!(history.next(0., q, true), 0.);
    assert_eq!(history.next(0.125, 0., true), 0.0625);
}

#[test]
fn a_representable_tail_survives_projection_onto_many_cells() {
    // Grand Lake day 79. The uniform projection rounds to zero in each
    // of 18 cells. Two complete endpoint volumes can still be reported.
    let quantum = f64::from(f32::from_bits(1)) * f64::from(DT);
    let mut r = Reach {
        prev_ref: 0.00002439165,
        nodes: vec![0.; 19],
        storage: 2.5 * quantum,
        ..Default::default()
    };
    let (q, _, _) = r.route(&grand_lake(), &Default::default(), 0., 0.).unwrap();
    let export = q
        .windows(2)
        .map(|pair| 300. * (f64::from(pair[0]) + f64::from(pair[1])))
        .sum::<f64>();
    assert_eq!(export, 2. * quantum);
    assert_eq!(r.storage, 0.5 * quantum);
}

#[test]
fn capped_crest_uses_accepted_stock_on_the_falling_limb() {
    // Simplify the 1990 day 50 outlet pulse at element 1909 to a single
    // upstream endpoint. Each adjacent interval supplies Q dt/2. On a
    // fast one-cell reach K(1-X) < dt/2, both computed outlets exceed
    // the shared-endpoint budget. Each can deliver exactly Q/2. After
    // those two ordinates only the closing half step remains in storage.
    let g = Geometry {
        length: 434.6,
        width: 0.6,
        slope: 0.01,
        rough: 0.04,
        focal: 0.6 * 19.99 / 8.,
        critical_outlet: true,
    };
    for peak in [677.7547_f32, 29.192394] {
        let grid = McGrid::new(&g, peak / 2., &mut Manning::default(), false);
        assert_eq!(grid.n, 1);
        assert!(grid.c1 > 0.5 && grid.tk * (1. - grid.cx) < DT / 2.);
        for start in [1, N] {
            let mut reach = Reach::default();
            let mut inlet = [0.; N + 1];
            inlet[start] = peak;
            let mut route = |rates: &Rates| {
                reach
                    .route_network(
                        &g,
                        &Default::default(),
                        0.,
                        0.,
                        &[rates],
                        &mut Manning::default(),
                    )
                    .unwrap()
                    .0
            };
            let first = route(&inlet);
            let mut next = [0.; N + 1];
            next[0] = inlet[N];
            let second = route(&next);
            let tail = first[start..]
                .iter()
                .chain(&second[1..])
                .copied()
                .collect::<Vec<_>>();
            assert_eq!(&tail[..2], &[peak / 2.; 2]);
            assert!(tail[2..].iter().all(|q| *q == 0.));
            assert_eq!(reach.storage, 0.);
        }
    }
}

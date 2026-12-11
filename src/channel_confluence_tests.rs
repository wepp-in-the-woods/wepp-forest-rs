use super::*;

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
    let (_, volume, _) = reach
        .route_network(
            &geometry,
            &hills((5.91537905, 0.273134679), (4.21871042, 0.141037285)),
            0.,
            0.97959137,
            &[&left, &right],
            &mut manning,
        )
        .unwrap();
    assert!((volume - 76.5061).abs() < 0.0002);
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
    let (flow, volume, _) = reach
        .route_network(
            &geometry,
            &hills((13.8719206, 0.535343945), (9.89386272, 0.27643308)),
            0.,
            0.698669434,
            &[&left, &right],
            &mut manning,
        )
        .unwrap();
    for (index, expected) in [(0, 0.000885487185), (4, 0.00165648735), (12, 0.00225049676)] {
        assert!(
            (flow[index] - expected).abs() < 1e-8,
            "{index}: {}",
            flow[index]
        );
    }
    assert!((volume - 191.51698).abs() < 0.001);
    assert!((reach.storage - 1.51943).abs() < 0.0001);
}

#[test]
fn mann_reuses_the_last_depth_only_within_the_same_channel() {
    // Forest b96bfced subtle-shipowner element 41, 1990 day 153.
    let g = Geometry {
        width: 0.8,
        length: 1425.8,
        slope: 0.0301611945,
        rough: 0.04,
        focal: 0.8 * 19.99 / 8.,
        critical_outlet: true,
    };
    let mut manning = Manning::default();
    manning.select(41);
    let qref = 1.02660749235e-6;
    let inlet = 4.87944902261e-8;
    let y = manning.depth(&g, qref);
    assert!((y - 0.000536902517).abs() < 1e-9);
    assert_eq!(manning.depth(&g, inlet), y);
    assert!((manning.storage(&g, inlet, 0.) - 0.0334385112).abs() < 1e-7);
    manning.select(42);
    assert!(manning.depth(&g, inlet) < y);
}

#[test]
fn top_fed_day_204_cached_depth_preserves_the_cunge_width() {
    let g = Geometry {
        width: 0.7,
        length: 894.,
        slope: 0.001,
        rough: 0.04,
        focal: 0.7 * 19.99 / 8.,
        critical_outlet: true,
    };
    // MANN entering this day retains its final solution from day 203.
    // WSHCHR has already restored BW to the channel bottom width.
    let mut manning = Manning {
        channel: 1,
        previous: Some((5.59924728805e-7, 0.000918719684705)),
        width: g.width,
    };
    assert_eq!(manning.depth(&g, 2.79962364402e-7), 0.000918719684705);
    assert_eq!(manning.width, 0.7);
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
    assert!((out[47] - 1.06377724e-8).abs() < 1e-14);
    assert!((volume - 6.38266346e-6).abs() < 6e-12);
    assert_eq!(out.iter().filter(|q| **q > 0.).count(), 1);
}

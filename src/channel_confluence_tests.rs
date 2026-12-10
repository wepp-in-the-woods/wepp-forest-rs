use super::*;

// WSHCHR in release b96bfced, 1986 days 1 and 2. Element 43 receives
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
    let left = continued(&[0.000429929525, 0.000429929525, 0.000429929583]);
    let right = continued(&[0.000344809116, 0.000344809087]);
    let (_, volume, _) = reach
        .route_network(
            &geometry,
            &hills((5.91537905, 0.273134679), (4.21871042, 0.141037285)),
            0.,
            0.97959137,
            &[&left, &right],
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
        )
        .unwrap();
    for (index, expected) in [(0, 0.000885487185), (4, 0.00166489393), (12, 0.00225049676)] {
        assert!(
            (flow[index] - expected).abs() < 1e-8,
            "{index}: {}",
            flow[index]
        );
    }
    assert!((volume - 191.544).abs() < 0.001);
    assert!((reach.storage - 1.51943).abs() < 0.0001);
}

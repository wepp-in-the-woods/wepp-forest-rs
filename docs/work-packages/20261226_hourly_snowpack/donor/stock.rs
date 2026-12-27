#[test]
fn isolated_lateral_debit() {
    use openwepp_input_contract::parsers::soil as input;
    // Forest INPUT adds one cell to the listed 1400 mm profile.
    let profile = input::parse_soil(
        "7778\nprobe\n1 1\n'Soil' 'SIL' 1 .16 .75 5282180 .015 3.5\n1400 1.38 32.4 1 .239 .081 14.2 14 .25 12.5 0\n1 10000 .01\n",
        Default::default()).unwrap();
    let mut c = soil::Column::new(&profile, 0, true).unwrap();
    assert_eq!(c.layers.len(), 9);
    for l in &mut c.layers {
        l.st = 0.;
    }
    let before = 0.04061859846115112 as Depth;
    let l = c.layers.last_mut().unwrap();
    assert_eq!(l.threshold, 0.0406145304441452_f32);
    l.st = before;
    let (q, up, tile) = c.drain_hourly(0., 0.2, 80., None);
    let after = c.layers.last().unwrap().st;
    assert!(q > 0. && up == 0. && tile == 0.);
    eprintln!(
        "STOCK,{DISTRIBUTED},{},{},{}",
        f64::from(before),
        f64::from(q),
        f64::from(after)
    );
    if DISTRIBUTED {
        assert!((q - (before - after)).abs() <= Depth::EPSILON * before);
    } else {
        assert!(q < (before - before.next_down()) / 2.);
        assert_eq!(before, after);
    }
}

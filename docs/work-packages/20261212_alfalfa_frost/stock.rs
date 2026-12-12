
#[test]
fn alfalfa_shallow_stock() {
    use openwepp_input_contract::parsers::soil as input;
    let profile = input::parse_soil(
        include_str!("p2.sol"),
        input::SoilParserOptions {
            mode: input::ParserMode::Compatibility,
            allow_legacy_aliases: true,
            ..Default::default()
        },
    ).unwrap();
    let mut col = Column::new(&profile, 0, true).unwrap();
    let mut vals = include_str!("stock.txt").split_whitespace()
        .map(|v| v.parse::<f32>().unwrap());
    let _front = vals.next().unwrap();
    let mut expected = 0.0_f64;
    for l in &mut col.layers {
        let [dz, wp, frozen, frzw, st, liquid, ice] =
            std::array::from_fn(|_| vals.next().unwrap());
        assert!((ice - (frzw + wp * frozen)).abs() < 1e-9);
        (l.dz, l.wp, l.ice, l.st) = (dz, wp, frzw, st);
        expected += f64::from(liquid) + f64::from(ice);
    }
    assert!(vals.next().is_none());
    println!("Column::total (mm) {:.8}", f64::from(col.total()) * 1000.);
    assert!((f64::from(col.total()) - expected).abs() < 5e-8);
}

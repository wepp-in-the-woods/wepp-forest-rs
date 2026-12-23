// Append to a scratch copy of src/continuous/soil.rs.
#[test]
fn calibrated_layer_mapping() {
    use openwepp_input_contract::parsers::soil::{ParserMode, SoilParserOptions, parse_soil};
    let mode = if DISTRIBUTED { "D" } else { "S" };
    for h in 1..=601 {
        let text = std::fs::read_to_string(format!("runs/p{h}.sol")).unwrap();
        let mut profile = parse_soil(
            &text,
            SoilParserOptions {
                mode: ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        for i in 0..profile.ofes.len() {
            let column = Column::new(&profile, i, true).unwrap();
            for layer in &mut profile.ofes[i].layers {
                layer.anisotropy_ratio = Some(1.);
            }
            // A unit reference isolates the multiplier after remapping, even
            // when harmonic vertical and arithmetic lateral Ks differ.
            let unit = Column::new(&profile, i, true).unwrap();
            let mut z = 0.;
            for (j, (layer, base)) in column.layers.iter().zip(unit.layers.iter()).enumerate() {
                z += layer.dz;
                println!(
                    "DEPTH,{mode},{h},{},{},{z},{},{},{}",
                    i + 1,
                    j + 1,
                    layer.lateral_k,
                    base.lateral_k,
                    layer.ks
                );
            }
        }
    }
}

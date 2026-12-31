// Append only to the scratch copy of src/continuous/soil.rs.
// The same module is compiled in both hydrology modes.
#[test]
fn horizon_accounting() {
    use std::io::Write;
    use std::path::Path;

    let mode = if DISTRIBUTED { "D" } else { "S" };
    let mut out = std::fs::File::create(format!("cells-{mode}.csv")).unwrap();
    writeln!(out, "case,ofe,layer,dz,ks,fc,wp,por,cpm").unwrap();
    let mut files = std::fs::read_dir(format!("inputs-{mode}"))
        .unwrap()
        .map(|p| p.unwrap().path())
        .collect::<Vec<_>>();
    files.sort();
    for path in files {
        let name = Path::new(&path).file_stem().unwrap().to_str().unwrap();
        let profile = crate::soil_input::read(&path).unwrap();
        for i in 0..profile.ofes.len() {
            let column = Column::new(&profile, i, true).unwrap();
            for (j, l) in column.layers.iter().enumerate() {
                writeln!(
                    out,
                    "{name},{},{},{},{},{},{},{},{}",
                    i + 1,
                    j + 1,
                    f64::from(l.dz) * 1000.,
                    f64::from(l.ks) * 3.6e6,
                    f64::from(l.theta_fc),
                    f64::from(l.wp),
                    f64::from(l.por),
                    f64::from(l.cpm)
                )
                .unwrap();
            }
        }
    }
}

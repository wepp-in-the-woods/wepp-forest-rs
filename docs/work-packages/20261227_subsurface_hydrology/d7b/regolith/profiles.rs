// Append only in a scratch archive. Read the unmodified D7b profiles.
#[test]
fn regolith_limits() {
    use std::io::Write;
    use std::path::Path;

    if !DISTRIBUTED {
        return;
    }
    let mut out = std::fs::File::create("limits.csv").unwrap();
    writeln!(out, "basin,hill,ofe,layer,dz,wp,fc,por,cpm").unwrap();
    for (basin, case, count) in [("cedar", "map", 864), ("blackwood", "blackwood", 601)] {
        for i in 1..=count {
            let f = format!("archive/{case}/runs/p{i}.sol");
            let profile = crate::soil_input::read(Path::new(&f)).unwrap();
            for j in 0..profile.ofes.len() {
                let c = Column::new(&profile, j, true).unwrap();
                for (layer, l) in c.layers.iter().enumerate() {
                    writeln!(
                        out,
                        "{basin},{i},{},{},{},{},{},{},{}",
                        j + 1,
                        layer + 1,
                        f64::from(l.dz) * 1000.,
                        l.wp,
                        l.theta_fc,
                        l.por,
                        l.cpm
                    )
                    .unwrap();
                }
            }
        }
    }
}

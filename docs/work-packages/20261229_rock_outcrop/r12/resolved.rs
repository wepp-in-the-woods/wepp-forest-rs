//! Compare the profiles the model reads after resolving specialization.
use std::{env, path::Path};

fn main() {
    let root = env::args().nth(1).unwrap();
    println!(
        "model,hill,ofe,layer,bottom_mm,ksat_mm_h,anisotropy,bulk_density,fragments_pct,fc,wp,initial_fraction,ki,kr,shear_pa"
    );
    for hill in 1..=864 {
        for arm in ["D0", "F", "E", "C"] {
            let file = if arm == "D0" {
                "D0.yaml".to_owned()
            } else {
                format!("p{hill}.soil.yaml")
            };
            let path = Path::new(&root).join(arm).join(hill.to_string()).join(file);
            let profile = wepp_forest_rs::soil_input::read(&path).unwrap().profile;
            for (i, o) in profile.ofes.iter().enumerate() {
                assert!(!o.layers.is_empty());
                for (j, l) in o.layers.iter().enumerate() {
                    println!(
                        "{arm},{hill},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                        i + 1,
                        j + 1,
                        l.depth_mm,
                        l.ksat_mm_h.unwrap(),
                        l.anisotropy_ratio.unwrap(),
                        l.bulk_density_g_cm3.unwrap(),
                        l.rock_frag_pct,
                        l.fc_measured.unwrap(),
                        l.wp_measured.unwrap(),
                        o.sat,
                        o.ki,
                        o.kr,
                        o.shcrit
                    );
                }
            }
        }
    }
}

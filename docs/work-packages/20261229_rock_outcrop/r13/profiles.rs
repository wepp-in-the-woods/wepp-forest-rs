// Read only. Link the pinned Forest library used by the hill replay.
use std::{env, path::Path};
fn main() {
    let root = env::args().nth(1).unwrap();
    println!("case,hill,ofe,layer,bottom_mm,ratio");
    for i in 1..=601 {
        for (arm, extension) in [("A", "sol"), ("C", "soil.yaml"), ("F", "soil.yaml")] {
            let name = format!("{root}/{arm}/{i}/p{i}.{extension}");
            let resolved = wepp_forest_rs::soil_input::read(Path::new(&name)).unwrap();
            for (j, o) in resolved.profile.ofes.iter().enumerate() {
                for (k, l) in o.layers.iter().enumerate() {
                    println!(
                        "{arm},{i},{},{},{},{}",
                        j + 1,
                        k + 1,
                        l.depth_mm,
                        l.anisotropy_ratio.unwrap()
                    );
                }
            }
        }
    }
}

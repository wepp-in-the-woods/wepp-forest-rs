// Manufactured contact. Only the first column can supply lateral water.
// No basal drainage, interception, ET, evolving frost or groundwater.
pub(super) fn fixture(i: usize, reverse: bool, frozen: bool) -> Column {
    let n = if (i == 0) ^ reverse { 4 } else { 2 };
    let layers = (0..n)
        .map(|_| {
            let dz = 0.125f32;
            let ul = dz / 4.;
            let ice = if i == 1 && frozen {
                f64::from(ul) / 2.
            } else {
                0.
            };
            let st = if i == 2 { 0. } else { f64::from(ul) - ice };
            let ks = 1e-6f32;
            Layer {
                dz,
                ul,
                st,
                ice,
                fc: ul / 2.,
                ks,
                frost_k: if ice > 0. { 0. } else { ks },
                lateral_k: if i == 0 { ks } else { 0. },
                ..Default::default()
            }
        })
        .collect();
    Column {
        layers,
        geom: 0.,
        early: [0.; 10],
        opening: [0.; 10],
        down: [0.; 10],
        incoming: [0.; 10],
        potential: [0.; 10],
        switched: [0; 10],
        rise: [0.; 10],
        flows: None,
        bottom: BottomBoundary::Legacy { bed_k: Some(0.) },
        daily_anisotropy: None,
        count_disconnected_wet_layers: false,
        floor: None,
        cover_ks: None,
    }
}

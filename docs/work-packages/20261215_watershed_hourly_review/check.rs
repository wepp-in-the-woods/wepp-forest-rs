use openwepp_input_contract::parsers::hbp::{self, HbpLatestEventState as Event};
fn main() {
    println!(
        "hill,year,j,water,sediment,wet,dirty,peakq,peaks,v_error,kg_error,gross_error,slow,base,diam,shift_kg"
    );
    for arg in std::env::args().skip(1) {
        let path = std::path::Path::new(&arg);
        let hill = &path.file_stem().unwrap().to_str().unwrap()[1..];
        let (mut l, mut b) = (0., 0.);
        hbp::visit_hbp_days_with_event_layout(
            &std::fs::read(path).unwrap(),
            path,
            hbp::HbpParseOptions {
                expected_hillslope_id: None,
            },
            hbp::EventLayout::HourlySurfaces,
            |r| match r {
                Event::EventPayload(e) => {
                    let q = &e.hourly_runoff_volume_m3;
                    let s = &e.hourly_sediment_mass_kg;
                    assert_eq!((q.len(), s.len()), (24, 24));
                    let peak = |x: &[f64]| {
                        x.iter()
                            .position(|v| *v == x.iter().copied().fold(0., f64::max))
                            .unwrap()
                            + 1
                    };
                    let v = q.iter().sum::<f64>();
                    let m = s.iter().sum::<f64>();
                    let c = e.sediment_concentration_kg_m3.iter().sum::<f64>() * e.runoff_volume_m3;
                    let shift = if v > 0. {
                        0.5 * s
                            .iter()
                            .zip(q)
                            .map(|(m_i, v_i)| (m_i - m * v_i / v).abs())
                            .sum::<f64>()
                    } else {
                        m
                    };
                    let d = e
                        .particle_diameter_m
                        .iter()
                        .map(|x| x.to_string())
                        .collect::<Vec<_>>()
                        .join("/");
                    println!(
                        "{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{shift}",
                        hill,
                        e.calendar_year,
                        e.julian_day,
                        v,
                        m,
                        q.iter().filter(|v| **v > 0.).count(),
                        s.iter().filter(|v| **v > 0.).count(),
                        peak(q),
                        peak(s),
                        v - e.runoff_volume_m3,
                        m - c,
                        m - e.total_detachment_kg + e.total_deposition_kg,
                        e.subsurface_flow_volume_m3 + e.tile_drainage_volume_m3,
                        e.baseflow_volume_m3,
                        d
                    );
                }
                Event::NoEvent(e) => {
                    l += e.subsurface_flow_volume_m3.unwrap_or_default()
                        + e.tile_drainage_volume_m3.unwrap_or_default();
                    b += e.baseflow_volume_m3;
                }
            },
        )
        .unwrap();
        eprintln!("{hill},{l},{b}");
    }
}

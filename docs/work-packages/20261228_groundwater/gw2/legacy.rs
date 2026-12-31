// Compile against the pre-GW3 parser. verify.py supplies the manifest expectations.
use openwepp_input_contract::parsers::{
    chaninp,
    hbp::{EventLayout, HbpLatestEventState, HbpParseOptions, visit_hbp_days_with_event_layout},
    slope, soil, watershed_channel as channel, watershed_structure as topology,
};
use std::{env, fs, path::Path};

fn controls(dir: &Path) {
    let read = |name| fs::read_to_string(dir.join(name)).unwrap();
    let network = topology::parse_watershed_structure_from_str(
        &read("pw0.str"),
        topology::WatershedStructureParseOptions::strict(3, 1),
    )
    .unwrap();
    let row = &network.rows[0];
    assert_eq!(
        (row.element_id, row.nhleft, row.nhrght, row.nhtop),
        (4, 1, 2, 3)
    );
    let params =
        channel::parse_watershed_channel_from_str(&read("pw0.chn"), Default::default()).unwrap();
    assert_eq!((params.ipeak, params.nchan), (4, 1));
    let routing = chaninp::parse_chaninp_from_path(
        dir.join("chan.inp"),
        chaninp::ChaninpParseOptions::strict(params.ipeak, params.nchan),
        &[row.element_id].into_iter().collect(),
    )
    .unwrap()
    .options
    .unwrap();
    assert_eq!((routing.dtchr_norm_s, routing.cbase_m3_s_m2), (600, 0.));
    let bed = soil::parse_soil(&read("pw0.sol"), Default::default()).unwrap();
    assert!(!bed.restrictive_layer.unwrap().slflag);
    let slopes =
        slope::parse_slope_str(&read("pw0.slp"), slope::SlopeParserOptions::compatibility())
            .unwrap();
    assert_eq!((slopes.ofes[0].fwidth, slopes.ofes[0].slplen), (2., 100.));
}

fn main() {
    let mut args = env::args().skip(1);
    controls(Path::new(&args.next().unwrap()));
    while let Some(name) = args.next() {
        let file = Path::new(&name);
        let hill = args.next().unwrap().parse().unwrap();
        let expected: usize = args.next().unwrap().parse().unwrap();
        let layout = match args.next().unwrap().as_str() {
            "src3" => EventLayout::ForestSources,
            _ => EventLayout::HourlySurfaces,
        };
        let mut count = 0;
        let result = visit_hbp_days_with_event_layout(
            &fs::read(file).unwrap(),
            file,
            HbpParseOptions {
                expected_hillslope_id: Some(hill),
            },
            layout,
            |day| {
                if count == 0 {
                    let (base, seep) = match day {
                        HbpLatestEventState::EventPayload(d) => {
                            assert_eq!(hill, 1);
                            assert_eq!(d.runoff_volume_m3, 4.);
                            if let Some(grid) = d.intervals {
                                assert_eq!(grid[0], [1., 1., 2., 0., 0., 0.]);
                                assert_eq!(grid[143], [3., 0., 0., 3., 4., 5.]);
                            }
                            (d.baseflow_volume_m3, d.deep_seepage_volume_m3)
                        }
                        HbpLatestEventState::NoEvent(d) => {
                            assert_eq!(hill, 3);
                            (d.baseflow_volume_m3, d.deep_seepage_volume_m3)
                        }
                    };
                    assert_eq!((base, seep), (0.0625, 0.03125));
                }
                count += 1;
            },
        );
        assert_eq!(result.is_ok(), expected > 0, "{} {:?}", name, result.err());
        assert_eq!(count, expected, "{name}");
    }
}

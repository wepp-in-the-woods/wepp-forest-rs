// Cross entering profile, soil entry and vertical calculation over the pulse.
// No evaporation or root extraction occurs in hours 13 through 23.
#[test]
fn h572_hourly_swap() {
    use openwepp_input_contract::parsers::soil::{ParserMode, SoilParserOptions, parse_soil};
    use std::io::Write;
    if !DISTRIBUTED {
        return;
    }
    let series = |m: &str| {
        let log = std::fs::read_to_string(format!("../trace/{m}-572.log")).unwrap();
        let a: Vec<Vec<f64>> = log
            .lines()
            .filter_map(|s| s.strip_prefix("BW,[2005.0, 139.0, 1.0, "))
            .map(|s| {
                s.trim_end_matches(']')
                    .split(", ")
                    .map(|v| v.parse().unwrap())
                    .collect()
            })
            .collect();
        assert_eq!(a.len(), 144);
        a
    };
    let mut out = std::fs::File::create("../results/swaps.csv").unwrap();
    writeln!(out,"ratio,profile,input_source,rule,start,hour,input_mm,l2_open_mm,l2_down_mm,l2_up_mm,l2_close_mm,shallow_mm,bottom_mm,lateral_mm,return_mm,deep_mm").unwrap();
    for k in [10, 25] {
        let raw = std::fs::read_to_string(format!("../trace/p572-{k}.sol")).unwrap();
        let parsed = parse_soil(
            &raw,
            SoilParserOptions {
                mode: ParserMode::Compatibility,
                allow_legacy_aliases: true,
                ..Default::default()
            },
        )
        .unwrap();
        let d = series(&format!("D{k}"));
        let c = series(&format!("C{k}"));
        for (profile, initial) in [('D', &d), ('C', &c)] {
            for (input_source, rain) in [('D', &d), ('C', &c)] {
                for rule in ['D', 'C'] {
                    for (start, end) in [(13, 23), (14, 14)] {
                        let mut soil = Column::new(&parsed, 0, true).unwrap();
                        let first = &initial[(start - 1) * 6..start * 6];
                        for (l, row) in soil.layers.iter_mut().zip(first) {
                            let v = |i: usize| row[i - 3];
                            assert_eq!(v(11), 0.);
                            assert_eq!(l.dz, v(9) as f32);
                            l.st = v(10) as Depth;
                            l.wp = v(12) as f32;
                            l.fc = v(13) as f32;
                            l.ul = v(14) as f32;
                            l.threshold = v(15) as f32;
                            l.frost_k = v(16) as f32;
                            l.frost_mean_k = l.frost_k;
                            l.lateral_k = v(17) as f32;
                            l.hk = v(18) as f32;
                        }
                        for hour in start..=end {
                            let ix = (hour - 1) * 6;
                            let row = &rain[ix];
                            assert_eq!(row[0], hour as f64);
                            let x = row[8 - 3] as Depth;
                            let before = stock(&soil);
                            let l2 = soil.layers[1].st;
                            soil.flows = Some(vec![]);
                            let deep = if rule == 'D' {
                                soil.percolate(x).unwrap()
                            } else {
                                soil.percolate_interior(x, true)
                            };
                            let (lat, ret, _) =
                                soil.drain_hourly(x, row[6 - 3] as f32, row[7 - 3] as f32, None);
                            let (mut down, mut up, mut shallow, mut bottom) = (0., 0., 0., 0.);
                            for f in soil.flows.as_ref().unwrap() {
                                match *f {
                                    Flow::Down(1, q) => down += q,
                                    Flow::Up(1, q) => up += q,
                                    Flow::Lateral(0, q) => shallow += q,
                                    Flow::Lateral(5, q) => bottom += q,
                                    _ => (),
                                }
                            }
                            let err = before + x as f64 - stock(&soil) - (lat + ret + deep) as f64;
                            assert!(err.abs() < 16. * f64::EPSILON * (1. + x as f64));
                            if profile == input_source && profile == rule {
                                for (j, l) in soil.layers.iter().enumerate() {
                                    assert_eq!(l.st, rain[ix + j][26 - 3] as Depth);
                                }
                            }
                            writeln!(out,"{k},{profile},{input_source},{rule},{start},{hour},{},{},{},{},{},{},{},{},{},{}",x*1e3,l2*1e3,down*1e3,up*1e3,soil.layers[1].st*1e3,shallow*1e3,bottom*1e3,lat*1e3,ret*1e3,deep*1e3).unwrap();
                        }
                    }
                }
            }
        }
    }
}

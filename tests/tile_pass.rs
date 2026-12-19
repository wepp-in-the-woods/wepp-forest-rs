//! Run via tools/replay_tile.py against staged Forest and Rust passes.
use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
use std::{collections::BTreeMap, fs, path::Path};
use wepp_forest_rs::pass_day::HillDay;

fn volumes(path: &Path, id: u32, layout: EventLayout) -> BTreeMap<(i32, u16), f64> {
    let mut tiles = BTreeMap::new();
    hbp::visit_hbp_days_with_event_layout(
        &fs::read(path).unwrap(),
        path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(id),
        },
        layout,
        |record| {
            let (date, hill) = HillDay::decode(&record).unwrap();
            let (tile, lateral) = match record {
                Event::EventPayload(e) => (e.tile_drainage_volume_m3, e.subsurface_flow_volume_m3),
                Event::NoEvent(e) => (
                    e.tile_drainage_volume_m3.unwrap_or_default(),
                    e.subsurface_flow_volume_m3.unwrap_or_default(),
                ),
            };
            assert_eq!(hill.lateral, lateral as f32 + tile as f32);
            assert!(tiles.insert(date, tile).is_none());
        },
    )
    .unwrap();
    tiles
}

#[test]
#[ignore = "requires tools/replay_tile.py histories"]
fn tile_volume_reaches_importer_once() {
    let root = std::env::var_os("WEPP_TILE_HISTORY").unwrap();
    for (case, id) in [("daily", 2), ("hourly", 2), ("rotation", 2), ("multi", 11)] {
        let dir = Path::new(&root).join(case);
        let rust = volumes(&dir.join("port.hbp"), id, EventLayout::HourlySurfaces);
        let mut expected = BTreeMap::new();
        let daily = fs::read_to_string(dir.join("daily.csv")).unwrap();
        let tile = daily
            .lines()
            .next()
            .unwrap()
            .split(',')
            .position(|k| k == "tile_mm")
            .unwrap();
        for line in daily.lines().skip(1) {
            let cells: Vec<_> = line.split(',').collect();
            let ofe = cells[0].parse::<usize>().unwrap();
            let year = cells[1].parse::<i32>().unwrap() + if id == 2 { 2013 } else { 1999 };
            let key = (year, cells[2].parse::<u16>().unwrap());
            let area = if id == 2 {
                90000.
            } else {
                [7.2, 3.6, 3.6][ofe - 1] * 33.8
            };
            *expected.entry(key).or_insert(0.) +=
                cells[tile].parse::<f64>().unwrap() * area / 1000.;
        }

        // The low-level parser also visits common-year padding.
        for (&(year, day), &volume) in &rust {
            if !expected.contains_key(&(year, day)) {
                assert_eq!(day, 366);
                assert_ne!(year % 4, 0);
                assert_eq!(volume, 0.);
            }
        }
        for (date, m3) in expected {
            let actual = rust[&date];
            assert!(
                (actual - m3).abs() < 1e-8 + 3e-7 * m3,
                "{case} {date:?}: {actual} vs {m3}"
            );
        }
    }
}

#[test]
#[ignore = "requires tools/replay_tile.py histories"]
fn native_tile_parity() {
    let root = std::env::var_os("WEPP_TILE_HISTORY").unwrap();
    let mut failures = Vec::new();
    for case in ["daily", "hourly", "rotation"] {
        let dir = Path::new(&root).join(case);
        let rust = volumes(&dir.join("port.hbp"), 2, EventLayout::HourlySurfaces);
        let native = volumes(&dir.join("output/H2.hbp"), 2, EventLayout::ForestSources);
        assert_eq!(rust.len(), native.len());
        let pairs: Vec<_> = rust
            .into_iter()
            .map(|(date, actual)| {
                let reference = native[&date];
                ((reference - actual).abs(), date, reference, actual)
            })
            .collect();
        let peak = pairs.iter().max_by(|a, b| a.0.total_cmp(&b.0)).unwrap();
        println!(
            "{case} HBP m3 first {:?}, peak {peak:?}, totals {} {}",
            pairs.iter().find(|p| p.0 > 0.),
            pairs.iter().map(|p| p.2).sum::<f64>(),
            pairs.iter().map(|p| p.3).sum::<f64>()
        );
        if !peak.0.is_finite() || peak.0 >= 0.0001 {
            failures.push((case, *peak));
        }
    }
    assert!(
        failures.is_empty(),
        "tile differences ≥ 0.0001 m³: {failures:?}"
    );
}

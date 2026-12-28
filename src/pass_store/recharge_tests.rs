// Manual shared cross-repository qualification. No model or pass generation.
use super::hbp::{self, recharge};
use crate::pass_boundary::recharge_shards;
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{fs, path::Path};

fn json(path: &Path) -> Value {
    serde_json::from_slice(&fs::read(path).unwrap()).unwrap()
}

#[test]
#[ignore = "manual GW3 cross-repository fixtures"]
fn gw3_consumers() {
    let root = Path::new("docs/work-packages/20261228_groundwater/gw2");
    let manifest = json(&root.join("manifest.json"));
    let expected = json(&root.join("expected.json"));
    assert_eq!(
        recharge::REGISTRY,
        fs::read(root.join("fixtures/registry.bin")).unwrap()
    );
    for case in manifest["files"].as_array().unwrap() {
        let path = root.join(case["path"].as_str().unwrap());
        let hill = case["hill"].as_u64().unwrap() as u32;
        let bytes = fs::read(&path).unwrap();
        assert_eq!(format!("{:x}", Sha256::digest(&bytes)), case["sha256"]);
        let mut staged = vec![];
        let index = recharge::Index::scan(&bytes, hill, |year| staged.extend(year));
        let direct = recharge::read(&bytes, hill);
        let legacy = hbp::visit_hbp_days_with_event_layout(
            &bytes,
            &path,
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(hill),
            },
            if case["reason"] == "src3" {
                hbp::EventLayout::ForestSources
            } else {
                hbp::EventLayout::HourlySurfaces
            },
            |_| {},
        );
        assert_eq!(
            legacy.is_ok(),
            case["expect"] == "legacy-only",
            "{}",
            path.display()
        );
        if case["expect"] != "accept" {
            assert!(index.is_err() && direct.is_err(), "{}", path.display());
            continue;
        }
        let direct = direct.unwrap();
        let index = index.unwrap();
        assert_eq!(direct, staged);
        let shard = crate::pass_boundary::RechargeShard { path, index };
        let mut replay = shard.year(0).unwrap();
        replay.extend(shard.year(1).unwrap());
        assert_eq!(replay, direct);
        assert!(shard.year(2).is_err());
        let mut changed = bytes[shard.index.range(0).unwrap()].to_vec();
        changed[0] ^= 1;
        assert!(shard.index.decode(0, &changed).is_err());
        assert_eq!(direct.len(), 731);
        for (i, day) in direct.iter().enumerate() {
            let date = chrono::NaiveDate::from_yo_opt(day.year, day.julian.into()).unwrap();
            assert_eq!(
                date,
                chrono::NaiveDate::from_ymd_opt(2023, 1, 1).unwrap() + chrono::Days::new(i as u64)
            );
            let row = &expected["hills"][hill.to_string()]["days"][date.to_string()];
            let row = if row.is_null() || case["reason"] == "all-dry-network" {
                &expected["other_days"]
            } else {
                row
            };
            assert_eq!(day.event.is_some(), row[0] == "EVENT");
            assert_eq!(
                day.event.as_ref().map_or(0., |e| e.surface_m3),
                row[1].as_f64().unwrap()
            );
            // Historical PS02 decodes the integer quantum by multiplication.
            let scaled = |i: usize| (row[i].as_f64().unwrap() * 1e9).round() * 1e-9;
            assert_eq!(day.lateral_m3, scaled(2));
            assert_eq!(day.tile_m3, scaled(3));
            assert_eq!(day.bottom_drainage_m3, row[4].as_f64().unwrap());
            if let Some(e) = &day.event {
                for (k, step) in e.intervals.iter().enumerate() {
                    let want = &expected["event"]["interval_m3_class_kg"][k.to_string()];
                    for (col, x) in step.iter().enumerate() {
                        assert_eq!(*x, want[col].as_f64().unwrap_or(0.));
                    }
                }
                assert_eq!(e.detachment_kg - e.deposition_kg, 15.);
            }
        }
    }
    for n in manifest["networks"].as_array().unwrap() {
        let ids = n["expected_ids"].as_array().unwrap();
        let files = n["files"].as_array().unwrap();
        let pairs = ids
            .iter()
            .zip(files)
            .map(|(id, p)| (id.as_u64().unwrap() as u32, root.join(p.as_str().unwrap())))
            .collect::<Vec<_>>();
        let result = recharge_shards(ids.len(), 2023, 2, pairs.iter().cloned());
        assert_eq!(
            result.is_ok(),
            n["publish"].as_bool().unwrap(),
            "{n} {:?}",
            result.err()
        );
        if n["publish"] == true {
            let reordered =
                recharge_shards(ids.len(), 2023, 2, pairs.iter().rev().cloned()).unwrap();
            for (i, shard) in reordered.iter().enumerate() {
                assert_eq!(shard.index.hill as usize, i + 1);
            }
            assert!(recharge_shards(ids.len(), 2024, 2, pairs).is_err());
        }
    }
    // Relabel the actual bytes so the filename cannot mask an embedded-ID error.
    let bad = fs::read(root.join("fixtures/valid/H2.hbp")).unwrap();
    assert!(recharge::read(&bad, 1).is_err());
}

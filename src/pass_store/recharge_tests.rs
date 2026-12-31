//! Recharge replay, cache boundaries and the manual cross-repository fixture suite.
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

// Two years, a leap-day storm and a dry hill, with no model generation in CI.
#[test]
fn recharge_read_ahead_is_optional_and_preserves_calendar_and_retry() {
    use super::{Network, PassStore};
    use wepp_forest_rs::runfile::{Pass, Watershed};

    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let fixtures = root.join("docs/work-packages/20261228_groundwater/gw2/fixtures/valid");
    let dir = tempfile::tempdir().unwrap();
    let mut inputs = Watershed::read(&root.join("examples/run-files/pw0.run.toml"))
        .unwrap()
        .inputs;
    inputs.hillslopes_block = (1..=2)
        .map(|id| Pass {
            hillslope_id: id,
            pass_file: format!("H{id}.hbp").into(),
        })
        .collect();
    fs::write(dir.path().join("pw0.str"), "99.1\n2 1 2 0 0 0 0 0 0 0\n").unwrap();
    let network = Network::open(&dir.path().join("pw0.run.toml"), &inputs).unwrap();
    let originals = [1, 2].map(|i| fs::read(fixtures.join(format!("H{i}.hbp"))).unwrap());
    let restore = || {
        for (path, bytes) in network.passes.iter().zip(&originals) {
            fs::write(path, bytes).unwrap();
        }
    };
    let calendar: Vec<_> = (1..=365)
        .map(|d| (2023, d))
        .chain((1..=366).map(|d| (2024, d)))
        .collect();
    for workers in [1, 2] {
        restore();
        let pool = rayon::ThreadPoolBuilder::new()
            .num_threads(workers)
            .build()
            .unwrap();
        let open = |cache| {
            PassStore::groundwater(&network, &calendar, &pool, 512, cache)
                .unwrap()
                .0
        };
        let mut single = open(false);
        let mut cached = open(true);
        assert_eq!(single.batch, 1..1);
        assert_eq!(cached.batch, 1..2);
        assert_eq!(single.years[1].stored, 0);
        assert_eq!(cached.years[0].stored, 0);
        assert_eq!(
            cached.years[1].stored,
            cached
                .recharge
                .iter()
                .map(|h| h.stored.len())
                .sum::<usize>()
        );
        for (i, h) in cached.recharge.iter().enumerate() {
            assert_eq!(h.stored, originals[i][h.shard.index.range(1).unwrap()]);
        }
        for store in [&mut single, &mut cached] {
            store.start_day(0).unwrap();
            assert_eq!(store.get(0, 364).recharge, 40.);
        }
        let mut changed = originals[0].clone();
        changed[cached.recharge[0].shard.index.range(1).unwrap().start] ^= 1;
        fs::write(&network.passes[0], changed).unwrap();
        fs::write(&network.passes[1], []).unwrap();
        cached.start_day(365).unwrap();
        let error = single.start_day(365).unwrap_err().to_string();
        assert!(
            error.contains("hill 1 year 2024") && error.contains("changed"),
            "{error}"
        );
        assert_eq!(single.dates, 0..365);
        restore();
        single.start_day(365).unwrap();
        assert_eq!(cached.get(0, 730).recharge, 2.5);
        assert!(cached.get(0, 365 + 59).arrivals().is_some());
        for i in 0..2 {
            assert!(single.recharge[i].stored.is_empty());
            assert!(cached.recharge[i].stored.is_empty());
            for d in 365..731 {
                assert_eq!(single.get(i, d).recharge, cached.get(i, d).recharge);
                assert_eq!(single.get(i, d).arrivals(), cached.get(i, d).arrivals());
            }
        }
        // Even retained bytes must match the digest accepted at preflight.
        let mut damaged = open(true);
        damaged.start_day(0).unwrap();
        damaged.recharge[0].stored[0] ^= 1;
        assert!(
            damaged
                .start_day(365)
                .unwrap_err()
                .to_string()
                .contains("changed")
        );
        damaged.start_day(365).unwrap();
        assert_eq!(damaged.get(0, 730).recharge, 2.5);
    }
}

#[test]
fn compact_water_preserves_midnight_and_gross_exchange() {
    use super::{Day, Intervals, Surface, Water, convert, retained};
    let mut event = recharge::Event {
        duration_s: 600.,
        concentration_time_h: 2.,
        alpha: 0.5,
        surface_m3: 7.,
        peak_m3_s: 7. / 600.,
        detachment_kg: 4.,
        deposition_kg: 4.,
        fractions: [0.2; 5],
        concentrations: [0.; 5],
        water_m3: [0.; 24],
        sediment_kg: [0.; 24],
        intervals: [[0.; 6]; 144],
    };
    event.water_m3[23] = 7.;
    event.intervals[143][0] = 7.;
    let row = recharge::Day {
        year: 2000,
        julian: 366,
        lateral_m3: 2.,
        tile_m3: 1.,
        bottom_drainage_m3: 5.,
        event: Some(Box::new(event)),
    };
    assert_eq!(
        retained(std::slice::from_ref(&row)),
        size_of::<Day>() + size_of::<Surface>() + size_of::<Water>()
    );
    let d = convert(row);
    let h = d.inflow(true);
    assert_eq!(
        (h.lateral, d.recharge, h.duration, d.hours, h.peak),
        (3., 5., 600., 2., (7. / 600.) as f32)
    );
    assert_eq!(
        (d.loss.detached, d.loss.deposited, d.loss.sediment),
        (4., 4., 0.)
    );
    assert_eq!(h.hourly.unwrap()[23], 7.);
    let rows = h.intervals.unwrap();
    assert!(matches!(rows, Intervals::Water(_)));
    for (i, water) in rows.water().enumerate() {
        assert_eq!(water, if i == 143 { 7. } else { 0. });
        assert_eq!(rows.classes(i), [0.; 5]);
    }
    assert_eq!(*d.weights(), [0.; 24]);
}

#[test]
fn even_the_smallest_positive_export_stays_dense() {
    use super::{Arrivals, Day, Intervals, Surface, convert, retained, zero_export};
    let tiny = f64::from_bits(1);
    for k in 0..5 {
        let mut e = recharge::Event {
            duration_s: 600.,
            concentration_time_h: 2.,
            alpha: 0.5,
            surface_m3: 1.,
            peak_m3_s: 1. / 600.,
            detachment_kg: tiny,
            deposition_kg: 0.,
            fractions: [0.2; 5],
            concentrations: [0.; 5],
            water_m3: [0.; 24],
            sediment_kg: [0.; 24],
            intervals: [[0.; 6]; 144],
        };
        e.water_m3[0] = 1.;
        e.intervals[0][0] = 1.;
        // Exercise the predicate alone with one changed field at a time.
        e.concentrations[k] = tiny;
        assert!(!zero_export(&e));
        e.concentrations[k] = 0.;
        e.sediment_kg[0] = tiny;
        assert!(!zero_export(&e));
        e.sediment_kg[0] = 0.;
        e.intervals[0][1 + k] = tiny;
        assert!(!zero_export(&e));
        e.concentrations[k] = tiny;
        e.sediment_kg[0] = tiny;
        let row = recharge::Day {
            year: 2001,
            julian: 1,
            lateral_m3: 0.,
            tile_m3: 0.,
            bottom_drainage_m3: 0.,
            event: Some(Box::new(e)),
        };
        assert_eq!(
            retained(std::slice::from_ref(&row)),
            size_of::<Day>()
                + size_of::<Surface>()
                + size_of::<Arrivals>()
                + size_of::<[f32; 24]>()
        );
        let d = convert(row);
        let h = d.inflow(true);
        assert!(matches!(h.intervals, Some(Intervals::Full(_))));
        assert_eq!(h.intervals.unwrap().classes(0)[k], tiny);
        assert_eq!(h.classes[k], tiny);
        assert_eq!(d.loss.sediment, tiny);
    }
}

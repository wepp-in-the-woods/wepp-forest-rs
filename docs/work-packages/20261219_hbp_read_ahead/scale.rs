// Manual stress fixture. Keep generated passes outside the checkout.
use super::*;
use std::{collections::BTreeSet, io::Write};

fn generate(root: &Path, count: usize) {
    let dir = root.join("output");
    fs::create_dir(&dir).unwrap();
    // As in tools/watershed_scale.py, retain the original compressed
    // writer output. Only change the hill ID and recompute the file CRC.
    for zone in 0..8 {
        let mut data = fs::read(root.join(format!("runs/zone{zone}.hbp"))).unwrap();
        let id_pos = u32::from_le_bytes(data[13..17].try_into().unwrap()) as usize;
        let pos = data.len() - 20;
        for hill in (1 + zone..=count).step_by(8) {
            data[id_pos..id_pos + 4].copy_from_slice(&(hill as u32).to_le_bytes());
            data[pos..pos + 4].fill(0);
            let crc = crc32c::crc32c(&data);
            data[pos..pos + 4].copy_from_slice(&crc.to_le_bytes());
            File::create_new(dir.join(format!("H{hill}.hbp")))
                .unwrap()
                .write_all(&data)
                .unwrap();
        }
    }
}

fn topology(network: &Network, hills: i32) {
    let rows = &network.topology.rows;
    let n = rows.len() as i32;
    assert_eq!(5 * n, 2 * hills);
    let mut assigned = BTreeSet::new();
    let mut links = BTreeSet::new();
    for row in rows {
        assert!(row.nhleft > 0 && row.nhrght > 0);
        assert_eq!(row.nhtop > 0, row.ncleft == 0 && row.ncrght == 0);
        for id in [row.nhleft, row.nhrght, row.nhtop] {
            if id != 0 {
                assert!(assigned.insert(id));
            }
        }
        for child in [row.ncleft, row.ncrght, row.nctop] {
            if child != 0 {
                assert!(child < row.element_id && links.insert(child));
            }
        }
    }
    assert!(assigned.into_iter().eq(1..=hills));
    assert!(links.into_iter().eq(hills + 1..hills + n));
}

#[derive(Default)]
struct Inventory {
    bytes: [usize; 3],
    events: [usize; 3],
    lateral: f64,
    sediment: f64,
    dates: Vec<u16>,
}

fn scan(path: &Path, id: u32) -> Inventory {
    let mut inv = Inventory::default();
    let data = fs::read(path).unwrap();
    let meta = hbp::scan_hbp_years(
        &data,
        path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(id),
        },
        hbp::EventLayout::HourlySurfaces,
        |y| {
            let block = y.block.unwrap();
            let j = block.payload_block_id as usize;
            inv.bytes[j] = block.stored_block_length_bytes as usize;
            assert_eq!(y.days.len(), 366);
            for (d, record) in y.days.iter().enumerate() {
                let (key, hill) = HillDay::decode(record).unwrap();
                assert_eq!(key, (j as i32 + 1, d as u16 + 1));
                inv.lateral += f64::from(hill.lateral);
                if let HbpLatestEventState::EventPayload(event) = record {
                    assert!(d < 365);
                    inv.events[j] += 1;
                    if j == 2 {
                        inv.dates.push(key.1);
                    }
                    for (mass, c) in hill.classes.iter().zip(&event.sediment_concentration_kg_m3) {
                        // Compare routed interval sums to the daily operands.
                        let daily = event.runoff_volume_m3 * c;
                        assert!(
                            (mass - daily).abs() <= 1e-6 * mass.max(daily),
                            "{path:?} {key:?} {mass} vs {daily}"
                        );
                        inv.sediment += mass;
                    }
                }
            }
        },
    )
    .unwrap();
    assert_eq!(
        (
            meta.begin_year,
            meta.nyear,
            meta.schema_major,
            meta.schema_minor
        ),
        (1, 3, 2, 2)
    );
    assert!(
        inv.dates.contains(&188) && inv.dates.contains(&189),
        "{id} {:?}",
        inv.dates
    );
    inv
}

pub fn run() {
    let mut args = env::args_os().skip(1);
    let root = PathBuf::from(args.next().unwrap());
    let mib: usize = args
        .next()
        .expect("supply a screening limit in MiB")
        .to_string_lossy()
        .parse()
        .unwrap();
    let limit = mib.checked_mul(1 << 20).unwrap();
    let path = root.join("runs/pw0.run.toml");
    let run = wepp_forest_rs::runfile::Watershed::read(&path).unwrap();
    let network = Network::open(&path, &run.inputs).unwrap();
    let hills = &run.inputs.hillslopes_block;
    assert_eq!(run.years, 3);
    topology(&network, hills.len() as i32);
    if let Some(arg) = args.next() {
        assert_eq!(arg, "--generate");
        generate(&root, hills.len());
    }
    let pool = rayon::ThreadPoolBuilder::new()
        .num_threads(8)
        .build()
        .unwrap();
    let mut events = [0usize; 3];
    let mut bytes = [0usize; 3];
    let mut sediment = BTreeSet::new();
    let mut lateral = BTreeSet::new();
    let mut dates = BTreeSet::new();
    for batch in hills.chunks(128) {
        let result = pool.install(|| {
            batch
                .par_iter()
                .map(|h| scan(&root.join("runs").join(&h.pass_file), h.hillslope_id as u32))
                .collect::<Vec<_>>()
        });
        for inv in result {
            sediment.insert(inv.sediment.to_bits());
            lateral.insert(inv.lateral.to_bits());
            dates.insert(inv.dates);
            for j in 0..3 {
                bytes[j] += inv.bytes[j];
                events[j] += inv.events[j];
            }
        }
    }
    eprintln!(
        "distinct sediment={} lateral={} storm calendars={}",
        sediment.len(),
        lateral.len(),
        dates.len()
    );
    assert!(sediment.len() > 1 && lateral.len() > 1 && dates.len() > 1);
    println!("hills,year,events,compressed_bytes,sparse_bytes");
    let mut peak = (0, 0);
    for j in 0..3 {
        let size =
            bytes[j] + hills.len() * 365 * size_of::<Base>() + events[j] * size_of::<Event>();
        peak = peak.max((size, j + 1));
        println!(
            "{},{},{},{},{}",
            hills.len(),
            j + 1,
            events[j],
            bytes[j],
            size
        );
    }
    assert_eq!(peak.1, 3);
    // Only reject on a proven lower bound. Passing this screen cannot
    // establish admission without the retained index and working space.
    let minimum = peak.0.div_ceil(1 << 20);
    if peak.0 > limit {
        eprintln!(
            "insufficient {mib} MiB: year {} needs at least {minimum} MiB for compressed blocks and sparse records alone",
            peak.1
        );
        std::process::exit(2);
    }
    eprintln!("record lower bound {minimum} MiB fits {mib} MiB; additional memory untested");
}

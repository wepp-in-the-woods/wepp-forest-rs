//! Process and physical-file contract on an unequal-area, leap-year deck.
use arrow_array::{Array, Float64Array, Int16Array, RecordBatch};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use std::{
    fs::{self, File},
    path::Path,
    process::Command,
};

const TOTAL: &str = "output/interchange/totalwatsed3.parquet";
const SELECT: &str = "schema='wepp-forest-totalwatsed3-subset-v1'\nwepp_ids=";

fn setup() -> tempfile::TempDir {
    let dir = tempfile::tempdir().unwrap();
    let source = Path::new(env!("CARGO_MANIFEST_DIR")).join("diagnostics/hillslopes/wq/multi");
    for entry in fs::read_dir(source).unwrap() {
        let entry = entry.unwrap();
        fs::copy(entry.path(), dir.path().join(entry.file_name())).unwrap();
    }
    fs::write(dir.path().join("gw"), "200\n0.04\n0.01\n1\n").unwrap();
    dir
}
fn control(dir: &Path, id: i32, gw: bool, inline: bool) {
    let mode = if id == 1 { "daily" } else { "hourly" };
    let gw = if gw { "gwcoeff='gw'" } else { "" };
    let request = if inline { "totalwatsed3=true" } else { "" };
    fs::write(
        dir.join(format!("p{id}.toml")),
        format!(
            r#"
schema="wepp-forest-hillslope-runfile-v1"
run_name="P11"
unit_system="metric"
hillslope_id={id}
years=1
water_balance="{mode}"
distributed_hydrology = false
[inputs]
management="p11.man"
slope="p11.slp"
climate="p11.cli"
soil="p11.sol"
pmetpara="pmetpara.txt"
{gw}
[inputs.snow]
precipitation_phase = "legacy_rst"
rst=-2.0
newsnw=100.0
ssd=250.0
[outputs]
pass="H{id}.hbp"
{request}
"#
        ),
    )
    .unwrap();
}
fn invoke(dir: &Path, args: &[&str], success: bool) -> String {
    let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .args(args)
        .current_dir(dir)
        .env("WEPP_GWCOEFF", "ignored")
        .env("WEPP_TOTALWATSED3", "true")
        .output()
        .unwrap();
    assert_eq!(
        result.status.success(),
        success,
        "{args:?} {}",
        String::from_utf8_lossy(&result.stderr)
    );
    String::from_utf8(result.stdout).unwrap()
}
fn read(path: impl AsRef<Path>) -> RecordBatch {
    let reader = ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap()).unwrap();
    let schema = reader.schema().clone();
    let mut reader = reader.build().unwrap();
    let batch = reader.next().unwrap().unwrap().with_schema(schema).unwrap();
    assert!(reader.next().is_none());
    assert_eq!(batch.schema().metadata()["field_definitions_version"], "1");
    assert!(
        batch
            .schema()
            .fields()
            .iter()
            .all(|f| !f.metadata()["description"].is_empty())
    );
    batch
}
fn col<'a>(batch: &'a RecordBatch, name: &str) -> &'a Float64Array {
    batch
        .column_by_name(name)
        .unwrap()
        .as_any()
        .downcast_ref()
        .unwrap()
}
#[test]
fn inline_and_standalone_share_dates_selection_and_reservoir() {
    let tmp = setup();
    let dir = tmp.path();
    for id in 1..=2 {
        control(dir, id, true, false);
    }
    assert!(
        invoke(
            dir,
            &[
                "hillslopes",
                "output",
                "p1.toml",
                "p2.toml",
                "--threads",
                "1"
            ],
            true
        )
        .is_empty()
    );
    assert!(!dir.join(TOTAL).exists());
    for id in 1..=2 {
        control(dir, id, true, true);
    }
    let events = invoke(
        dir,
        &[
            "hillslopes",
            "inline",
            "p2.toml",
            "p1.toml",
            "--threads",
            "2",
            "--progress-json",
        ],
        true,
    );
    assert!(
        events.contains("\"event\":\"aggregate\"")
            && events
                .lines()
                .last()
                .unwrap()
                .contains("\"published\":true")
    );
    fs::remove_file(dir.join("gw")).unwrap();
    invoke(dir, &["totalwatsed3", "output"], true);
    let full = fs::read(dir.join(TOTAL)).unwrap();
    assert_eq!(
        full,
        fs::read(dir.join("inline/interchange/totalwatsed3.parquet")).unwrap()
    );
    for (ids, dest) in [
        ("[2,1,2]", "all.parquet"),
        ("[1]", "one.parquet"),
        ("[2]", "two.parquet"),
    ] {
        fs::write(dir.join("selection"), format!("{SELECT}{ids}")).unwrap();
        invoke(dir, &["totalwatsed3", "output", "selection", dest], true);
        invoke(dir, &["totalwatsed3", "output", "selection", dest], false);
    }
    assert_eq!(full, fs::read(dir.join("all.parquet")).unwrap());
    let t = read(dir.join(TOTAL));
    let one = read(dir.join("one.parquet"));
    let two = read(dir.join("two.parquet"));
    assert_eq!((t.num_rows(), t.num_columns()), (366, 79));
    let year = t
        .column_by_name("water_year")
        .unwrap()
        .as_any()
        .downcast_ref::<Int16Array>()
        .unwrap();
    assert_eq!((year.value(273), year.value(274)), (2000, 2001));
    assert!(col(&t, "QRain").null_count() > 0);
    let mut storage = 200.;
    let mut base = 0.;
    for i in 0..366 {
        let v = |k| col(&t, k).value(i);
        for k in ["Area", "runvol", "tdet", "tdep", "sed_del", "Dp", "latqcc"] {
            let expected = col(&one, k).value(i) + col(&two, k).value(i);
            assert!(
                (expected - v(k)).abs() <= 16. * f64::EPSILON * expected.abs(),
                "{i} {k}"
            );
        }
        if i != 0 {
            storage = storage - base + v("Dp") / v("Area") * 1000. - storage * 0.01;
            base = storage * 0.04;
        }
        assert_eq!(v("Baseflow"), base);
        assert_eq!(v("Reservoir Volume"), storage);
        assert_eq!(
            v("Aquifer losses"),
            if i == 365 { 0. } else { storage * 0.01 }
        );
        assert_eq!(v("Streamflow"), v("Runoff") + v("Lateral Flow") + base);
    }
    let annual = read(dir.join("output/interchange/H.wat.annual.parquet"));
    assert_eq!(annual.num_rows(), 4);
    assert_eq!(
        annual.schema().metadata()["hillslope_watbal_aggregation"],
        "mofe-water-v2"
    );
}

#[test]
fn mixed_controls_or_settings_and_stale_generations_cannot_publish() {
    let tmp = setup();
    let dir = tmp.path();
    control(dir, 1, true, true);
    for inline in [false, true] {
        control(dir, 2, false, inline);
        let log = invoke(
            dir,
            &[
                "hillslopes",
                "output",
                "p2.toml",
                "p1.toml",
                "--progress-json",
            ],
            false,
        );
        assert!(log.lines().last().unwrap().contains("\"published\":false"));
        assert_eq!(fs::read_dir(dir.join("output")).unwrap().count(), 0);
    }
    control(dir, 1, true, false);
    control(dir, 2, false, false);
    invoke(dir, &["hillslopes", "output", "p1.toml", "p2.toml"], true);
    invoke(dir, &["totalwatsed3", "output"], false);
    for ids in [
        "[]",
        "[3]",
        "[0]",
        "[1.0]",
        "[1]\nextra=true",
        "[1]\nwepp_ids=[1]",
    ] {
        fs::write(dir.join("select"), format!("{SELECT}{ids}")).unwrap();
        invoke(
            dir,
            &["totalwatsed3", "output", "select", "retry.parquet"],
            false,
        );
    }
    let selection = dir.join("select");
    fs::write(&selection, format!("{SELECT}[2]")).unwrap();
    let subset = |out: &str, ok| invoke(dir, &["totalwatsed3", "output", "select", out], ok);
    subset(TOTAL, false);
    let wat = dir.join("output/interchange/H.wat.parquet");
    fs::hard_link(&wat, dir.join("alias.parquet")).unwrap();
    subset("alias.parquet", false);
    #[cfg(unix)]
    {
        std::os::unix::fs::symlink(dir.join("output/interchange"), dir.join("link")).unwrap();
        subset("link/totalwatsed3.parquet", false);
        std::os::unix::fs::symlink(dir.join(TOTAL), dir.join("dangling.parquet")).unwrap();
        subset("dangling.parquet", false);
        std::os::unix::fs::symlink(dir.join("retry.parquet"), dir.join(TOTAL)).unwrap();
        subset("retry.parquet", false);
        fs::remove_file(dir.join(TOTAL)).unwrap();
    }
    for name in [
        "H.wat.parquet",
        "H.pass.parquet",
        "H.element.parquet",
        "H.soil.parquet",
        "H.reporting.json",
        "H.wat.annual.parquet",
    ] {
        let path = dir.join("output/interchange").join(name);
        let data = fs::read(&path).unwrap();
        fs::remove_file(&path).unwrap();
        subset("retry.parquet", false);
        fs::write(&path, b"stale").unwrap();
        subset("retry.parquet", false);
        fs::write(&path, data).unwrap();
    }
    assert!(!dir.join(TOTAL).exists() && !dir.join("retry.parquet").exists());
    subset("retry.parquet", true);
    let t = read(dir.join("retry.parquet"));
    for key in ["Reservoir Volume", "Baseflow", "Aquifer losses"] {
        assert!(col(&t, key).values().iter().all(|v| *v == 0.));
    }
}

#[test]
fn changed_bound_source_between_scan_and_publication_withholds_summary() {
    let tmp = setup();
    let dir = tmp.path();
    control(dir, 1, false, false);
    invoke(dir, &["hillslopes", "output", "p1.toml"], true);
    let output = dir.join("output");
    // This file participates in the receipt but is never decoded by the reducer.
    let annual = output.join("interchange/H.wat.annual.parquet");
    let mut bytes = fs::read(&annual).unwrap();
    let modified = annual.metadata().unwrap().modified().unwrap();
    let mut changed = false;
    let result = wepp_forest_rs::interchange::reporting::standalone(&output, None, &mut |event| {
        if event["event"] == "finalize" {
            bytes[0] ^= 1;
            fs::write(&annual, &bytes)?;
            File::options()
                .write(true)
                .open(&annual)?
                .set_modified(modified)?;
            changed = true;
        }
        Ok(())
    });
    assert!(changed && result.is_err());
    assert!(!dir.join(TOTAL).exists());
    assert!(!fs::read_dir(&output).unwrap().any(|entry| {
        entry
            .unwrap()
            .file_name()
            .to_string_lossy()
            .starts_with(".interchange-")
    }));
    // A stale file with matching length and mtime still fails admission.
    invoke(dir, &["totalwatsed3", "output"], false);
    bytes[0] ^= 1;
    fs::write(annual, bytes).unwrap();
    invoke(dir, &["totalwatsed3", "output"], true);
}

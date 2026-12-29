//! Exercise the CLI and read the physical files back through Arrow.
use arrow_array::{
    Array, Float64Array, Int8Array, Int16Array, Int32Array, RecordBatch, StringArray,
};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use std::{
    fs::{self, File},
    path::Path,
    process::Command,
};

fn run(root: &Path, args: &[&str]) {
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(root)
        .args(args)
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    assert!(output.stdout.is_empty());
}

fn read(root: &Path, name: &str, n: usize) -> RecordBatch {
    let path = root
        .join("output/interchange")
        .join(format!("{name}.parquet"));
    let reader = ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap()).unwrap();
    let schema = reader.schema().clone();
    assert_eq!(schema.metadata()["dataset_version"], "1.2");
    assert_eq!(schema.metadata()["field_definitions_version"], "1");
    for field in schema.fields() {
        assert!(!field.metadata()["description"].is_empty());
        if field.data_type() == &arrow_schema::DataType::Float64 && field.name() != "value" {
            assert!(!field.metadata()["units"].is_empty());
        }
    }
    assert!(schema.fields.iter().all(|f| f.is_nullable()));
    let mut batches = reader.with_batch_size(n.max(1)).build().unwrap();
    let batch = batches
        .next()
        .transpose()
        .unwrap()
        .unwrap_or_else(|| RecordBatch::new_empty(schema.clone()))
        .with_schema(schema)
        .unwrap();
    assert_eq!(batch.num_rows(), n);
    assert!(batches.next().is_none());
    batch
}
fn col<'a, T: 'static>(batch: &'a RecordBatch, name: &str) -> &'a T {
    batch
        .column_by_name(name)
        .unwrap()
        .as_any()
        .downcast_ref()
        .unwrap()
}
fn values<'a>(batch: &'a RecordBatch, name: &str) -> &'a [f64] {
    col::<Float64Array>(batch, name).values()
}

const P1: &str = concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/examples/delicate-game/p1.run.toml"
);

fn stage_hill(dir: &Path, id: i32, pass: bool) -> String {
    let src = Path::new(P1).parent().unwrap();
    for name in ["p1.man", "p1.sol", "p1.slp", "p1.cli", "pmetpara.txt"] {
        fs::copy(src.join(name), dir.join(name)).unwrap();
    }
    let mut text = fs::read_to_string(P1)
        .unwrap()
        .replace("hillslope_id = 1", &format!("hillslope_id = {id}"));
    if pass {
        text = text.replace("H1.hbp", &format!("H{id}.hbp"));
    } else {
        text = text.replace("pass = \"H1.hbp\"", "");
    }
    let file = format!("hill{id}.toml");
    fs::write(dir.join(&file), text).unwrap();
    file
}

#[test]
fn dry_hills_combine_by_id_without_padding_or_empty_schema_loss() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    run(
        dir,
        &[
            "hillslopes",
            "output",
            &stage_hill(dir, 19, false),
            &stage_hill(dir, 2, false),
        ],
    );
    let wat = read(dir, "H.wat", 2190);
    let ids = col::<Int32Array>(&wat, "wepp_id");
    let days = col::<Int32Array>(&wat, "sim_day_index");
    assert_eq!((ids.value(0), ids.value(1095)), (2, 19));
    assert_eq!((days.value(1094), days.value(1095)), (1095, 1));
    assert_eq!(
        wat.schema().field_with_name("Area").unwrap().metadata()["units"],
        "m^2"
    );
    assert_eq!(values(&wat, "Q"), values(&wat, "QOFE"));
    for i in 0..wat.num_rows() {
        assert_eq!(
            values(&wat, "Total-Soil Water")[i] + values(&wat, "frozwt")[i],
            values(&wat, "SoilWaterTotal")[i]
        );
    }
    assert!((values(&wat, "SoilWaterTotal")[0] - 70.86).abs() < 0.005);
    assert!((values(&wat, "Snow-Water")[0] - 4.30).abs() < 0.005);
    run(dir, &["totalwatsed3", "output"]);
    let total = read(dir, "totalwatsed3", 1095);
    assert!(values(&total, "Runoff").iter().all(|v| *v == 0.));
    assert!(values(&total, "sed_vol_conc").iter().all(|v| *v == 0.));
    assert_eq!(col::<Float64Array>(&total, "QRain").null_count(), 1023);
    let empty = read(dir, "H.ebe", 0);
    assert_eq!(
        empty
            .schema()
            .field_with_name("Sed.Del")
            .unwrap()
            .metadata()["units"],
        "kg/m"
    );
    read(dir, "H.pass", 2190);
    let peak = read(dir, "H.peak", 2190);
    assert_eq!(col::<Float64Array>(&peak, "peak_5min_mm_h").null_count(), 0);
    assert!(values(&peak, "peak_5min_mm_h").iter().all(|v| *v == 0.));
    assert_eq!(
        col::<Float64Array>(&peak, "peak_5min_start_s").null_count(),
        2190
    );
    read(dir, "H.loss", 10);
    read(dir, "H.soil", 2190);
    let element = read(dir, "H.element", 144);
    assert_eq!(values(&element, "Precip")[0], 0.);
    assert!(
        dir.join("output/interchange/interchange_version.json")
            .is_file()
    );
}

#[test]
fn failed_batch_and_existing_files_are_safe() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    for args in [
        vec!["hillslopes", "output", P1, "missing.run.toml"],
        vec!["hillslopes", "output", P1, P1],
        vec!["hillslopes", "output", "1", P1],
        vec!["hillslopes", "output", "--write-pass", P1],
        vec!["run", P1, "--parquet", "output", "0"],
    ] {
        let status = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(args)
            .output()
            .unwrap();
        assert!(!status.status.success());
        assert!(
            !dir.join("output").exists()
                || fs::read_dir(dir.join("output")).unwrap().next().is_none()
        );
    }
    run(dir, &["hillslopes", "output", &stage_hill(dir, 4, false)]);
    let path = dir.join("output/interchange/H.wat.parquet");
    let first = fs::read(&path).unwrap();
    let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["hillslopes", "output", &stage_hill(dir, 3, true)])
        .output()
        .unwrap();
    assert!(!result.status.success());
    assert_eq!(fs::read(path).unwrap(), first);
    assert!(!dir.join("output/H3.hbp").exists());
}

// Use the bundled perennial with a first-day storm, a leap year, and one
// parabolic MC4 channel feeding the outlet. The pass is produced in the same
// simulation that writes the hillslope tables.
#[test]
fn leap_year_storm_routes_into_the_same_interchange() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    let p = Path::new(P1).parent().unwrap();
    for name in [
        "p1.sol",
        "p1.slp",
        "pmetpara.txt",
        "snow.txt",
        "wepp_ui.txt",
    ] {
        fs::copy(p.join(name), dir.join(name)).unwrap();
    }
    for name in ["channel.man", "channel.sol"] {
        fs::copy(
            Path::new("tests/fixtures/channel-runon").join(name),
            dir.join(name),
        )
        .unwrap();
    }
    fs::write(
        dir.join("p1.run.toml"),
        fs::read_to_string(P1)
            .unwrap()
            .replace("years = 3", "years = 1"),
    )
    .unwrap();
    let management = fs::read_to_string(p.join("p1.man"))
        .unwrap()
        .replace("1.50000 0.75000 330", "0.90000 0.75000 0")
        .replace("400.00000 0.04000", "0.00000 0.04000");
    fs::write(dir.join("p1.man"), management).unwrap();
    let cli = fs::read_to_string(p.join("p1.cli")).unwrap().replacen(
        " 4.3  6.13 0.00   1.01  -1.4 -14.6",
        "80.0  1.30 0.10   3.10  15.0   8.0",
        1,
    );
    let mut lines = cli.lines().take(15).map(String::from).collect::<Vec<_>>();
    lines[4] = "40.27 -105.83 2554 40 2000 1".into();
    for line in cli.lines().skip(15).take(365) {
        let mut fields = line.split_whitespace().collect::<Vec<_>>();
        fields[2] = "2000";
        lines.push(fields.join(" "));
        if fields[..2] == ["28", "2"] {
            fields[0] = "29";
            lines.push(fields.join(" "));
        }
    }
    fs::write(dir.join("p1.cli"), lines.join("\n")).unwrap();
    run(dir, &["hillslopes", "output", "p1.run.toml"]);
    assert!(check_hourly_pass(dir) > 0);
    let wat = read(dir, "H.wat", 366);
    let pass = read(dir, "H.pass", 366);
    let peaks = read(dir, "H.peak", 366);
    assert_eq!(
        col::<Int32Array>(&peaks, "sim_day_index"),
        col::<Int32Array>(&wat, "sim_day_index")
    );
    assert_eq!(
        col::<Int16Array>(&peaks, "julian"),
        col::<Int16Array>(&wat, "julian")
    );
    let rate = values(&peaks, "peak_5min_mm_h")[0];
    let q = values(&peaks, "peak_5min_m3_s")[0];
    let start = col::<Float64Array>(&peaks, "peak_5min_start_s");
    assert!(!start.is_null(0) && (0. ..=86100.).contains(&start.value(0)));
    assert!(q > values(&pass, "peakro")[0]);
    // WAT area uses single precision. Check an independent unit conversion.
    assert!((rate * values(&wat, "Area")[0] / 3.6e6 - q).abs() < 4. * f64::from(f32::EPSILON) * q);
    for (view, expected) in [
        ("daily", rate),
        ("element", rate),
        ("outlet", rate),
        ("boundary", q),
    ] {
        let base = fs::read_to_string(dir.join("p1.run.toml")).unwrap();
        fs::write(dir.join("view.toml"), format!("{base}\ncsv_view='{view}'")).unwrap();
        let out = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(["run", "view.toml"])
            .output()
            .unwrap();
        assert!(out.status.success());
        let csv = String::from_utf8(out.stdout).unwrap();
        let name = if view == "boundary" {
            "peak_5min_m3_s"
        } else {
            "peak_5min_mm_h"
        };
        let column = csv
            .lines()
            .next()
            .unwrap()
            .split(',')
            .position(|k| k == name)
            .unwrap();
        assert_eq!(
            csv.lines()
                .nth(1)
                .unwrap()
                .split(',')
                .nth(column)
                .unwrap()
                .parse::<f64>()
                .unwrap(),
            expected
        );
    }
    assert_eq!(col::<Int8Array>(&wat, "day_of_month").value(59), 29);
    assert_eq!(col::<Int8Array>(&wat, "month").value(59), 2);
    assert_eq!(
        &col::<Int16Array>(&wat, "water_year").values()[273..275],
        &[2000, 2001]
    );
    assert_eq!(col::<StringArray>(&pass, "event").value(0), "EVENT");
    assert!((values(&wat, "Q")[0] - 31.425).abs() < 0.0005);
    let volume = values(&wat, "Q")[0] * values(&wat, "Area")[0] / 1000.;
    assert!((values(&pass, "runvol")[0] - volume).abs() < volume * 4. * f64::from(f32::EPSILON));
    for (name, content) in [
        (
            "pw0.run.toml",
            r#"schema = "wepp-forest-watershed-runfile-v1"
run_name = "Storm"
unit_system = "metric"
years = 1
[inputs]
structure = "w.str"
channel = "w.chn"
chaninp = "chan.inp"
management = "channel.man"
soil = "channel.sol"
climate = "p1.cli"
slope = "w.slp"
pmetpara = "pmetpara.txt"
[[inputs.hillslopes_block]]
hillslope_id = 1
pass_file = "output/H1.hbp"
[outputs]
format = "parquet"
outlet_timing = true
[routing]
source_sampling = "interval_average"
"#,
        ),
        ("w.str", "99.1\n2 0 0 1 0 0 0 0 0 0\n"),
        (
            "w.slp",
            "99.1\n1\n66.844 0.7\n2 894.0\n0.0, 0.03 1.0, 0.03\n",
        ),
        (
            "w.chn",
            "99.1\n1\n4\n1.5\nMC4\nchannel\nparabolic\n2\n1\n1\n0\n19.99 0.03\n0.04 1e-06 19.0 900.0 0.00010\n0.02 4.0 0.04\n",
        ),
        ("chan.inp", "1 600\n0\n1\n2\n"),
        ("tc.txt", ""),
    ] {
        fs::write(dir.join(name), content).unwrap();
    }
    run(dir, &["watershed", "pw0.run.toml", "output"]);
    let ebe = read(dir, "ebe_pw0", 366);
    let balance = read(dir, "chanwb", 366);
    let peaks = read(dir, "chan.out", 366);
    let local = read(dir, "chnwb", 366);
    read(dir, "soil_pw0", 366);
    assert_eq!(col::<Int16Array>(&ebe, "simulation_year").value(0), 1);
    assert_eq!(
        col::<Int16Array>(&balance, "simulation_year").value(0),
        2000
    );
    assert_eq!(col::<Int32Array>(&peaks, "Elmt_ID").value(0), 2);
    assert_eq!(col::<Int32Array>(&local, "wepp_id").value(0), 1);
    assert_eq!(
        values(&ebe, "runoff_volume"),
        values(&balance, "Outflow (m^3)")
    );
    assert_eq!(
        values(&ebe, "peak_runoff"),
        values(&peaks, "Peak_Discharge (m^3/s)")
    );
    assert!(values(&ebe, "runoff_volume")[0] > 0.);
    assert_eq!(
        col::<Float64Array>(&ebe, "total_pollutant").null_count(),
        366
    );
    let days: Vec<_> = values(&ebe, "runoff_volume")
        .iter()
        .enumerate()
        .filter(|(_, v)| **v as f32 > 0.005)
        .map(|(i, _)| i as i16 + 1)
        .collect();
    let timing = read(dir, "tc_out", days.len());
    for key in ["julian", "day"] {
        assert_eq!(
            col::<Int16Array>(&timing, key).values().as_ref(),
            days.as_slice()
        );
    }
    assert_eq!(col::<Int16Array>(&timing, "year").value(0), 2000);
    assert_eq!(values(&timing, "Storm Duration (hr)")[0], f64::from(1.3f32));
    assert_eq!(
        values(&timing, "Storm Peak (hr)")[0],
        f64::from(1.3f32 * 0.1)
    );
    assert!(values(&timing, "Time of Conc (hr)")[0] > values(&pass, "tcs")[0]);
    assert!(!dir.join("tc_out.txt").exists());
    let hills = read(dir, "loss_pw0.all_years.hill", 1);
    assert_eq!(hills.schema().metadata()["schema_version"], "2");
    assert_eq!(col::<Int16Array>(&hills, "year").value(0), 2000);
    let hill = read(dir, "loss_pw0.hill", 1);
    assert_eq!(hill.schema().metadata()["average_years"], "1");
    assert_eq!(
        values(&hill, "Runoff Volume"),
        values(&hills, "Runoff Volume")
    );
    let channel = read(dir, "loss_pw0.all_years.chn", 1);
    assert!(channel.column_by_name("Contributing Area").is_none());
    let average = read(dir, "loss_pw0.chn", 1);
    assert_eq!(col::<Int32Array>(&average, "wepp_id").value(0), 2);
    assert_eq!(col::<Int32Array>(&average, "chn_enum").value(0), 1);
    assert!(col::<Float64Array>(&average, "Total Pollutant").is_null(0));
    let discharge: f64 = values(&ebe, "runoff_volume").iter().sum();
    let tonnes = values(&ebe, "sediment_yield").iter().sum::<f64>() / 1000.;
    assert_eq!(values(&channel, "Discharge Volume"), &[discharge]);
    assert_eq!(values(&channel, "Sediment Yield"), &[tonnes]);
    let yearly = read(dir, "loss_pw0.all_years.out", 9);
    let out = read(dir, "loss_pw0.out", 11);
    assert_eq!(
        values(&out, "value")[0],
        values(&average, "Contributing Area")[0]
    );
    assert_eq!(values(&yearly, "value")[3], discharge);
    assert_eq!(values(&out, "value")[6], tonnes);
    assert_eq!(col::<Float64Array>(&out, "value").null_count(), 2);
    assert!(tonnes * 1000. > 2.205 * wepp_forest_rs::KG_PER_LB);
    let classes = read(dir, "loss_pw0.class_data", 5);
    let yearly_classes = read(dir, "loss_pw0.all_years.class_data", 5);
    let fraction = "Fraction In Flow Exiting";
    assert_eq!(
        classes
            .schema()
            .field_with_name(fraction)
            .unwrap()
            .metadata()["units"],
        "frac"
    );
    assert_eq!(
        values(&classes, fraction),
        values(&yearly_classes, fraction)
    );
    assert!((values(&classes, fraction).iter().sum::<f64>() - 1.).abs() <= 5. * f64::EPSILON);
    assert!(!dir.join("output/loss_pw0.txt").exists());
    assert!(!dir.join("output/chan.out").exists());
    // The interval solver must feed the same daily EBE and annual LOSS paths.
    for mode in ["runoff", "hourly"] {
        let dest = dir.join(mode);
        fs::create_dir(&dest).unwrap();
        let output = format!("{mode}/output");
        let ws = fs::read_to_string(dir.join("pw0.run.toml")).unwrap();
        fs::write(
            dir.join("trial.toml"),
            format!("{ws}\nsediment_mode='{mode}'"),
        )
        .unwrap();
        run(dir, &["watershed", "trial.toml", &output]);
        let trial = read(&dest, "ebe_pw0", 366);
        assert_eq!(
            values(&trial, "runoff_volume"),
            values(&ebe, "runoff_volume")
        );
        assert_eq!(values(&trial, "peak_runoff"), values(&ebe, "peak_runoff"));
        let kg = values(&trial, "sediment_yield");
        assert!(kg.iter().all(|v| v.is_finite() && *v >= 0.));
        if mode == "hourly" {
            assert_eq!(kg, values(&ebe, "sediment_yield"));
        }
        let channel = read(&dest, "loss_pw0.all_years.chn", 1);
        assert_eq!(
            values(&channel, "Sediment Yield"),
            &[kg.iter().sum::<f64>() / 1000.]
        );
    }
}

fn headwaters() -> tempfile::TempDir {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    let p = Path::new(P1).parent().unwrap();
    for name in [
        "p1.sol",
        "p1.slp",
        "p1.cli",
        "p1.man",
        "pmetpara.txt",
        "snow.txt",
        "wepp_ui.txt",
    ] {
        fs::copy(p.join(name), dir.join(name)).unwrap();
    }
    fs::write(
        dir.join("p1.run.toml"),
        fs::read_to_string(P1)
            .unwrap()
            .replace("years = 3", "years = 1"),
    )
    .unwrap();
    // Drive sediment through both headwaters. The unmodified first year
    // is dry enough to give identical zero ledgers for any exchange settings.
    let management = fs::read_to_string(p.join("p1.man"))
        .unwrap()
        .replace("1.50000 0.75000 330", "0.90000 0.75000 0")
        .replace("400.00000 0.04000", "0.00000 0.04000");
    fs::write(dir.join("p1.man"), management).unwrap();
    let climate = fs::read_to_string(p.join("p1.cli")).unwrap().replacen(
        " 4.3  6.13 0.00   1.01  -1.4 -14.6",
        "80.0  1.30 0.10   3.10  15.0   8.0",
        1,
    );
    fs::write(dir.join("p1.cli"), climate).unwrap();
    let hill = fs::read_to_string(dir.join("p1.run.toml")).unwrap();
    for id in [2, 3] {
        fs::write(
            dir.join(format!("p{id}.run.toml")),
            hill.replace("hillslope_id = 1", &format!("hillslope_id = {id}"))
                .replace("H1.hbp", &format!("H{id}.hbp")),
        )
        .unwrap();
    }
    run(
        dir,
        &[
            "hillslopes",
            "passes",
            "p1.run.toml",
            "p2.run.toml",
            "p3.run.toml",
        ],
    );
    let fixture = Path::new("tests/fixtures/channel-runon");
    let soil = fs::read_to_string(fixture.join("channel.sol")).unwrap();
    let body = soil.split_once("1 1\n").unwrap().1;
    fs::write(
        dir.join("w.sol"),
        format!("7778.0\ncomments: test\n3 1\n{}", body.repeat(3)),
    )
    .unwrap();
    let management = fs::read_to_string(fixture.join("channel.man")).unwrap();
    let (header, _) = management.split_once("description 3").unwrap();
    let header = header.replacen("98.4\n1\n", "98.4\n3\n", 1);
    fs::write(
        dir.join("w.man"),
        format!("{header}description 3\n3\n{}", "1\n".repeat(11)),
    )
    .unwrap();
    let section = "MC4\nchannel\nparabolic\n2\n1\n1\n0\n19.99 0.03\n0.04 1e-06 19.0 900.0 0.00010\n0.02 4.0 0.04\n";
    fs::write(
        dir.join("w.chn"),
        format!("99.1\n3\n4\n1.5\n{}", section.repeat(3)),
    )
    .unwrap();
    for (name, content) in [
        (
            "pw0.run.toml",
            r#"schema = "wepp-forest-watershed-runfile-v1"
run_name = "Storm"
unit_system = "metric"
years = 1
[inputs]
structure = "w.str"
channel = "w.chn"
chaninp = "chan.inp"
management = "w.man"
soil = "w.sol"
climate = "p1.cli"
slope = "w.slp"
pmetpara = "pmetpara.txt"
[[inputs.hillslopes_block]]
hillslope_id = 3
pass_file = "passes/H3.hbp"
[[inputs.hillslopes_block]]
hillslope_id = 2
pass_file = "passes/H2.hbp"
[[inputs.hillslopes_block]]
hillslope_id = 1
pass_file = "passes/H1.hbp"
[outputs]
format = "text"
outlet_timing = true
[outputs.channel_sediment]
budget="sediment_budget.csv"
steps="sediment_steps.csv"
storage="bed_storage.csv"
"#,
        ),
        (
            "w.str",
            "99.1\n2 0 0 1 0 0 0 0 0 0\n2 0 0 2 0 0 0 0 0 0\n2 3 0 0 4 5 0 0 0 0\n",
        ),
        (
            "w.slp",
            "99.1\n3\n66.844 0.7\n2 894.0\n0.0, 0.03 1.0, 0.03\n22.0 1.2\n2 30.0\n0.0, 0.1 1.0, 0.1\n44.0 2.0\n2 50.0\n0.0, 0.05 1.0, 0.05\n",
        ),
        ("chan.inp", "1 600\n0\n3\n6 4 5\n"),
        ("tc.txt", ""),
    ] {
        fs::write(dir.join(name), content).unwrap();
    }
    let ws = fs::read_to_string(dir.join("pw0.run.toml")).unwrap();
    fs::write(
        dir.join("parquet.toml"),
        ws.replace("format = \"text\"", "format = \"parquet\""),
    )
    .unwrap();
    root
}

#[test]
fn two_headwaters_and_their_confluence_publish_in_deck_order_at_any_worker_count() {
    let root = headwaters();
    let dir = root.path();
    let ws = fs::read_to_string(dir.join("pw0.run.toml")).unwrap();
    run(
        dir,
        &["watershed", "parquet.toml", "output", "--threads", "1"],
    );
    run(
        dir,
        &[
            "watershed",
            "parquet.toml",
            "parallel",
            "--pass-read-ahead",
            "--threads",
            "8",
            "--pass-memory-mib",
            "1024",
        ],
    );
    let balance = read(dir, "chanwb", 365 * 3);
    assert_eq!(
        &col::<Int32Array>(&balance, "Elmt_ID").values()[..3],
        &[4, 5, 6]
    );
    for file in fs::read_dir(dir.join("output/interchange")).unwrap() {
        let file = file.unwrap();
        let parallel = dir.join("parallel/interchange").join(file.file_name());
        assert!(
            fs::read(file.path()).unwrap() == fs::read(parallel).unwrap(),
            "{:?}",
            file.file_name()
        );
    }
    for (out, threads) in [("one", "1"), ("many", "8")] {
        run(
            dir,
            &["watershed", "pw0.run.toml", out, "--threads", threads],
        );
    }
    fs::write(
        dir.join("hourly.toml"),
        format!("{ws}\n[routing]\nsediment_mode='hourly'"),
    )
    .unwrap();
    run(dir, &["watershed", "hourly.toml", "explicit"]);
    for name in [
        "chanwb.out",
        "chan.out",
        "water_events.csv",
        "sediment_budget.csv",
        "sediment_steps.csv",
        "bed_storage.csv",
    ] {
        let bytes = fs::read(dir.join("one").join(name)).unwrap();
        for folder in ["many", "explicit"] {
            assert!(
                bytes == fs::read(dir.join(folder).join(name)).unwrap(),
                "{folder} {name}"
            );
        }
    }
    fs::write(
        dir.join("channel_sediment.txt"),
        "settling_factor=0.1\nremobilization_share=0.25\n",
    )
    .unwrap();
    let control = dir.join("pw0.run.toml");
    let deck = fs::read_to_string(&control).unwrap();
    fs::write(
        &control,
        format!(
            "{deck}\n[inputs.channel_sediment]\nsettling_factor=0.1\nremobilization_share=0.25\n"
        ),
    )
    .unwrap();
    run(dir, &["watershed", "pw0.run.toml", "tuned"]);
    for name in ["chanwb.out", "chan.out"] {
        assert!(
            fs::read(dir.join("one").join(name)).unwrap()
                == fs::read(dir.join("tuned").join(name)).unwrap()
        );
    }
    let table = fs::read_to_string(dir.join("one/bed_storage.csv")).unwrap();
    assert!(table != fs::read_to_string(dir.join("tuned/bed_storage.csv")).unwrap());
    assert_eq!(table.lines().count(), 1 + 365 * 4 * 5);
    // Network + three requested elements. Day 1 has no carry-in.
    for line in table.lines().skip(1).take(20) {
        assert_eq!(&line.split(',').collect::<Vec<_>>()[4..6], &["0", "0"]);
    }
}

#[test]
fn forest_pass_preserves_hourly_return_and_separate_storm_peak() {
    use openwepp_input_contract::parsers::hbp;
    use wepp_forest_rs::pass_day::HillDay;
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    for entry in fs::read_dir(Path::new(P1).parent().unwrap()).unwrap() {
        let item = entry.unwrap();
        fs::copy(item.path(), dir.join(item.file_name())).unwrap();
    }
    // Saturate the shallow soil, then shorten the fourth storm to
    // generate simultaneous infiltration excess and return flow.
    let path = dir.join("p1.cli");
    let mut lines: Vec<_> = fs::read_to_string(&path)
        .unwrap()
        .lines()
        .map(String::from)
        .collect();
    for day in 1..=9 {
        let hours = if day == 4 { 1.3 } else { 12. };
        lines[14 + day] = format!("{day} 1 1 80.0 {hours} 0.1 3.1 15.0 8.0 120 2.3 182 5.0");
    }
    fs::write(path, lines.join("\n") + "\n").unwrap();
    let deck = dir.join("p1.run.toml");
    let base = fs::read_to_string(&deck).unwrap();
    fs::write(deck, format!("{base}\npass_layout='forest_sources'")).unwrap();
    run(dir, &["hillslopes", "output", "p1.run.toml"]);
    let path = dir.join("output/H1.hbp");
    let bytes = fs::read(&path).unwrap();
    let direct = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["write-pass", "p1.run.toml"])
        .output()
        .unwrap();
    assert!(direct.status.success());
    assert!(bytes == direct.stdout);
    let mut checked = vec![];
    hbp::visit_hbp_days(
        &bytes,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        |record| {
            let ((year, day), hill) = HillDay::decode(&record).unwrap();
            // The first long storm wets the profile. Day 2 has only
            // soil return and day 4 also has direct storm runoff.
            if year == 1 && matches!(day, 2 | 4) {
                let s = hill.sources.unwrap();
                let depth: f32 = s.weights.iter().sum();
                assert!(s.weights.iter().all(|w| *w >= 0.));
                assert!(depth > 0.);
                let area = 372.4 * 248.9;
                assert!(
                    (depth * area - s.return_volume).abs() <= 4. * f32::EPSILON * s.return_volume
                );
                assert!(
                    (s.storm_volume + s.return_volume - hill.surface).abs()
                        <= 4. * f32::EPSILON * hill.surface
                );
                assert_eq!(s.storm_volume > 0., day == 4);
                assert_eq!(s.storm_peak > 0., day == 4);
                checked.push(day);
            }
        },
    )
    .unwrap();
    assert_eq!(checked, [2, 4]);
}

// Read actual serialized data through the openWEPP parser. HBP rounds
// daily volume and gross masses to 1e-9. Hourly arrays retain f64 precision.
fn check_hourly_pass(dir: &Path) -> usize {
    use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
    let path = dir.join("output/H1.hbp");
    let mut events = 0;
    hbp::visit_hbp_days_with_event_layout(
        &fs::read(&path).unwrap(),
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        EventLayout::HourlySurfaces,
        |record| {
            let Event::EventPayload(e) = record else {
                return;
            };
            events += 1;
            let water = &e.hourly_runoff_volume_m3;
            let masses = &e.hourly_sediment_mass_kg;
            assert_eq!((water.len(), masses.len()), (24, 24));
            let volume = water.iter().sum::<f64>();
            let mass = masses.iter().sum::<f64>();
            let peak = water.iter().copied().fold(0., f64::max) / 3600.;
            assert!((volume - e.runoff_volume_m3).abs() <= 0.5e-9 + 24. * f64::EPSILON * volume);
            assert!((peak - e.peak_runoff_m3_s).abs() <= 32. * f64::from(f32::EPSILON) * peak);
            assert!((peak * e.duration_seconds - volume).abs() <= 24. * f64::EPSILON * volume);
            assert!(water.iter().zip(masses).all(|(&v, &m)| v > 0. || m == 0.));
            let gross = e.total_detachment_kg + e.total_deposition_kg;
            assert!(
                (mass - e.total_detachment_kg + e.total_deposition_kg).abs()
                    <= 1e-9 + 256. * f64::EPSILON * gross
            );
            if mass > 0. {
                assert!(
                    (e.particle_flow_fraction.iter().sum::<f64>() - 1.).abs() <= 32. * f64::EPSILON
                );
                for (&c, &frac) in e
                    .sediment_concentration_kg_m3
                    .iter()
                    .zip(&e.particle_flow_fraction)
                {
                    assert!((volume * c - mass * frac).abs() <= 32. * f64::EPSILON * mass);
                }
            }
        },
    )
    .unwrap();
    events
}

#[test]
fn hourly_road_receiver_deposits_and_spatial_totals_recover_delivery() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    let road = concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/tests/fixtures/run-files/road.run.toml"
    );
    run(dir, &["hillslopes", "output", road]);
    let events = read(dir, "H.ebe", 418);
    let det = |i: usize| values(&events, "Av-det")[i] * values(&events, "Det-Len")[i];
    let dep = |i: usize| values(&events, "Av-dep")[i] * values(&events, "Dep-Len")[i];
    // 2000 day 9. OFE 2 exports sediment into a fully absorbing OFE 3.
    assert_eq!(col::<Int32Array>(&events, "sim_day_index").value(0), 9);
    assert_eq!(values(&events, "Runoff")[0], 0.);
    assert_eq!(values(&events, "Sed.Del")[0], 0.);
    assert!(det(0) > 0. && dep(0) < 0.);
    for i in 0..events.num_rows() {
        let error = det(i) + dep(i) - values(&events, "Sed.Del")[i];
        assert!(
            error.abs() <= 256. * f64::EPSILON * (det(i) - dep(i)),
            "{i} {error}"
        );
    }
    // Small discharges must also survive serialization.
    assert_eq!(check_hourly_pass(dir), 224);
    let pass = read(dir, "H.pass", 5844);
    let mut small = 0;
    for i in 0..pass.num_rows() {
        let volume = values(&pass, "runvol")[i];
        let kind = if volume > 0. {
            if values(&pass, "runoff")[i] < f64::from(0.001_f32) {
                small += 1;
            }
            assert!(values(&pass, "peakro")[i] > 0. && values(&pass, "dur")[i] > 0.);
            assert!(values(&pass, "tcs")[i].is_finite() && values(&pass, "oalpha")[i].is_finite());
            "EVENT"
        } else if values(&pass, "sbrunv")[i] > 0. {
            "SUBEVENT"
        } else {
            "NO EVENT"
        };
        assert_eq!(col::<StringArray>(&pass, "event").value(i), kind);
    }
    assert_eq!(small, 4);
}

#[test]
fn ordinary_pass_preserves_the_grand_lake_excess_clock() {
    use openwepp_input_contract::parsers::hbp::{self, EventLayout, HbpLatestEventState as Event};
    let root = tempfile::tempdir().unwrap();
    let deck = concat!(
        env!("CARGO_MANIFEST_DIR"),
        "/examples/run-files/p1.run.toml"
    );
    // This regression targets the standard excess clock.
    let dir = root.path();
    let sample = Path::new(deck).parent().unwrap();
    for name in ["p1.man", "p1.slp", "p1.sol", "pmetpara.txt"] {
        fs::copy(sample.join("../delicate-game").join(name), dir.join(name)).unwrap();
    }
    fs::copy(sample.join("p1.cli"), dir.join("p1.cli")).unwrap();
    let text = fs::read_to_string(deck)
        .unwrap()
        .replace("../delicate-game/", "");
    fs::write(
        dir.join("standard.toml"),
        format!("distributed_hydrology = false\n{text}"),
    )
    .unwrap();
    run(dir, &["hillslopes", "output", "standard.toml"]);
    let path = root.path().join("output/H1.hbp");
    let mut events = 0;
    hbp::visit_hbp_days_with_event_layout(
        &fs::read(&path).unwrap(),
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        EventLayout::HourlySurfaces,
        |record| {
            let Event::EventPayload(e) = record else {
                return;
            };
            events += 1;
            assert_eq!((e.calendar_year, e.julian_day), (1, 1));
            let rows = e.intervals.as_ref().unwrap();
            // Parent --trace 1 1, cumulative post-depression metres at
            // 540, 627.51447 and 3600 s. Interpolate at the first edge.
            let first = 0.0049176016 + (0.0063173217 - 0.0049176016) * 60. / (627.51447 - 540.);
            let share = first / 0.04119482;
            for k in 0..6 {
                let hour: f64 = rows[..6].iter().map(|r| r[k]).sum();
                assert!(hour > 0.);
                // Three printed REAL depths and one REAL time.
                assert!((rows[0][k] / hour - share).abs() <= 4. * f64::from(f32::EPSILON));
                // The last contributing row closes at 4680 s.
                assert!(rows[8..].iter().all(|r| r[k] == 0.));
            }
        },
    )
    .unwrap();
    assert_eq!(events, 1);
}

fn chemistry_deck(root: &Path, id: i32, selection: Option<&str>) -> String {
    let dir = root.join(format!("p{id}"));
    fs::create_dir(&dir).unwrap();
    let fixture =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("diagnostics/hillslopes/wq/indian_spray");
    for file in fs::read_dir(fixture).unwrap() {
        let file = file.unwrap();
        fs::copy(file.path(), dir.join(file.file_name())).unwrap();
    }
    let mut control = format!(
        r#"
schema = "wepp-forest-hillslope-runfile-v1"
run_name = "Indian Head"
unit_system = "metric"
hillslope_id = {id}
water_balance = "hourly"
distributed_hydrology = false
years = 1
[inputs]
management = "p2.man"
slope = "p2.slp"
climate = "p2.cli"
soil = "p2.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"
[outputs]
pass = "H{id}.hbp"
"#
    );
    if let Some(extra) = selection {
        control.push_str("[water_quality]\nconfig='p2.wq'\n");
        let file = dir.join("p2.wq");
        let original = fs::read_to_string(&file).unwrap();
        fs::write(file, format!("{original}\n{extra}")).unwrap();
    } else {
        fs::write(dir.join("p2.wq"), "invalid stale chemistry").unwrap();
    }
    fs::write(dir.join("run.toml"), control).unwrap();
    format!("p{id}/run.toml")
}

#[test]
fn chemistry_union_keeps_levels_nulls_and_true_zeros() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let off = chemistry_deck(dir, 1, None);
    let default = chemistry_deck(dir, 2, Some(""));
    let layer = chemistry_deck(
        dir,
        3,
        Some(
            "[outputs]\nsoil_layers=true\nmeasures=['vertical_n','runoff_pesticide_1','mobile_n']",
        ),
    );
    let ofe = chemistry_deck(
        dir,
        4,
        Some("[outputs]\nofes=true\nmeasures=['runoff_n','stress_n']"),
    );
    run(dir, &["hillslopes", "output", &ofe, &layer, &off, &default]);
    let path = dir.join("output/interchange/H.wq.daily.parquet");
    let reader = ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap()).unwrap();
    assert_eq!(
        reader.schema().metadata()["wq_schema"],
        "wepp-forest-wq-daily-v2"
    );
    assert!(
        reader
            .schema()
            .fields
            .iter()
            .all(|f| f.metadata().contains_key("description"))
    );
    let mut batches = reader.with_batch_size(6000).build().unwrap();
    let b = batches.next().unwrap().unwrap();
    assert_eq!(b.num_rows(), 365 * (1 + 11 + 2));
    assert!(batches.next().is_none());
    assert!(!dir.join("p1/p2.wq.csv").exists());
    for id in [3, 4] {
        assert_eq!(
            fs::read(dir.join("p2/p2.wq.csv")).unwrap(),
            fs::read(dir.join(format!("p{id}/p2.wq.csv"))).unwrap()
        );
    }
    let ids = col::<Int32Array>(&b, "wepp_id");
    let levels = col::<StringArray>(&b, "level");
    let ofes = col::<Int16Array>(&b, "ofe_id");
    let layers = col::<Int16Array>(&b, "soil_layer");
    for i in 0..b.num_rows() {
        let id = ids.value(i);
        let level = levels.value(i);
        assert!(matches!(id, 2..=4));
        assert_eq!(ofes.is_null(i), level == "hillslope");
        assert_eq!(layers.is_valid(i), level == "soil_layer");
        assert_eq!(col::<Float64Array>(&b, "sediment_p").is_valid(i), id == 2);
        assert_eq!(
            col::<Float64Array>(&b, "stress_n").is_valid(i),
            level == "ofe"
        );
        let pesticide = col::<Float64Array>(&b, "runoff_pesticide_1");
        assert_eq!(
            pesticide.is_valid(i),
            id == 3 && (layers.is_null(i) || layers.value(i) == 1)
        );
        if i == 365 {
            assert_eq!(pesticide.value(i), 0.);
        }
        assert_eq!(
            col::<Float64Array>(&b, "vertical_n").is_valid(i),
            id == 2 || (id == 3 && (layers.is_null(i) || layers.value(i) == 10))
        );
    }
}

#[test]
fn invalid_chemistry_and_late_failure_do_not_publish() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let a = chemistry_deck(dir, 1, Some(include_str!("../examples/wq/outputs.toml")));
    let b = chemistry_deck(dir, 2, Some(""));
    let manifest = dir.join("p2/p2.wq");
    let original = fs::read_to_string(&manifest).unwrap();
    let fail = |command: &[&str], expected: &str| {
        let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(command)
            .output()
            .unwrap();
        let message = String::from_utf8_lossy(&output.stderr);
        assert!(
            !output.status.success() && message.contains(expected),
            "{message}"
        );
        assert!(!dir.join("output/interchange").exists());
        assert!(!dir.join("output/H1.hbp").exists());
    };
    for invalid in ["[]", "[['runoff_p'],true,true]", "false"] {
        fs::write(&manifest, format!("outputs={invalid}\n{original}")).unwrap();
        fail(&["run", &b], "p2.wq");
    }
    for invalid in [
        "measures=[]",
        "measures=['runoff_n','runoff_n']",
        "measures=['imaginary']",
        "ofes=1",
        "soil_layers='true'",
        "ofes=true\nofes=false",
        "ofe=true",
        "measures='runoff_p'",
        "measures=['tile_p']",
        "measures=['runoff_pesticide_2']",
        "measures=['runoff_n','down_n']",
        "measures=['stress_n','uptake_n']",
        "measures=['uptake_n']\nsoil_layers=true",
    ] {
        fs::write(&manifest, format!("{original}\n[outputs]\n{invalid}")).unwrap();
        fail(&["run", &b], "p2.wq");
        assert!(!dir.join("p2/p2.wq.csv").exists());
    }
    fs::write(&manifest, &original).unwrap();
    let control = fs::read_to_string(dir.join(&b)).unwrap();
    fs::write(dir.join(&b), format!("{control}budget='../p1/p2.wq.csv'\n")).unwrap();
    fail(&["hillslopes", "output", &a, &b], "duplicate");
    assert!(!dir.join("p1/p2.wq.csv").exists());
    fs::write(dir.join(&b), control).unwrap();
    fs::write(&manifest, original.replace("p2.chm\"", "absent.chm\"")).unwrap();
    fail(&["hillslopes", "output", &b, &a], "absent.chm");
    fs::write(&manifest, original).unwrap();
    // CSV diagnostics are independent create-new outputs.
    fs::remove_file(dir.join("p1/p2.wq.csv")).unwrap();
    run(dir, &["hillslopes", "output", &b, &a]);
    assert!(dir.join("output/interchange/H.wq.daily.parquet").is_file());
}

fn multi_quality_deck(dir: &Path) {
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("diagnostics/hillslopes/wq/multi");
    for entry in fs::read_dir(fixture).unwrap() {
        let file = entry.unwrap();
        fs::copy(file.path(), dir.join(file.file_name())).unwrap();
    }
    fs::write(
        dir.join("hill.toml"),
        r#"
schema = "wepp-forest-hillslope-runfile-v1"
run_name = "P11 leap year"
unit_system = "metric"
hillslope_id = 11
water_balance = "hourly"
distributed_hydrology = false
years = 1
[inputs]
management = "p11.man"
slope = "p11.slp"
climate = "p11.cli"
soil = "p11.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"
[inputs.snow]
precipitation_phase = "legacy_rst"
rst = -2.0
newsnw = 100.0
ssd = 250.0
[water_quality]
config = "p11.wq"
"#,
    )
    .unwrap();
}

#[test]
fn d6_transfers_lateral_solutes_by_mass_across_different_areas() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    multi_quality_deck(dir);
    let file = dir.join("hill.toml");
    let deck = fs::read_to_string(&file).unwrap();
    fs::write(
        &file,
        deck.replace(
            "distributed_hydrology = false",
            "distributed_hydrology = true",
        ),
    )
    .unwrap();
    run(dir, &["hillslopes", "output", "hill.toml"]);
    let ledger = fs::read_to_string(dir.join("p11.wq.csv")).unwrap();
    let mut lines = ledger.lines();
    let header: Vec<_> = lines.next().unwrap().split(',').collect();
    let mut upstream = [0.; 3];
    let mut received = 0.;
    let mut rows = 0;
    for line in lines {
        let row: Vec<_> = line.split(',').collect();
        let value = |name| {
            row[header.iter().position(|&h| h == name).unwrap()]
                .parse::<f64>()
                .unwrap()
        };
        let i = value("species") as usize - 1;
        let area = value("area_ha");
        let incoming = value("lateral_in") * area;
        let expected = if value("ofe") == 1. { 0. } else { upstream[i] };
        assert!((incoming - expected).abs() <= 4. * f64::EPSILON * expected);
        assert!(value("scaled_residual").abs() < 1e-12);
        upstream[i] = value("lateral_out") * area;
        received += incoming;
        rows += 1;
    }
    assert_eq!(rows, 366 * 3 * 3);
    assert!(received > 0.);
}

#[test]
fn profile_loss_uses_one_bottom_per_ofe_and_modeled_area() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    multi_quality_deck(dir);
    let manifest = dir.join("p11.wq");
    let text = fs::read_to_string(&manifest).unwrap();
    fs::write(
        manifest,
        format!("{text}\n[outputs]\nmeasures=['vertical_n','down_n','up_n']\nsoil_layers=true"),
    )
    .unwrap();
    run(dir, &["hillslopes", "output", "hill.toml"]);
    let file = File::open(dir.join("output/interchange/H.wq.daily.parquet")).unwrap();
    let batch = ParquetRecordBatchReaderBuilder::try_new(file)
        .unwrap()
        .build()
        .unwrap()
        .next()
        .unwrap()
        .unwrap();
    assert_eq!(batch.num_columns(), 8 + 3);
    let loss = col::<Float64Array>(&batch, "vertical_n");
    let ledger = fs::read_to_string(dir.join("p11.wq.csv")).unwrap();
    let mut lines = ledger.lines();
    let header: Vec<_> = lines.next().unwrap().split(',').collect();
    let column = |key| header.iter().position(|&h| h == key).unwrap();
    let mut kg = 0.;
    // 3 January 2000. P11 areas are proportional to the 7.2, 3.6 and 3.6 m lengths.
    let summary = 2 * (1 + 3 * 5);
    for (i, line) in lines.skip(2 * 9).step_by(3).take(3).enumerate() {
        let row: Vec<_> = line.split(',').collect();
        let amount = |key| row[column(key)].parse::<f64>().unwrap();
        let start = summary + 1 + i * 5;
        let bottom = amount("bottom");
        assert_eq!(loss.value(start + 4), bottom);
        assert!(loss.is_valid(start + 4));
        assert!((start..start + 4).all(|j| loss.is_null(j)));
        let internal = ["up_n", "down_n"]
            .iter()
            .map(|name| {
                let transfer = col::<Float64Array>(&batch, name);
                (start..start + 5)
                    .filter(|&j| transfer.is_valid(j))
                    .map(|j| transfer.value(j))
                    .sum::<f64>()
            })
            .sum::<f64>();
        assert!((internal - amount("vertical")).abs() <= 1e-12 * internal.max(1.));
        kg += bottom * [0.024336, 0.012168, 0.012168][i];
    }
    assert!(kg > 0.);
    assert!((loss.value(summary) - kg / 0.048672).abs() <= f64::EPSILON);
}

fn batch_events(dir: &Path, files: &[&str], n: &str, success: bool) -> Vec<serde_json::Value> {
    let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .env("RAYON_NUM_THREADS", "64")
        .env("WEPP_WQ_CONFIG", "obsolete")
        .args(["hillslopes", "output"])
        .args(files)
        .args(["--progress-json", "--threads", n])
        .output()
        .unwrap();
    assert_eq!(
        result.status.success(),
        success,
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    let events: Vec<serde_json::Value> = std::str::from_utf8(&result.stdout)
        .unwrap()
        .lines()
        .map(|s| serde_json::from_str(s).unwrap())
        .collect();
    assert!(events.iter().all(|e| e["v"] == 1));
    assert_eq!(
        events.iter().filter(|e| e["event"] == "terminal").count(),
        files.len()
    );
    let summary = events.last().unwrap();
    assert_eq!(summary["event"], "summary");
    assert_eq!(summary["published"], success);
    assert_eq!(summary["attempted"], files.len());
    events
}

#[test]
fn collect_control_input_and_wq_failures_without_losing_valid_peers() {
    for n in ["1", "4"] {
        let root = tempfile::tempdir().unwrap();
        let dir = root.path();
        let mut files = Vec::new();
        for id in 1..=4 {
            let name = stage_hill(dir, id, true);
            let path = dir.join(&name);
            if id % 2 == 1 {
                fs::write(
                    &path,
                    fs::read_to_string(&path)
                        .unwrap()
                        .replace("p1.cli", &format!("missing{id}")),
                )
                .unwrap();
            }
            files.push(name);
        }
        let wq = chemistry_deck(dir, 5, Some("[outputs]\nmeasures=['bad']"));
        let valid = chemistry_deck(dir, 6, Some(""));
        fs::write(dir.join("malformed"), "x=[").unwrap();
        let events = batch_events(
            dir,
            &[
                "missing",
                &files[2],
                &files[1],
                &wq,
                "malformed",
                &files[3],
                &valid,
                &files[0],
            ],
            n,
            false,
        );
        let failures: Vec<_> = events
            .iter()
            .filter(|e| e["event"] == "failure")
            .map(|e| (e["id"].as_i64(), e["index"].as_u64().unwrap()))
            .collect();
        assert_eq!(
            failures,
            [
                (Some(1), 7),
                (Some(3), 1),
                (Some(5), 3),
                (None, 0),
                (None, 4)
            ]
        );
        assert_eq!(events.last().unwrap()["succeeded"], 3);
        for id in [2, 4, 6] {
            assert!(events.iter().any(|e| e["id"] == id
                && e["event"] == "pass"
                && e["bytes"].as_u64().unwrap() > 0));
        }
        assert!(dir.join("p6/p2.wq.csv").is_file());
        assert_eq!(fs::read_dir(dir.join("output")).unwrap().count(), 0);
    }
}

#[test]
fn hard_link_collision_rolls_back_only_current_additions() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    let hill = stage_hill(dir, 1, true);
    let tables = dir.join("output/interchange");
    fs::create_dir_all(&tables).unwrap();
    let manifest = tables.join("interchange_version.json");
    fs::write(
        &manifest,
        "{\n  \"major\": 1,\n  \"minor\": 2,\n  \"version\": \"1.2\"\n}",
    )
    .unwrap();
    let unrelated = tables.join("downstream");
    fs::write(&unrelated, "keep").unwrap();
    let collision = tables.join("H.wat.parquet");
    fs::write(&collision, "original").unwrap();
    let events = batch_events(dir, &[&hill], "1", false);
    assert!(events.iter().filter(|e| e["event"] == "publish").count() >= 2);
    assert_eq!(events.last().unwrap()["succeeded"], 1);
    assert_eq!(fs::read_to_string(&collision).unwrap(), "original");
    assert!(!dir.join("output/H1.hbp").exists());
    assert_eq!(fs::read_dir(&tables).unwrap().count(), 3);
    fs::remove_file(&collision).unwrap();
    batch_events(dir, &[&hill], "2", true);
    assert_eq!(fs::read_to_string(unrelated).unwrap(), "keep");
    assert_eq!(fs::read_dir(&tables).unwrap().count(), 11);
}

#[test]
fn supervisor_disconnect_after_rename_rolls_back_fresh_directory() {
    use std::io::{self, Write};
    struct Disconnect;
    impl Write for Disconnect {
        fn write(&mut self, line: &[u8]) -> io::Result<usize> {
            let event: serde_json::Value = serde_json::from_slice(line).unwrap();
            if event["event"] == "summary" {
                return Err(io::ErrorKind::BrokenPipe.into());
            }
            Ok(line.len())
        }
        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    let hill = dir.join(stage_hill(dir, 1, true));
    let output = dir.join("output");
    let result = wepp_forest_rs::continuous::run_hillslopes_with(
        &output,
        &[hill.display().to_string()],
        1,
        &false.into(),
        Some(&mut Disconnect),
    );
    assert!(result.unwrap_err().to_string().contains("progress stream"));
    assert_eq!(fs::read_dir(output).unwrap().count(), 0);
}

#[test]
fn omitted_pass_and_disabled_chemistry_cannot_inherit_old_results() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let file = stage_hill(dir, 7, false);
    let output = dir.join("output");
    fs::create_dir_all(output.join("interchange")).unwrap();
    for name in ["H7.hbp", "H23.hbp", "interchange/H.wq.daily.parquet"] {
        let stale = output.join(name);
        fs::write(&stale, "old").unwrap();
        let events = batch_events(dir, &[&file], "1", false);
        assert_eq!(events.last().unwrap()["succeeded"], 1);
        assert_eq!(fs::read_to_string(&stale).unwrap(), "old");
        assert!(!output.join("interchange/H.loss.parquet").exists());
        fs::remove_file(stale).unwrap();
    }
}

#[test]
fn pollutant_confluence_preserves_sources_and_carriers() {
    use openwepp_input_contract::parsers::hbp;
    let root = headwaters();
    let dir = root.path();
    let control = fs::read_to_string(dir.join("p1.run.toml")).unwrap();
    let previous = fs::read(dir.join("passes/H1.hbp")).unwrap();
    run(dir, &["watershed", "parquet.toml", "baseline"]);
    let reports = dir.join("baseline/interchange");
    assert!(reports.join("sediment.channel.daily.parquet").is_file());
    assert!(!reports.join("sediment_delivery.hill.parquet").exists());
    // Each tracer follows just one tributary. Their sum must follow all
    // hillslope sediment through repeated bed visits at the confluence.
    for i in 1..=3 {
        let mut panel = "schema='wepp-forest-pollutants-v1'\n".to_owned();
        for k in [3, 1, 2] {
            let c = if i == k { 1000. } else { 0. };
            panel += &format!(
                "[[constituent]]\nid='H{k}'\nname='Hill {k}'\nsurface_mg_l={c}\nlateral_mg_l=0.0\nbaseflow_mg_l=0.0\nsediment_mg_kg={c}\n"
            );
        }
        fs::write(dir.join(format!("p{i}.toml")), panel).unwrap();
        fs::write(
            dir.join(format!("p{i}.run.toml")),
            control
                .replace("[inputs]", &format!("[inputs]\npollutants='p{i}.toml'"))
                .replace("hillslope_id = 1", &format!("hillslope_id = {i}"))
                .replace("H1.hbp", &format!("H{i}.hbp")),
        )
        .unwrap();
    }
    run(
        dir,
        &[
            "hillslopes",
            "input",
            "p2.run.toml",
            "p1.run.toml",
            "p3.run.toml",
        ],
    );
    for (mode, control) in [
        (
            "src3",
            control
                .replace("[outputs]", "[outputs]\npass_layout='forest_sources'")
                .replace("[inputs]", "[inputs]\npollutants='p1.toml'"),
        ),
        (
            "daily",
            control
                .replace("[inputs]", "[inputs]\npollutants='p1.toml'")
                .replace("hourly", "daily"),
        ),
    ] {
        fs::write(dir.join("unsupported.run.toml"), control).unwrap();
        let mut command = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"));
        command.current_dir(dir).args(["hillslopes", mode]);
        let error = command.arg("unsupported.run.toml").output().unwrap();
        assert!(!error.status.success());
        assert!(String::from_utf8_lossy(&error.stderr).contains("paired hourly"));
        assert!(!dir.join(mode).join("H1.hbp").exists());
    }
    let path = dir.join("input/H1.hbp");
    let bytes = fs::read(&path).unwrap();
    let parse =
        |data: &[u8]| hbp::parse_hbp_from_bytes(data, &path, hbp::HbpParseOptions::strict());
    let plain = parse(&previous).unwrap();
    let tagged = parse(&bytes).unwrap();
    assert!(plain.pollutants.is_empty());
    assert_eq!((plain.schema_minor, tagged.schema_minor), (2, 3));
    assert_eq!(tagged.pollutants[0].id, "H1");
    assert_eq!(tagged.pollutants[0].sediment_mg_kg, 1000.);
    assert_eq!(tagged.directory_entries, plain.directory_entries);
    assert_eq!(
        tagged.payload_blocks[0].stored_block_crc32c,
        plain.payload_blocks[0].stored_block_crc32c
    );
    let id = bytes.windows(6).position(|v| v == b"Hill 1").unwrap();
    let mut broken = bytes.clone();
    broken[id] ^= 1;
    assert!(parse(&broken).is_err());
    // Two length prefixes and the first two-byte ID precede this name.
    let mut broken = bytes.clone();
    broken[id - 14..id - 10].copy_from_slice(&u32::MAX.to_le_bytes());
    assert!(parse(&broken).is_err());
    let original = fs::read_to_string(dir.join("parquet.toml")).unwrap();
    fs::write(
        dir.join("parquet.toml"),
        original.replace("passes/", "input/")
            + "\n[routing]\ntrace_hillslope_sediment=true\nhillslope_event_threshold_kg=0\n",
    )
    .unwrap();
    run(
        dir,
        &["watershed", "parquet.toml", "output", "--threads", "3"],
    );
    run(
        dir,
        &["watershed", "parquet.toml", "serial", "--threads", "1"],
    );
    for name in [
        "pollutant.channel.parquet",
        "pollutant.outlet.parquet",
        "sediment.channel.daily.parquet",
        "sediment_delivery.hill.parquet",
    ] {
        let path = Path::new("interchange").join(name);
        assert!(
            fs::read(dir.join("output").join(&path)).unwrap()
                == fs::read(dir.join("serial").join(&path)).unwrap(),
            "{name}"
        );
    }
    fs::write(
        dir.join("trace-off.toml"),
        original.replace("passes/", "input/")
            + "\n[routing]\ntrace_hillslope_sediment=false\nhillslope_event_threshold_kg=10\n",
    )
    .unwrap();
    run(
        dir,
        &["watershed", "trace-off.toml", "trace-off", "--threads", "1"],
    );
    assert!(
        !dir.join("trace-off/interchange/sediment_delivery.hill.parquet")
            .exists()
    );
    // A reporting cutoff can suppress all hill tags without changing chemistry.
    fs::write(
        dir.join("cutoff.toml"),
        original.replace("passes/", "input/")
            + "\n[routing]\ntrace_hillslope_sediment=true\nhillslope_event_threshold_kg=1e20\n",
    )
    .unwrap();
    run(
        dir,
        &["watershed", "cutoff.toml", "filtered", "--threads", "1"],
    );
    for name in [
        "pollutant.channel.parquet",
        "pollutant.outlet.parquet",
        "sediment.channel.daily.parquet",
    ] {
        let path = Path::new("interchange").join(name);
        assert!(
            fs::read(dir.join("trace-off").join(&path)).unwrap()
                == fs::read(dir.join("output").join(&path)).unwrap(),
            "{name}"
        );
        assert_eq!(
            fs::read(dir.join("filtered").join(&path)).unwrap(),
            fs::read(dir.join("output").join(path)).unwrap(),
            "{name}"
        );
    }
    let file = File::open(dir.join("filtered/interchange/sediment_delivery.hill.parquet")).unwrap();
    let filtered = ParquetRecordBatchReaderBuilder::try_new(file)
        .unwrap()
        .build()
        .unwrap()
        .next()
        .unwrap()
        .unwrap();
    assert!(
        values(&filtered, "outlet_delivery_kg")
            .iter()
            .all(|kg| *kg == 0.)
    );
    for mode in ["daily", "runoff"] {
        let bad = original.replace("passes/", "input/")
            + &format!("\n[routing]\nsediment_mode='{mode}'\n");
        fs::write(dir.join("invalid.toml"), bad).unwrap();
        let error = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(["watershed", "invalid.toml", "rejected"])
            .output()
            .unwrap();
        assert!(!error.status.success());
        assert!(String::from_utf8_lossy(&error.stderr).contains("pollutant"));
        assert!(!dir.join("rejected/interchange").exists());
    }
    for name in [
        "sediment_budget.csv",
        "bed_storage.csv",
        "interchange/chanwb.parquet",
        "interchange/ebe_pw0.parquet",
    ] {
        assert!(
            fs::read(dir.join("baseline").join(name)).unwrap()
                == fs::read(dir.join("output").join(name)).unwrap(),
            "{name}"
        );
    }
    let report = |name: &str| {
        let path = dir.join(format!("output/interchange/{name}.parquet"));
        let builder = ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap()).unwrap();
        let schema = builder.schema().clone();
        let mut reader = builder.with_batch_size(365 * 3).build().unwrap();
        let first = reader.next().unwrap().unwrap();
        assert!(reader.next().is_none());
        first.with_schema(schema).unwrap()
    };
    let annual = report("pollutant.channel");
    let days = report("pollutant.outlet");
    assert_eq!(annual.num_rows(), 9);
    assert_eq!(days.num_rows(), 365 * 3);
    let exported = values(&annual, "particulate_kg");
    let hills = report("sediment_delivery.hill");
    assert_eq!(hills.num_rows(), 3);
    for (i, &kg) in values(&hills, "outlet_delivery_kg").iter().enumerate() {
        let reference = 1000. * exported[6 + i];
        assert!(
            (kg - reference).abs() < reference * 1e-11,
            "hill {}: {kg} vs {reference}",
            i + 1
        );
        for (ratio, den) in [
            ("hillslope_to_outlet_sdr", "gross_detachment_kg"),
            ("channel_delivery_ratio", "hillslope_export_kg"),
        ] {
            assert_eq!(values(&hills, ratio)[i], kg / values(&hills, den)[i]);
        }
    }
    let bed = report("sediment.channel.daily");
    assert_eq!(bed.num_rows(), 365 * 3);
    assert_eq!(bed.schema().metadata()["sediment_mode"], "hourly");
    let mut opening = [0.; 3];
    for i in 0..bed.num_rows() {
        let (dep, rem, close) = (
            values(&bed, "bed_deposition_kg")[i],
            values(&bed, "bed_remobilization_kg")[i],
            values(&bed, "bed_storage_end_kg")[i],
        );
        let mass: f64 = opening[i % 3] + dep;
        assert!((mass - rem - close).abs() <= 1e-11 * mass);
        opening[i % 3] = close;
    }
    assert!(exported[0] > 0. && exported[4] > 0.);
    assert_eq!(exported[1..4], [0.; 3]);
    assert_eq!(exported[5], 0.);
    let mut routed = [0.; 365];
    let csv = fs::read_to_string(dir.join("output/bed_storage.csv")).unwrap();
    let mut lines = csv.lines();
    // out_hill_kg already includes the previously stored subset.
    let hill = lines
        .next()
        .unwrap()
        .split(',')
        .position(|name| name == "out_hill_kg")
        .unwrap();
    for line in lines {
        let row: Vec<_> = line.split(',').collect();
        if row[2] == "6" {
            let index = row[1].parse::<usize>().unwrap() - 1;
            routed[index] += row[hill].parse::<f64>().unwrap();
        }
    }
    // Storage is a succession of subtractions. Its rounding error is
    // absolute on the scale of the mass handled, even when only a trace
    // remains. Compare every date against the year’s transported mass.
    let scale = routed.iter().sum::<f64>() / 1000.;
    for (d, kg) in routed.into_iter().enumerate() {
        let expected = kg / 1000.;
        let actual = values(&days, "particulate_kg")[3 * d..3 * d + 3]
            .iter()
            .sum::<f64>();
        // Three sources, five classes, 144 steps through two reaches, two updates.
        let updates = 3. * 5. * 144. * 2. * 2.;
        assert!(
            (actual - expected).abs() <= scale * updates * f64::EPSILON,
            "day {} {actual} vs {expected}",
            d + 1
        );
    }
    for field in ["dissolved_kg", "particulate_kg", "total_kg", "discharge_m3"] {
        for k in 0..3 {
            let sum = values(&days, field).iter().skip(k).step_by(3).sum::<f64>();
            let annual_sum = values(&annual, field)[6 + k];
            assert!(
                (annual_sum - sum).abs() <= 365. * f64::EPSILON * sum,
                "{field}"
            );
        }
    }
    // A legacy pass must never be interpreted as a zero-load hill.
    fs::write(path, previous).unwrap();
    let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["watershed", "parquet.toml", "mix"])
        .output()
        .unwrap();
    assert!(!result.status.success());
    assert!(String::from_utf8_lossy(&result.stderr).contains("pollutant IDs"));
    assert!(!dir.join("mix/interchange").exists());
}

#[test]
fn daily_and_runoff_sediment_reports_cover_unselected_reaches() {
    let root = headwaters();
    let dir = root.path();
    fs::write(dir.join("chan.inp"), "1 600\n0\n1\n6\n").unwrap();
    // With no new channel erosion the three source totals recover outlet export.
    let section = fs::read_to_string(dir.join("w.chn"))
        .unwrap()
        .replace("1e-06 19.0", "0.0 19.0");
    fs::write(dir.join("w.chn"), section).unwrap();
    let base = fs::read_to_string(dir.join("parquet.toml")).unwrap();
    let base = base.split("[outputs.channel_sediment]").next().unwrap();
    for mode in ["daily", "runoff"] {
        fs::write(
            dir.join("mode.toml"),
            format!("{base}\n[routing]\nsediment_mode='{mode}'\ntrace_hillslope_sediment=true\nhillslope_event_threshold_kg=0\n"),
        )
        .unwrap();
        run(dir, &["watershed", "mode.toml", mode, "--threads", "3"]);
        let table = |output: &str, name: &str| {
            let path = dir
                .join(output)
                .join("interchange")
                .join(format!("{name}.parquet"));
            let b = ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap()).unwrap();
            let schema = b.schema().clone();
            let mut reader = b.with_batch_size(2048).build().unwrap();
            let rows = reader.next().unwrap().unwrap().with_schema(schema).unwrap();
            assert!(reader.next().is_none());
            rows
        };
        let bed = table(mode, "sediment.channel.daily");
        assert_eq!(bed.schema().metadata()["sediment_mode"], mode);
        assert_eq!(bed.num_rows(), 3 * 365);
        assert_eq!(
            &col::<Int32Array>(&bed, "wepp_id").values()[..3],
            &[4, 5, 6]
        );
        for name in ["bed_remobilization_kg", "bed_storage_end_kg"] {
            assert_eq!(
                bed.column_by_name(name).unwrap().null_count(),
                if mode == "daily" { 3 * 365 } else { 0 }
            );
        }
        let ebe = table(mode, "ebe_pw0");
        assert_eq!(ebe.num_rows(), 365);
        let outlet: f64 = values(&ebe, "sediment_yield").iter().sum();
        assert!(outlet > 0.);
        assert!(
            values(&bed, "sediment_export_kg")
                .iter()
                .skip(2)
                .step_by(3)
                .eq(values(&ebe, "sediment_yield"))
        );
        let hills = table(mode, "sediment_delivery.hill");
        let delivered: f64 = values(&hills, "outlet_delivery_kg").iter().sum();
        assert!(
            (delivered - outlet).abs() <= 2e-6 * outlet,
            "{mode} {delivered} vs {outlet}"
        );

        let filtered = format!("{mode}-filtered");
        fs::write(
            dir.join("filtered.toml"),
            format!(
                "{base}\n[routing]\nsediment_mode='{mode}'\ntrace_hillslope_sediment=true\nhillslope_event_threshold_kg=1e20\n"
            ),
        )
        .unwrap();
        run(
            dir,
            &["watershed", "filtered.toml", &filtered, "--threads", "3"],
        );
        let omitted = table(&filtered, "sediment_delivery.hill");
        assert_eq!(
            omitted.schema().metadata()["hillslope_event_threshold_kg"]
                .parse::<f64>()
                .unwrap(),
            1e20
        );
        assert!(
            values(&omitted, "outlet_delivery_kg")
                .iter()
                .all(|v| *v == 0.)
        );
        for name in ["hillslope_export_kg", "gross_detachment_kg"] {
            assert_eq!(values(&omitted, name), values(&hills, name));
        }
        assert_eq!(table(&filtered, "sediment.channel.daily"), bed);
    }
}

#[test]
fn climate_v2_reads_standalone_and_rejects_inconsistent_forcing() {
    use arrow_array::ArrayRef;
    use parquet::{arrow::ArrowWriter, file::properties::WriterProperties};
    use std::sync::Arc;
    use wepp_forest_rs::continuous::climate_input::{Humidity, read};

    let fixture = Path::new("tests/fixtures/climate-v2/h4.cli.parquet");
    let input = read(fixture).unwrap();
    let days = input.days.unwrap();
    assert_eq!(days.len(), 365);
    assert!(!days[0].source_observed);
    assert_eq!(
        days[0].humidity,
        Humidity::RelativePct { min: 30., max: 90. }
    );
    let climate = input.climate;
    assert_eq!(climate.metadata.elev, 2554.25);
    assert_eq!(climate.mode.itemp, 1);
    assert!(!climate.mode.breakpoint_enabled);
    assert_eq!(climate.monthly.obmaxt[0], 11.905556678771973);
    let cli = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .arg("forcing")
        .arg(fixture)
        .output()
        .unwrap();
    assert!(cli.status.success());
    let csv = String::from_utf8(cli.stdout).unwrap();
    assert!(csv.lines().nth(3).unwrap().starts_with("2021,1,3,0.00002,"));

    // Rewrite one column or footer at a time. Force the calendar check
    // across a batch boundary as well as a Parquet row group boundary.
    let reader = ParquetRecordBatchReaderBuilder::try_new(File::open(fixture).unwrap()).unwrap();
    let mut footer = reader
        .metadata()
        .file_metadata()
        .key_value_metadata()
        .unwrap()
        .clone();
    footer.retain(|kv| kv.key != "ARROW:schema");
    let batch = reader.build().unwrap().next().unwrap().unwrap();
    let root = tempfile::tempdir().unwrap();
    let path = root.path().join("weather.cli.parquet");
    let write = |key: &str, replacement: Option<(&str, ArrayRef)>| {
        let mut fields = footer.clone();
        if !key.is_empty() {
            fields.iter_mut().find(|kv| kv.key == key).unwrap().value = Some("1".into());
        }
        let props = WriterProperties::builder()
            .set_key_value_metadata(Some(fields))
            .build();
        let mut arrays = batch.columns().to_vec();
        if let Some((name, values)) = replacement {
            arrays[batch.schema().index_of(name).unwrap()] = values;
        }
        let modified = RecordBatch::try_new(batch.schema(), arrays).unwrap();
        let mut out =
            ArrowWriter::try_new(File::create(&path).unwrap(), batch.schema(), Some(props))
                .unwrap();
        out.write(&modified.slice(0, 1)).unwrap();
        out.flush().unwrap();
        out.write(&modified.slice(1, 364)).unwrap();
        out.close().unwrap();
    };
    write("", None);
    assert_eq!(read(&path).unwrap().climate, climate);
    for key in [
        "cligen.output_schema_version",
        "cligen.climate_header",
        "cligen.provenance",
    ] {
        write(key, None);
        assert!(read(&path).is_err(), "{key}");
    }
    let bad = |name: &str, values: ArrayRef, expected: &str| {
        write("", Some((name, values)));
        let msg = read(&path).err().unwrap().to_string();
        assert!(msg.contains(expected), "{msg}");
    };
    bad(
        "day_of_month",
        Arc::new(Int8Array::from(vec![1; 365])),
        "2021-01-02",
    );
    bad(
        "run_id",
        Arc::new(StringArray::from(vec!["other"; 365])),
        "inconsistent run",
    );
    bad(
        "humidity_method",
        Arc::new(StringArray::from(vec!["unknown"; 365])),
        "humidity",
    );
    bad(
        "rhmin_pct",
        Arc::new(Float64Array::new_null(365)),
        "humidity",
    );
    bad(
        "rhmax_pct",
        Arc::new(Float64Array::from(vec![101.; 365])),
        "humidity",
    );
    bad(
        "vpdmin_pa",
        Arc::new(Float64Array::from(vec![0.; 365])),
        "humidity",
    );
    bad(
        "tdew_c",
        Arc::new(Float64Array::from(vec![f64::NAN; 365])),
        "weather",
    );
}

fn trace_snowfall_mm(dir: &Path, julian: usize) -> f64 {
    let output = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["run", "hill.toml", "--trace", "1", &julian.to_string()])
        .output()
        .unwrap();
    let trace = String::from_utf8(output.stderr).unwrap();
    assert!(output.status.success(), "{trace}");
    trace
        .split_whitespace()
        .filter_map(|s| s.strip_prefix("snowfall_m="))
        .map(|s| s.parse::<f64>().unwrap() * 1000.)
        .sum()
}

#[test]
fn climate_v2_partitions_the_same_storm_on_hills_and_channels() {
    // Same daily TD and weather. At -1 C the two pairs give 60% RH
    // and 5 Pa deficit, respectively. Verify partition before refreezing.
    // Closing SWE references use b3964166 with the explicit N5 "both" settings.
    for (file, distributed, snowfall, channel_swe) in [
        ("h4", true, 79.97449, 79.591542),
        ("vpd", false, 76.56419, 79.164617),
    ] {
        let temp = tempfile::tempdir().unwrap();
        let dir = temp.path();
        let base = Path::new("examples/run-files");
        for name in ["pw0.chn", "pw0.str", "pw0.slp", "chan.inp"] {
            fs::copy(base.join(name), dir.join(name)).unwrap();
        }
        for name in ["channel.man", "channel.sol"] {
            fs::copy(
                Path::new("tests/fixtures/channel-runon").join(name),
                dir.join(name),
            )
            .unwrap();
        }
        stage_hill(dir, 1, true);
        let path = format!("{file}.cli.parquet");
        fs::copy(
            Path::new("tests/fixtures/climate-v2").join(&path),
            dir.join(&path),
        )
        .unwrap();
        let phase = "precipitation_phase = \"harder_pomeroy_hourly\"";
        let hill = fs::read_to_string(dir.join("hill1.toml"))
            .unwrap()
            .replace("years = 3", "years = 1")
            .replace("p1.cli", &path)
            .replace("precipitation_phase = \"legacy_rst\"", phase)
            .replace("ssd = 250.0", "");
        fs::write(
            dir.join("hill.toml"),
            hill.replace(
                "distributed_hydrology = false",
                &format!("distributed_hydrology = {distributed}"),
            ),
        )
        .unwrap();
        let ws = include_str!("../examples/run-files/pw0.run.toml")
            .replace("../../tests/fixtures/channel-runon/", "")
            .replace("../delicate-game/", "")
            .replace("p1.cli", &path);
        fs::write(
            dir.join("ws.toml"),
            format!("{ws}\n[inputs.snow]\n{phase}\n"),
        )
        .unwrap();
        run(
            dir,
            &["hillslopes", "output", "hill.toml", "--threads", "1"],
        );
        run(dir, &["watershed", "ws.toml", "output", "--threads", "2"]);
        assert!((trace_snowfall_mm(dir, 1) - snowfall).abs() < 0.0001);
        for (name, p, swe, rm) in [
            ("H.wat", "P", "Snow-Water", "RM"),
            ("chnwb", "P (mm)", "Snow Water (mm)", "RM (mm)"),
        ] {
            let table = read(dir, name, 365);
            let water = values(&table, p)[0];
            assert_eq!(water, 80.);
            let snow = values(&table, swe)[0];
            let liquid = values(&table, rm)[0];
            let tolerance = 24. * f64::from(f32::EPSILON) * water;
            let expected_swe = if name == "H.wat" { 80. } else { channel_swe };
            assert!((snow - expected_swe).abs() < tolerance, "{name} {snow}");
            assert!((snow + liquid - water).abs() < tolerance);
        }
    }
}

const V3: &str = "tests/fixtures/climate-v3/site.cli.parquet";

#[test]
fn embedded_air_requires_v3_lineage_daily_extrema_and_digest() {
    use arrow_array::FixedSizeListArray;
    use parquet::{arrow::ArrowWriter, file::properties::WriterProperties};
    use std::sync::Arc;
    use wepp_forest_rs::continuous::climate_input::read;

    let input = read(Path::new(V3)).unwrap();
    let days = input.days.unwrap();
    assert_eq!(days.len(), 731);
    assert!(!days[424].source_observed);
    let air = input.hourly_air.unwrap();
    assert_eq!(air.len(), 731);
    assert_eq!(
        (air[0][0], air[0][23], air[1][0], air[1][23]),
        (-3., 6.5, 7.5, -2.)
    );
    assert_eq!(air[2], [-1.; 24]);
    assert_eq!((air[364][23], air[365][0]), (15., -7.5));
    assert_eq!(air[424][0], 5.1053505);
    assert_eq!(air[730][23], -3.);

    let reader = ParquetRecordBatchReaderBuilder::try_new(File::open(V3).unwrap()).unwrap();
    let mut footer = reader
        .metadata()
        .file_metadata()
        .key_value_metadata()
        .unwrap()
        .clone();
    footer.retain(|kv| kv.key != "ARROW:schema");
    let b = reader.build().unwrap().next().unwrap().unwrap();
    let root = tempfile::tempdir().unwrap();
    let file = root.path().join("air.cli.parquet");
    let lists = col::<FixedSizeListArray>(&b, "hourly_air_c");
    let original = lists
        .values()
        .as_any()
        .downcast_ref::<Float64Array>()
        .unwrap();
    // Re-encode with a split at the year boundary. In each negative case
    // change only one declaration or one sample.
    let rewrite = |change: Option<(usize, f64)>, bad: &str| {
        let mut keys = footer.clone();
        let mut schema = b.schema().as_ref().clone();
        // Projected batches omit the schema-level metadata. Reattach the
        // original two Arrow declarations independently of the footer.
        schema
            .metadata
            .insert("cligen.output_schema", "org.openwepp.cligen.cli.parquet");
        schema.metadata.insert("cligen.output_schema_version", "3");
        if bad == "arrow" {
            schema.metadata.insert("cligen.output_schema_version", "2");
        } else if !bad.is_empty() {
            let kv = keys.iter_mut().find(|kv| kv.key == bad).unwrap();
            let text = kv.value.as_mut().unwrap();
            if bad == "cligen.provenance" {
                *text = text.replace("synthetic-donor", "different-donor");
            } else {
                *text = "2".into();
            }
        }
        let props = WriterProperties::builder()
            .set_key_value_metadata(Some(keys))
            .build();
        let mut columns = b.columns().to_vec();
        if let Some((slot, value)) = change {
            let mut x = original.values().to_vec();
            x[slot] = value;
            let (field, _, _, _) = lists.clone().into_parts();
            columns[23] = Arc::new(FixedSizeListArray::new(
                field,
                24,
                Arc::new(Float64Array::from(x)),
                None,
            ));
        }
        let data = RecordBatch::try_new(Arc::new(schema), columns).unwrap();
        let mut out =
            ArrowWriter::try_new(File::create(&file).unwrap(), data.schema(), Some(props)).unwrap();
        out.write(&data.slice(0, 365)).unwrap();
        out.flush().unwrap();
        out.write(&data.slice(365, 366)).unwrap();
        out.close().unwrap();
    };
    rewrite(None, "");
    assert_eq!(read(&file).unwrap().hourly_air.unwrap(), air);
    for (change, bad, reason) in [
        (None, "cligen.output_schema_version", "inconsistent"),
        (None, "arrow", "Arrow metadata"),
        (None, "cligen.provenance", "lineage"),
        (None, "cligen.provenance_schema_version", "inconsistent"),
        (Some((0, -2.)), "", "extrema"),
        (Some((1, f64::NAN)), "", "slot 1"),
        (Some((424 * 24, 50.)), "", "2020-02-29"),
        // This change vanishes in f32. The digest must use the stored f64.
        (
            Some((424 * 24, original.value(424 * 24).next_up())),
            "",
            "digest",
        ),
    ] {
        rewrite(change, bad);
        let message = read(&file).err().unwrap().to_string();
        assert!(message.contains(reason), "{bad} {message}");
    }
}

#[test]
fn v3_hillslope_and_channel_use_receiving_air_once() {
    let temp = tempfile::tempdir().unwrap();
    let dir = temp.path();
    for name in ["pw0.chn", "pw0.str", "pw0.slp", "chan.inp"] {
        fs::copy(Path::new("examples/run-files").join(name), dir.join(name)).unwrap();
    }
    for name in ["channel.man", "channel.sol"] {
        fs::copy(
            Path::new("tests/fixtures/channel-runon").join(name),
            dir.join(name),
        )
        .unwrap();
    }
    fs::copy(V3, dir.join("site.cli.parquet")).unwrap();
    let hill = fs::read_to_string(dir.join(stage_hill(dir, 1, true)))
        .unwrap()
        .replace("years = 3", "years = 2")
        .replace("p1.cli", "site.cli.parquet")
        .replace(
            "precipitation_phase = \"legacy_rst\"",
            "precipitation_phase='harder_pomeroy_hourly'",
        )
        .replace("ssd = 250.0", "");
    let ws = include_str!("../examples/run-files/pw0.run.toml")
        .replace("../../tests/fixtures/channel-runon/", "")
        .replace("../delicate-game/", "")
        .replace("years = 1", "years = 2")
        .replace("p1.cli", "site.cli.parquet")
        .replace("# [inputs.snow]", "[inputs.snow]")
        .replace("# precipitation_phase", "precipitation_phase");
    fs::write(dir.join("hill.toml"), &hill).unwrap();
    fs::write(dir.join("ws.toml"), &ws).unwrap();
    run(
        dir,
        &["hillslopes", "output", "hill.toml", "--threads", "1"],
    );
    run(dir, &["watershed", "ws.toml", "output", "--threads", "2"]);
    assert!((trace_snowfall_mm(dir, 3) - 6.905122).abs() < 0.00003);
    assert!((trace_snowfall_mm(dir, 13) - 0.0510944).abs() < 0.00003);
    for (name, p, swe, rm) in [
        ("H.wat", "P", "Snow-Water", "RM"),
        ("chnwb", "P (mm)", "Snow Water (mm)", "RM (mm)"),
    ] {
        let table = read(dir, name, 731);
        let (water, snow, liquid) = (values(&table, p), values(&table, swe), values(&table, rm));
        assert_eq!(water[424], 2.); // Masked leap day remains forcing.
        let tol = 24. * f64::from(f32::EPSILON) * 7.25;
        // b3964166 with the explicit N5 pair. Hillslope and channel heat differ.
        let expected = if name == "H.wat" { 5.850545 } else { 0. };
        assert!((snow[2] - expected).abs() < tol);
        assert!((snow[2] + liquid[2] - 7.25).abs() < tol);
        // The Jan 13 storm ends one hour into Jan 14.
        assert!((water[13] - 7.25 / 14.).abs() < tol);
        assert_eq!(snow[12], 0.);
        assert!((liquid[12] + liquid[13] + snow[13] - 7.25).abs() < tol);
    }
    let invoke = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
            .current_dir(dir)
            .args(args)
            .output()
            .unwrap()
    };
    let output = invoke(&["run", "hill.toml", "--trace", "1", "14"]);
    assert!(output.status.success());
    let trace = String::from_utf8(output.stderr).unwrap();
    assert!(trace.contains("winter_hour=1 air_c=4.1053505 raw_c=4.1053505 "));
    for method in ["smoothed", "legacy_hrtmp"] {
        for (base, args) in [
            (&hill, vec!["run", "bad.toml"]),
            (&ws, vec!["watershed", "bad.toml", "bad-output"]),
        ] {
            let conflict = base.replace(
                "[inputs]",
                &format!("[inputs]\nhourly_temperature='{method}'"),
            );
            fs::write(dir.join("bad.toml"), conflict).unwrap();
            let result = invoke(&args);
            assert!(!result.status.success());
            let msg = String::from_utf8(result.stderr).unwrap();
            assert!(msg.contains("Remove inputs.hourly_temperature"), "{msg}");
        }
    }
}

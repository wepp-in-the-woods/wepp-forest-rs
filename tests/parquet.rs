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

#[test]
fn dry_hills_combine_by_id_without_padding_or_empty_schema_loss() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    run(dir, &["hillslopes", "output", "19", P1, "2", P1]);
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
    assert!((values(&wat, "SoilWaterTotal")[0] - 71.02).abs() < 0.005);
    assert!((values(&wat, "Snow-Water")[0] - 4.30).abs() < 0.005);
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
        vec![
            "hillslopes",
            "output",
            "--write-pass",
            "1",
            P1,
            "2",
            "missing.run.toml",
        ],
        vec!["hillslopes", "output", "1", P1, "1", P1],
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
    run(dir, &["run", P1, "--parquet", "output", "4"]);
    let path = dir.join("output/interchange/H.wat.parquet");
    let first = fs::read(&path).unwrap();
    let result = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["hillslopes", "output", "--write-pass", "3", P1])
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
    run(
        dir,
        &["hillslopes", "output", "--write-pass", "1", "p1.run.toml"],
    );
    assert!(check_hourly_pass(dir) > 0);
    let wat = read(dir, "H.wat", 366);
    let pass = read(dir, "H.pass", 366);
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
format = "text"
outlet_timing = true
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
    run(
        dir,
        &[
            "watershed",
            "pw0.run.toml",
            "output",
            "--parquet",
            "--interval-average",
        ],
    );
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
        ""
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
        run(
            dir,
            &[
                "watershed",
                "pw0.run.toml",
                &output,
                "--parquet",
                "--interval-average",
                "--sediment",
                mode,
            ],
        );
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
    run(
        dir,
        &[
            "hillslopes",
            "passes",
            "--write-pass",
            "1",
            "p1.run.toml",
            "2",
            "p1.run.toml",
            "3",
            "p1.run.toml",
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
    root
}

#[test]
fn two_headwaters_and_their_confluence_publish_in_deck_order_at_any_worker_count() {
    let root = headwaters();
    let dir = root.path();
    for (out, threads) in [("output", "1"), ("parallel", "8")] {
        run(
            dir,
            &[
                "watershed",
                "pw0.run.toml",
                out,
                "--threads",
                threads,
                "--parquet",
            ],
        );
    }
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
    run(
        dir,
        &[
            "watershed",
            "pw0.run.toml",
            "explicit",
            "--sediment",
            "hourly",
        ],
    );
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
    run(
        dir,
        &[
            "hillslopes",
            "output",
            "--write-pass",
            "--forest-sources",
            "1",
            "p1.run.toml",
        ],
    );
    let path = dir.join("output/H1.hbp");
    let bytes = fs::read(&path).unwrap();
    let direct = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(["write-pass", "p1.run.toml", "1", "--forest-sources"])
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
            if year == 1 && matches!(day, 1 | 4) {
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
    assert_eq!(checked, [1, 4]);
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
    run(dir, &["hillslopes", "output", "--write-pass", "1", road]);
    let events = read(dir, "H.ebe", 475);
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
    assert_eq!(check_hourly_pass(dir), 255);
}

#[test]
fn pollutant_confluence_preserves_sources_and_carriers() {
    use openwepp_input_contract::parsers::hbp;
    let root = headwaters();
    let dir = root.path();
    let control = fs::read_to_string(dir.join("p1.run.toml")).unwrap();
    let previous = fs::read(dir.join("passes/H1.hbp")).unwrap();
    run(dir, &["watershed", "pw0.run.toml", "baseline", "--parquet"]);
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
            control.replace("[inputs]", "[inputs]\npollutants='p1.toml'"),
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
        if mode == "src3" {
            command.arg("--forest-sources");
        }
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
    assert_eq!((plain.schema_minor, tagged.schema_minor), (1, 3));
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
    let original = fs::read_to_string(dir.join("pw0.run.toml")).unwrap();
    fs::write(
        dir.join("pw0.run.toml"),
        original.replace("passes/", "input/"),
    )
    .unwrap();
    run(
        dir,
        &[
            "watershed",
            "pw0.run.toml",
            "output",
            "--parquet",
            "--threads",
            "3",
        ],
    );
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
        let path = dir.join(format!("output/interchange/pollutant.{name}.parquet"));
        let mut reader = ParquetRecordBatchReaderBuilder::try_new(File::open(path).unwrap())
            .unwrap()
            .with_batch_size(365 * 3)
            .build()
            .unwrap();
        let first = reader.next().unwrap().unwrap();
        assert!(reader.next().is_none());
        first
    };
    let annual = report("channel");
    let days = report("outlet");
    assert_eq!(annual.num_rows(), 9);
    assert_eq!(days.num_rows(), 365 * 3);
    let exported = values(&annual, "particulate_kg");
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
    for (d, kg) in routed.into_iter().enumerate() {
        let expected = kg / 1000.;
        let actual = values(&days, "particulate_kg")[3 * d..3 * d + 3]
            .iter()
            .sum::<f64>();
        // Three sources, five classes, 144 steps through two reaches.
        assert!(
            (actual - expected).abs() <= expected * (3. * 5. * 144. * 2.) * f64::EPSILON,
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
        .args(["watershed", "pw0.run.toml", "mix", "--parquet"])
        .output()
        .unwrap();
    assert!(!result.status.success());
    assert!(String::from_utf8_lossy(&result.stderr).contains("pollutant IDs"));
    assert!(!dir.join("mix/interchange").exists());
}

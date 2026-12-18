//! Exercise the shipped contracts through the public CLI from an unrelated cwd.
use std::{
    fs,
    path::Path,
    process::{Command, Output},
};
use wepp_forest_rs::runfile::{Hillslope, Watershed};

const HILL: &str = include_str!("../examples/run-files/p1.run.toml");
const WS: &str = include_str!("../examples/run-files/pw0.run.toml");

fn invoke(dir: &Path, args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args(args)
        .output()
        .unwrap()
}
fn success(dir: &Path, args: &[&str]) {
    let r = invoke(dir, args);
    assert!(
        r.status.success(),
        "{args:?} {}",
        String::from_utf8_lossy(&r.stderr)
    );
}

#[test]
fn reject_legacy_wrong_role_typos_and_invalid_ids() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("control");
    for text in [
        WS.to_string(),
        include_str!("../examples/delicate-game/p1.run").to_string(),
        HILL.replace("-v1", "-v2"),
        HILL.replace("metric", "english"),
        HILL.replace("hourly", "annual"),
        HILL.replace("years = 1", "years = 0"),
        HILL.replace("hillslope_id = 1", "hillslope_id = 0"),
        HILL.replace("H1.hbp", "H2.hbp"),
        HILL.replace("rst =", "rsst ="),
        HILL.replace("p1.cli", " "),
        format!("{HILL}\n[inputs.irrigation]\nsystem='furrow'"),
    ] {
        fs::write(&path, &text).unwrap();
        assert!(Hillslope::read(&path).is_err(), "{text}");
    }
    for text in [
        HILL.to_string(),
        WS.replace("-v1", "-v2"),
        WS.replace("hillslope_id = 1", "hillslope_id = 2"),
        format!("{WS}\n[[inputs.hillslopes_block]]\nhillslope_id=1\npass_file='b.hbp'"),
        WS.replace("sediment_budget.csv", "../out.csv"),
        WS.replace("sediment_budget.csv", "water_events.csv"),
        WS.replace("sediment_budget.csv", "bed_storage.csv"),
        WS.replace("sediment_budget.csv", "C:\\code.csv"),
        WS.replace("budget =", "enabled ="),
        WS.replace("remobilization_share", "release"),
        format!("{WS}\n[inputs.r3_response]\nonset_ratio=0"),
        format!("{WS}\n[inputs.r3_response]\npickup_limit_ratio=nan"),
        format!("{WS}\n[inputs.r3_response]\nunknown=1"),
    ] {
        fs::write(&path, &text).unwrap();
        assert!(Watershed::read(&path).is_err(), "{text}");
    }
}

#[test]
fn short_storm_settings_are_optional_and_specific_to_the_watershed() {
    let tmp = tempfile::tempdir().unwrap();
    let file = tmp.path().join("control");
    let read = |suffix: &str| {
        fs::write(&file, format!("{WS}\n{suffix}")).unwrap();
        Watershed::read(&file).map(|w| w.short_storm)
    };
    for suffix in ["", "[short_storm]", "[short_storm]\ncheck_spacing = false"] {
        let settings = read(suffix).unwrap();
        assert_eq!(settings.seconds, 10);
        assert!(!settings.check_spacing);
        assert_eq!(settings.output, "short_storm");
    }
    for step in [5, 10, 15, 30, 60, 120] {
        let settings = read(&format!(
            "[short_storm]\nseconds = {step}\ncheck_spacing = true\noutput = '../test results'"
        ))
        .unwrap();
        assert_eq!(settings.seconds, step);
        assert!(settings.check_spacing);
        assert_eq!(settings.output, "../test results");
    }
    for field in [
        "check_spacing = 1",
        "check_spacing = 'false'",
        "check_spacing = true\ncheck_spacing = false",
        "check_spacings = true",
        "seconds = 0",
        "seconds = 600",
        "seconds = 20",
        "seconds = 10.0",
        "output = ' '",
        "output = false",
    ] {
        assert!(read(&format!("[short_storm]\n{field}")).is_err(), "{field}");
    }
    fs::write(
        &file,
        format!("{HILL}\n[short_storm]\ncheck_spacing = true"),
    )
    .unwrap();
    assert!(Hillslope::read(&file).is_err());
}

#[test]
fn exchange_requires_two_finite_coefficients_and_has_no_process_switch() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("control");
    let text = WS
        .split("[inputs.channel_sediment]")
        .next()
        .unwrap()
        .to_owned()
        + "[[inputs.hillslopes_block]]"
        + WS.split_once("[[inputs.hillslopes_block]]").unwrap().1;
    let read = |params: &str| {
        fs::write(&path, format!("{text}\n{params}")).unwrap();
        Watershed::read(&path).map(|r| r.inputs.channel_sediment.unwrap_or_default())
    };
    let defaults = read("").unwrap();
    assert_eq!((defaults.settling, defaults.release_share), (1., 1.));
    let parse = |s: &str| read(&format!("[inputs.channel_sediment]\n{s}"));
    for share in [0., f64::MIN_POSITIVE, 1_f64.next_down(), 1.] {
        let p = parse(&format!(
            "settling_factor=0\nremobilization_share={share:e}"
        ))
        .unwrap();
        assert_eq!((p.settling, p.release_share), (0., share));
    }
    for share in ["-1e-20", "1.0000000000000002", "inf", "nan"] {
        assert!(
            parse(&format!(
                "settling_factor=1.0\nremobilization_share={share}"
            ))
            .is_err()
        );
    }
    for key in [
        "",
        "enabled=true",
        "settling_factor=-1",
        "settling_factor=nan",
        "settling_factor=inf",
        "settling_factor=1\nsettling_factor=2",
    ] {
        assert!(parse(&format!("remobilization_share=1.0\n{key}")).is_err());
    }
}

#[test]
fn connected_storm_reports_are_optional_and_do_not_change_routing() {
    let tmp = tempfile::tempdir().unwrap();
    let dir = tmp.path();
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    for name in ["run-files", "delicate-game"] {
        let src = root.join("examples").join(name);
        let dest = dir.join("examples").join(name);
        fs::create_dir_all(&dest).unwrap();
        for item in fs::read_dir(src).unwrap() {
            let entry = item.unwrap();
            if entry.file_type().unwrap().is_file() {
                fs::copy(entry.path(), dest.join(entry.file_name())).unwrap();
            }
        }
    }
    let ch = dir.join("tests/fixtures/channel-runon");
    fs::create_dir_all(&ch).unwrap();
    for name in ["channel.man", "channel.sol"] {
        fs::copy(
            root.join("tests/fixtures/channel-runon").join(name),
            ch.join(name),
        )
        .unwrap();
    }
    let base = dir.join("examples/run-files");
    let hill = "examples/run-files/p1.run.toml";
    let ws = "examples/run-files/pw0.run.toml";
    let out = "examples/run-files/output";
    success(dir, &["hillslopes", out, hill]);
    success(dir, &["watershed", ws, out]);
    let first = dir.join(out);
    let budget = fs::read_to_string(first.join("sediment_budget.csv")).unwrap();
    assert_eq!(budget.lines().count(), 366);
    let row: Vec<f64> = budget
        .lines()
        .nth(1)
        .unwrap()
        .split(',')
        .map(|s| s.parse().unwrap())
        .collect();
    assert!(row[2] > 0. && row[4] > 0. && row[6] > 0. && row[12] > 0.);
    for name in [
        "wepp_ui.txt",
        "channel_sediment.txt",
        "gwcoeff.txt",
        "frost.txt",
        "snow.txt",
        "tc.txt",
    ] {
        fs::write(base.join(name), "invalid").unwrap();
    }
    let quiet = WS.split("[outputs.channel_sediment]").next().unwrap();
    let quiet = quiet
        .split("[inputs.channel_sediment]")
        .next()
        .unwrap()
        .to_owned()
        + "[[inputs.hillslopes_block]]"
        + quiet.split_once("[[inputs.hillslopes_block]]").unwrap().1;
    // Diagnostic preferences have no effect on the standard watershed command.
    fs::write(
        dir.join(ws),
        format!("{quiet}\n[short_storm]\nseconds = 5\ncheck_spacing = true\noutput = 'extra'"),
    )
    .unwrap();
    success(dir, &["watershed", ws, "quiet"]);
    assert!(!base.join("extra").exists());
    for entry in fs::read_dir(dir.join("quiet/interchange")).unwrap() {
        let file = entry.unwrap();
        assert!(
            fs::read(file.path()).unwrap()
                == fs::read(first.join("interchange").join(file.file_name())).unwrap()
        );
    }
    assert_eq!(fs::read_dir(dir.join("quiet")).unwrap().count(), 1);
    for (key, name) in [
        ("budget", "sediment_budget.csv"),
        ("steps", "sediment_steps.csv"),
        ("storage", "bed_storage.csv"),
    ] {
        fs::write(
            dir.join(ws),
            format!("{quiet}\n[outputs.channel_sediment]\n{key}='custom.csv'"),
        )
        .unwrap();
        success(dir, &["watershed", ws, key]);
        assert_eq!(fs::read_dir(dir.join(key)).unwrap().count(), 2);
        assert!(
            fs::read(dir.join(key).join("custom.csv")).unwrap()
                == fs::read(first.join(name)).unwrap()
        );
    }
    fs::create_dir(dir.join("existing")).unwrap();
    fs::write(dir.join("existing/custom.csv"), "prior").unwrap();
    assert!(!invoke(dir, &["watershed", ws, "existing"]).status.success());
    assert_eq!(
        fs::read_to_string(dir.join("existing/custom.csv")).unwrap(),
        "prior"
    );
    assert!(!dir.join("existing/interchange").exists());
    // Exercise the user guide's input and output fragments as written.
    let guide = include_str!("../docs/usersum/channel-parameterization.md");
    let tables = guide
        .split("```toml\n")
        .skip(1)
        .map(|part| part.split_once("```").unwrap().0)
        .collect::<Vec<_>>()
        .join("\n");
    let mobile = format!(
        "{WS}\n[inputs.r3_response]\nloose_critical_ratio=0.0\nonset_ratio=0.25\npickup_limit_ratio=4.0\nsettling_exponent=4.0"
    );
    for (name, deck) in [
        ("neutral", format!("{quiet}\n{tables}")),
        ("mobile", mobile),
    ] {
        fs::write(dir.join(ws), deck).unwrap();
        success(dir, &["watershed", ws, name]);
        let ledger = fs::read(dir.join(name).join("bed_storage.csv")).unwrap();
        assert_eq!(
            ledger == fs::read(first.join("bed_storage.csv")).unwrap(),
            name == "neutral"
        );
    }
    fs::write(
        dir.join(ws),
        format!("{quiet}\n[inputs.r3_response]\nonset_ratio=0.5"),
    )
    .unwrap();
    let result = invoke(
        dir,
        &["watershed", ws, "daily-response", "--sediment", "daily"],
    );
    assert!(!result.status.success());
    assert!(String::from_utf8_lossy(&result.stderr).contains("r3_response"));
    let channel = base.join("pw0.chn");
    let original = fs::read_to_string(&channel).unwrap();
    fs::write(&channel, original.replace(" 19.0 ", " 0.0 ")).unwrap();
    fs::write(
        dir.join(ws),
        format!("{WS}\n[inputs.r3_response]\nsettling_exponent=2.0"),
    )
    .unwrap();
    let result = invoke(dir, &["watershed", ws, "zero-critical"]);
    assert!(!result.status.success());
    assert!(String::from_utf8_lossy(&result.stderr).contains("positive finite onset in channel 1"));
    fs::write(&channel, original).unwrap();
    fs::write(dir.join(hill), HILL.replace("hourly", "daily")).unwrap();
    success(dir, &["hillslopes", "daily", hill]);
    assert_eq!(
        &fs::read(dir.join("daily/H1.hbp")).unwrap()[10..12],
        &[0, 0]
    );
    fs::write(
        dir.join(ws),
        WS.replace("output/H1.hbp", "../../daily/H1.hbp"),
    )
    .unwrap();
    let result = invoke(dir, &["watershed", ws, "unsupported"]);
    assert!(!result.status.success());
    assert!(String::from_utf8_lossy(&result.stderr).contains("require interval sediment"));
    fs::write(dir.join(hill), HILL.split("[outputs]").next().unwrap()).unwrap();
    success(dir, &["hillslopes", "no-pass", hill]);
    assert!(!dir.join("no-pass/H1.hbp").exists());
}

#[test]
fn cropland_height_is_checked_at_input_precision_before_simulation() {
    let tmp = tempfile::tempdir().unwrap();
    let file = tmp.path().join("crop.man");
    let control = include_str!("../examples/delicate-game/p1.man");
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    for (value, valid) in [
        ("-1", false),
        ("-1e-45", false),
        ("0", false),
        ("1e-50", false),
        ("1e-45", true),
        ("1", true),
        ("1e40", false),
    ] {
        fs::write(
            &file,
            control.replacen("0.42000 0.30000", &format!("0.42000 {value}"), 1),
        )
        .unwrap();
        let result = invoke(
            root,
            &[
                "inputs",
                "examples/delicate-game/p1.slp",
                "examples/run-files/p1.cli",
                "examples/delicate-game/p1.sol",
                file.to_str().unwrap(),
            ],
        );
        assert_eq!(
            result.status.success(),
            valid,
            "{value}: {}",
            String::from_utf8_lossy(&result.stderr)
        );
        if !valid {
            let message = String::from_utf8_lossy(&result.stderr);
            assert!(
                message.contains("maximum height") && message.contains("Tah_2823"),
                "{message}"
            );
        }
    }
}

//! Exercise the shipped contracts through the public CLI from an unrelated cwd.
use std::{
    fs,
    path::Path,
    process::{Command, Output},
};
use wepp_forest_rs::runfile::{Hillslope, HourlyTemperature, Watershed};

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
fn hourly_temperature_is_shared_by_both_roles_and_has_one_source() {
    use HourlyTemperature::*;
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("control");
    for (setting, expected) in [
        ("", Some(Smoothed)),
        ("hourly_temperature='smoothed'", Some(Smoothed)),
        ("hourly_temperature='legacy_hrtmp'", Some(LegacyHrtmp)),
        ("hourly_temperature='legacy'", None),
        ("hourly_temperature=true", None),
        (
            "hourly_temperature='smoothed'\nhourly_temperature='legacy_hrtmp'",
            None,
        ),
        ("[inputs.climate]\nhourly_temperature='legacy_hrtmp'", None),
    ] {
        for (base, hill) in [(HILL, true), (WS, false)] {
            fs::write(
                &path,
                base.replace("[inputs]", &format!("[inputs]\n{setting}")),
            )
            .unwrap();
            let got = if hill {
                Hillslope::read(&path)
                    .ok()
                    .map(|r| r.inputs.hourly_temperature.unwrap_or_default())
            } else {
                Watershed::read(&path)
                    .ok()
                    .map(|r| r.inputs.hourly_temperature.unwrap_or_default())
            };
            assert_eq!(got, expected, "{setting}");
        }
    }
    let sample = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/run-files");
    assert!(
        !invoke(
            &sample,
            &["run", "p1.run.toml", "--hourly-temperature", "legacy_hrtmp"]
        )
        .status
        .success()
    );
}

#[test]
fn distributed_hydrology_is_an_hourly_rainfed_run_file_choice() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("hill.toml");
    let read = |text: &str| {
        fs::write(&path, text).unwrap();
        Hillslope::read(&path)
    };
    assert!(read(HILL).unwrap().distributed_hydrology);
    let standard = format!("distributed_hydrology = false\n{HILL}");
    assert!(!read(&standard).unwrap().distributed_hydrology);
    assert!(read(HILL).unwrap().rock_fragment_porosity());
    assert!(!read(&standard).unwrap().rock_fragment_porosity());
    for setting in [true, false] {
        for base in [HILL, &standard] {
            let text = format!("rock_fragment_porosity = {setting}\n{base}");
            assert_eq!(read(&text).unwrap().rock_fragment_porosity(), setting);
        }
    }
    assert!(read(&standard.replace("hourly", "daily")).is_ok());
    assert!(read(&HILL.replace("hourly", "daily")).is_err());
    let trial = format!("distributed_hydrology = true\n{HILL}");
    assert!(read(&trial).unwrap().distributed_hydrology);
    for invalid in [
        format!("subsurface_solver='other'\n{HILL}"),
        format!("subsurface_solver='d6'\nsubsurface_solver='d6'\n{HILL}"),
        format!("rock_fragment_porosity='true'\n{HILL}"),
        format!("rock_fragment_porosity=true\nrock_fragment_porosity=true\n{HILL}"),
        format!("drainage = 'd6'\n{HILL}"),
        format!("drainage = 'legacy'\n{trial}"),
        format!("distributed_hydrology = 1\n{HILL}"),
        format!("distributed_hydrology = true\n{trial}"),
        format!("distributed_hydrology = 'true'\n{HILL}"),
        trial.replace("hourly", "daily"),
        format!("{trial}\n[inputs.irrigation]\nsystem='sprinkler'\nfixed='a.irr'"),
    ] {
        assert!(read(&invalid).is_err(), "{invalid}");
    }
    let sample = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/run-files");
    let plain = invoke(&sample, &["run", "p1.run.toml"]);
    assert!(plain.status.success());
    assert!(
        !invoke(
            &sample,
            &["run", "p1.run.toml", "--hp-phase-temperature-offset-c", "1"]
        )
        .status
        .success()
    );
    for flag in ["--rock-fragment-porosity", "--subsurface-solver"] {
        assert!(
            !invoke(&sample, &["run", "p1.run.toml", flag, "invalid"])
                .status
                .success()
        );
    }
    let inherited = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(&sample)
        .env("WEPP_DISTRIBUTED", "0")
        .env("WEPP_ROCK_FRAGMENT_POROSITY", "false")
        .env("WEPP_SUBSURFACE_SOLVER", "hsb_semi_implicit")
        .env("WEPP_SNOWPACK_MODEL", "legacy_forest")
        .env("WEPP_COMPACTION_RATE_MULTIPLIER", "-1")
        .env("WEPP_HOURLY_TEMPERATURE", "legacy_hrtmp")
        .env("WEPP_PRECIPITATION_PHASE", "legacy_rst")
        .env("WEPP_HP_PHASE_TEMPERATURE_OFFSET_C", "2.5")
        .args(["run", "p1.run.toml"])
        .output()
        .unwrap();
    assert!(inherited.status.success());
    assert!(plain.stdout == inherited.stdout && plain.stderr == inherited.stderr);
    assert!(
        !invoke(&sample, &["run", "p1.run.toml", "--distributed"])
            .status
            .success()
    );
}

#[test]
fn omitted_hydrology_and_snow_replay_explicit_d6_and_hourly_pack() {
    let temp = tempfile::tempdir().unwrap();
    let dir = temp.path();
    let example = Path::new(env!("CARGO_MANIFEST_DIR")).join("examples/delicate-game");
    for name in ["p1.man", "p1.slp", "p1.sol", "p1.cli", "pmetpara.txt"] {
        fs::copy(example.join(name), dir.join(name)).unwrap();
    }
    let legacy = fs::read_to_string(example.join("p1.run.toml")).unwrap();
    let base = legacy
        .split("[inputs.snow]")
        .next()
        .unwrap()
        .replace("distributed_hydrology = false\n", "");
    let run = |text: &str| {
        fs::write(dir.join("hill.toml"), text).unwrap();
        let r = invoke(dir, &["run", "hill.toml", "--trace", "1", "1"]);
        assert!(r.status.success(), "{}", String::from_utf8_lossy(&r.stderr));
        (r.stdout, r.stderr)
    };
    let omitted = run(&base);
    assert_eq!(
        run(&format!(
            "subsurface_solver='d6'\nrock_fragment_porosity=true\n{base}"
        )),
        omitted
    );
    let trace = String::from_utf8_lossy(&omitted.1);
    assert!(trace.contains("drainage=d6") && trace.contains("single_layer_hour=1 "));
    let hp = format!("{base}[inputs.snow]\nprecipitation_phase='harder_pomeroy_hourly'\n");
    assert_eq!(run(&hp), omitted);
    let both = format!(
        "distributed_hydrology=true\n{hp}snowpack_model='single_layer_hourly'\nhp_phase_temperature_offset_c=0.0\ncompaction_rate_multiplier=1.0\nalbedo=0.50\nnewsnw=100"
    );
    assert_eq!(run(&both), omitted);
    assert_ne!(run(&legacy).0, omitted.0);
}

#[test]
fn snow_phase_and_parameter_aliases_are_shared_by_both_roles() {
    use wepp_forest_rs::runfile::PrecipitationPhase::{HarderPomeroyHourly, LegacyRst};
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("control.toml");
    let hill = HILL.split("[inputs.snow]").next().unwrap();
    let long = "rain_snow_threshold_c=-1.5\nfresh_snow_density_kg_m3=120\nsettling_density_threshold_kg_m3=275";
    let candidate = "precipitation_phase='harder_pomeroy_hourly'";
    let legacy = "precipitation_phase='legacy_rst'";
    let offset = "hp_phase_temperature_offset_c";
    for (table, expected) in [
        (
            format!("{candidate}\n{offset}=1.5"),
            Some(HarderPomeroyHourly),
        ),
        (format!("{legacy}\n{offset}=1.5"), Some(LegacyRst)),
        (format!("{candidate}\n{offset}=nan"), None),
        (format!("{candidate}\n{offset}=-inf"), None),
        (format!("{candidate}\n{offset}=1.5\n{offset}=1.5"), None),
        (format!("{candidate}\n{offset}='1.5'"), None),
        (
            format!("{candidate}\nhp_phase_temperature_offset=1.5"),
            None,
        ),
        (long.to_owned(), None),
        (format!("{legacy}\n{long}"), Some(LegacyRst)),
        (legacy.to_owned(), Some(LegacyRst)),
        (candidate.to_owned(), Some(HarderPomeroyHourly)),
        (format!("{long}\n{candidate}"), None),
        (format!("{legacy}\n{long}\nrst=-1.5"), None),
        (format!("{legacy}\n{long}\nnewsnw=120"), None),
        (format!("{legacy}\n{long}\nssd=275"), None),
        (format!("{candidate}\n{candidate}"), None),
        (format!("{candidate}\nrst=-1.5"), Some(HarderPomeroyHourly)),
        (format!("{candidate}\nphase='legacy_rst'"), None),
        (format!("{legacy}\n{}", long.replace("120", "0")), None),
        ("precipitation_phase='harder_pomeroy'".to_owned(), None),
        ("precipitation_phase=true".to_owned(), None),
    ] {
        fs::write(&path, format!("{hill}\n[inputs.snow]\n{table}\n")).unwrap();
        let expected = expected.map(|rule| (rule, if table.contains(offset) { 1.5 } else { 0. }));
        let h = Hillslope::read(&path).ok().map(|r| {
            let snow = r.inputs.snow.unwrap();
            (snow.precipitation_phase, snow.hp_phase_temperature_offset_c)
        });
        assert_eq!(h, expected, "{table}");
        fs::write(&path, format!("{WS}\n[inputs.snow]\n{table}\n")).unwrap();
        let w = Watershed::read(&path).ok().map(|r| {
            let snow = r.inputs.snow.unwrap();
            (snow.precipitation_phase, snow.hp_phase_temperature_offset_c)
        });
        assert_eq!(w, expected, "{table}");
    }
    fs::write(&path, format!("{hill}\n[snow]\n{candidate}\n")).unwrap();
    assert!(Hillslope::read(&path).is_err());
    fs::write(&path, format!("{WS}\n[snow]\n{candidate}\n")).unwrap();
    assert!(Watershed::read(&path).is_err());
}

#[test]
fn both_roles_accept_only_unit_interval_snow_albedo() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("control");
    for (value, valid) in [
        ("0", true),
        ("0.50", true),
        ("1.0", true),
        ("-0.00001", false),
        ("1.00001", false),
        ("nan", false),
        ("inf", false),
        ("true", false),
        ("'0.6'", false),
    ] {
        fs::write(
            &path,
            HILL.replace("[inputs.snow]", &format!("[inputs.snow]\nalbedo = {value}")),
        )
        .unwrap();
        assert_eq!(Hillslope::read(&path).is_ok(), valid, "{value}");
        fs::write(&path, format!("{WS}\n[inputs.snow]\nalbedo={value}\n")).unwrap();
        assert_eq!(Watershed::read(&path).is_ok(), valid, "{value}");
    }
}

#[test]
fn reject_legacy_wrong_role_typos_and_invalid_ids() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("control");
    for text in [
        WS.to_string(),
        include_str!("../examples/delicate-game/p1.run").to_string(),
        HILL.replace("-v1", "-v3"),
        HILL.replace("metric", "english"),
        HILL.replace("hourly", "annual"),
        HILL.replace("years = 1", "years = 0"),
        HILL.replace("hillslope_id = 1", "hillslope_id = 0"),
        HILL.replace("H1.hbp", "H2.hbp"),
        HILL.replace("fresh_snow_density_kg_m3 =", "fresh_snow_density ="),
        format!("{HILL}csv_view='other'"),
        format!("{HILL}pass_layout='other'"),
        format!("{HILL}csv_view='daily'\ncsv_view='daily'"),
        format!("{HILL}[short_storm]\ncheck_spacing=true"),
        format!("{HILL}[water_quality]\nlayers='a.csv'"),
        format!("{HILL}[water_quality]\nconfig=' '"),
        format!("{HILL}[water_quality]\nconfig='a.wq'\nlayers='a.wq.csv'"),
        format!("{HILL}[water_quality]\nconfig='a.wq'\nbudget='b'\ncarbon='b'"),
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
        format!("{WS}\n[routing]\nsource_sampling='mean'"),
        format!("{WS}\n[routing]\nsediment_mode='off'"),
        format!("{WS}\n[routing]\ntrace_hillslope_sediment=1"),
        format!("{WS}\n[routing]\nhillslope_event_threshold_kg=-1"),
        format!("{WS}\n[routing]\nhillslope_event_threshold_kg=nan"),
        format!("{WS}\n[routing]\nhillslope_event_threshold_kg=inf"),
        format!("{WS}\n[outputs.trace]\nmc4=1"),
        format!("{WS}\n[outputs.trace]\nunknown=true"),
        format!(
            "{}\n[routing]\nsediment_mode='hourly'",
            WS.replace("[inputs]", "[inputs]\npass_layout='forest_sources'")
        ),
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
    for args in [
        vec!["run", hill, "--output", "daily"],
        vec!["run", hill, "--precipitation-phase", "legacy_rst"],
        vec!["watershed", ws, out, "--precipitation-phase", "legacy_rst"],
        vec!["run", hill, "--parquet", out, "1"],
        vec!["write-pass", hill, "1"],
        vec!["hillslopes", out, "1", hill],
        vec!["hillslopes", out, "--write-pass", hill],
        vec!["hillslopes", "--forest-sources", hill],
        vec!["pass-boundary", ws, "--forest-sources"],
        vec!["hillslopes", out, hill, "--pass-memory-mib", "1024"],
        vec!["watershed", ws, out, "--pass-memory-mib", "511"],
        vec![
            "watershed",
            ws,
            out,
            "--pass-read-ahead",
            "--pass-read-ahead",
        ],
        vec!["hillslopes", out, hill, "--pass-read-ahead"],
    ] {
        assert!(!invoke(dir, &args).status.success(), "{args:?}");
    }
    assert!(!dir.join(out).exists() && !dir.join("--forest-sources").exists());
    success(dir, &["hillslopes", out, hill]);
    assert!(
        !invoke(dir, &["watershed", ws, "--parquet"])
            .status
            .success()
    );
    assert!(!dir.join("--parquet").exists());
    let poisoned = Command::new(env!("CARGO_BIN_EXE_wepp-forest-rs"))
        .current_dir(dir)
        .args([
            "watershed",
            ws,
            out,
            "--pass-memory-mib",
            "512",
            "--threads",
            "1",
        ])
        .env("WEPP_PASS_READ_AHEAD", "1")
        .env("WEPP_MC_TRACE", "1")
        .env("WEPP_CHANNEL_SEDIMENT_TRACE", "1")
        .env("WEPP_CHANNEL_RECESSION_TRACE", "1")
        .env("WEPP_CHANNEL_FROST_TRACE", "1")
        .env("TMPDIR", dir.join("missing"))
        .output()
        .unwrap();
    assert!(
        poisoned.status.success(),
        "{}",
        String::from_utf8_lossy(&poisoned.stderr)
    );
    assert!(!String::from_utf8_lossy(&poisoned.stderr).contains("MC qref="));
    fs::write(
        dir.join(ws),
        WS.replace("[inputs]", "[inputs]\npass_layout='forest_sources'"),
    )
    .unwrap();
    let mismatch = invoke(dir, &["pass-boundary", ws]);
    assert!(!mismatch.status.success());
    assert!(String::from_utf8_lossy(&mismatch.stderr).contains("inputs.pass_layout"));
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
    fs::write(dir.join(ws), format!("{quiet}\n[outputs.trace]\nmc4=true")).unwrap();
    let traced = invoke(dir, &["watershed", ws, "quiet", "--threads", "8"]);
    assert!(traced.status.success());
    assert!(String::from_utf8_lossy(&traced.stderr).contains("MC qref="));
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
        format!("{quiet}\n[inputs.r3_response]\nonset_ratio=0.5\n[routing]\nsediment_mode='daily'"),
    )
    .unwrap();
    let result = invoke(dir, &["watershed", ws, "daily-response"]);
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
    fs::write(
        dir.join(hill),
        format!(
            "distributed_hydrology = false\n{}",
            HILL.replace("hourly", "daily")
        ),
    )
    .unwrap();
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
fn pollutant_panel_owns_concentrations_and_unique_ids() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("p1.run.toml");
    let panel = tmp.path().join("p.toml");
    let example = include_str!("../examples/run-files/pollutants.toml");
    fs::write(
        &path,
        HILL.replace("[inputs]", "[inputs]\npollutants='p.toml'"),
    )
    .unwrap();
    assert!(Hillslope::read(&path).is_err());
    for invalid in [
        example.replace("NO3_N", "TP"),
        example.replace("NO3_N", " "),
        example.replace("-v1", "-v2"),
        example.replace("0.003", "-0.001"),
        example.replace("0.004", "nan"),
        example.replace("0.005", "inf"),
        example.replace("sediment_mg_kg", "other"),
        "schema='wepp-forest-pollutants-v1'\nconstituent=[]".to_owned(),
    ] {
        fs::write(&panel, invalid).unwrap();
        assert!(Hillslope::read(&path).is_err());
    }
    fs::write(&panel, example).unwrap();
    let parsed = Hillslope::read(&path).unwrap().panel;
    assert_eq!(parsed[0].id, "NO3_N");
    assert_eq!(parsed[0].sediment_fraction(), 0.);
    assert_eq!(parsed[1].loads(1000., 500., 200.), [0.003, 0.002, 0.001]);
    assert_eq!(parsed[1].sediment_fraction(), 0.001);
    let mut other = parsed.clone();
    other[0].surface_mg_l = 2.;
    assert!(wepp_forest_rs::runfile::same_panel(&parsed, &other));
    other[0].name = "different basis".into();
    assert!(!wepp_forest_rs::runfile::same_panel(&parsed, &other));
    fs::write(
        &path,
        WS.replace("[inputs]", "[inputs]\npollutants='p.toml'"),
    )
    .unwrap();
    assert!(Watershed::read(&path).is_err());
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

#[test]
fn batch_flags_are_bounded_and_advertised() {
    let root = tempfile::tempdir().unwrap();
    let dir = root.path();
    let result = invoke(dir, &["capabilities", "--json"]);
    let caps: serde_json::Value = serde_json::from_slice(&result.stdout).unwrap();
    assert_eq!(
        caps["snow_precipitation_phases"],
        serde_json::json!(["legacy_rst", "harder_pomeroy_hourly"])
    );
    assert_eq!(caps["default_distributed_hydrology"], true);
    assert_eq!(caps["default_subsurface_solver"], "d6");
    assert_eq!(
        caps["subsurface_solvers"],
        serde_json::json!(["d6", "hsb_semi_implicit"])
    );
    assert_eq!(caps["rock_fragment_porosity_supported"], true);
    assert_eq!(
        caps["rock_fragment_porosity_defaults"],
        serde_json::json!({"distributed":true,"standard":false})
    );
    assert_eq!(caps["default_snowpack_model"], "single_layer_hourly");
    assert_eq!(
        caps["default_snow_precipitation_phase"],
        "harder_pomeroy_hourly"
    );
    assert_eq!(
        caps["harder_pomeroy_hourly_requires"],
        "single_layer_hourly"
    );
    assert_eq!(
        caps["snowpack_models"],
        serde_json::json!(["legacy_forest", "single_layer_hourly"])
    );
    assert_eq!(caps["default_hourly_temperature"], "smoothed");
    assert_eq!(
        caps["hourly_temperature_methods"],
        serde_json::json!(["smoothed", "legacy_hrtmp"])
    );
    assert_eq!(caps["climate_parquet_version"], 2);
    assert_eq!(caps["soil_yaml_schema"], "wepp-forest-soil-v1");
    assert_eq!(
        caps["soil_yaml_schemas"],
        serde_json::json!(["wepp-forest-soil-v1", "wepp-forest-soil-v2"])
    );
    assert_eq!(caps["soil_export_format"], "7778");
    assert_eq!(caps["climate_parquet_versions"], serde_json::json!([2, 3]));
    assert_eq!(
        caps["climate_hourly_air"],
        serde_json::json!(["bounded_smooth_v1"])
    );
    assert_eq!(
        caps["climate_hourly_humidity"],
        serde_json::json!(["melodist_h4_v1", "linear_vpd_v1"])
    );
    assert_eq!(caps["default_hbp_profile"], "interval_recharge");
    assert_eq!(
        caps["recharge_schemas"]["watershed"],
        "wepp-forest-watershed-runfile-v3"
    );
    assert_eq!(caps["hillslopes_threads_max"], 16);
    assert_eq!(caps["hillslopes_attempt_all"], true);
    assert_eq!(caps["hillslopes_progress"], "jsonl-v1");
    assert_eq!(caps["totalwatsed3_inline"], true);
    assert_eq!(caps["totalwatsed3_standalone"], true);
    assert_eq!(caps["hillslope_watbal_aggregation"], "mofe-water-v2");
    for flags in [
        "--totalwatsed3",
        "--threads",
        "--threads -1",
        "--threads 0",
        "--threads 17",
        "--threads +2",
        "--threads 2.0",
        "--threads abc",
        "--threads 1 --threads 2",
        "--progress-json --progress-json",
        "--threads 3 4",
        "--threads 2 --write-pass",
    ] {
        let mut args = vec!["hillslopes", "out", "missing"];
        args.extend(flags.split_whitespace());
        let result = invoke(dir, &args);
        assert!(!result.status.success(), "{flags}");
        assert!(!dir.join("out").exists());
        assert!(result.stdout.is_empty());
    }
}

#[test]
fn snowpack_selection_and_density_precision_are_owned_by_the_reader() {
    use wepp_forest_rs::runfile::{PrecipitationPhase::*, SnowpackModel::*};
    let temp = tempfile::tempdir().unwrap();
    let path = temp.path().join("snow.toml");
    let hill = HILL.split("[inputs.snow]").next().unwrap();
    for (body, expected) in [
        (
            "precipitation_phase='harder_pomeroy_hourly'",
            Some((SingleLayerHourly, HarderPomeroyHourly, 1.)),
        ),
        (
            "precipitation_phase='legacy_rst'",
            Some((LegacyForest, LegacyRst, 1.)),
        ),
        ("", Some((SingleLayerHourly, HarderPomeroyHourly, 1.))),
        ("snowpack_model='legacy_forest'", None),
        (
            "precipitation_phase='harder_pomeroy_hourly'\nsnowpack_model='legacy_forest'",
            None,
        ),
        (
            "precipitation_phase='legacy_rst'\nsnowpack_model='legacy_forest'",
            Some((LegacyForest, LegacyRst, 1.)),
        ),
        (
            "precipitation_phase='legacy_rst'\nsnowpack_model='single_layer_hourly'",
            Some((SingleLayerHourly, LegacyRst, 1.)),
        ),
        (
            "snowpack_model='single_layer_hourly'",
            Some((SingleLayerHourly, HarderPomeroyHourly, 1.)),
        ),
        (
            "snowpack_model='single_layer_hourly'\nnewsnw=522.0\ncompaction_rate_multiplier=0.4",
            Some((SingleLayerHourly, HarderPomeroyHourly, 0.4)),
        ),
        (
            "snowpack_model='single_layer_hourly'\nrain_snow_threshold_c=-1.5",
            Some((SingleLayerHourly, HarderPomeroyHourly, 1.)),
        ),
        (
            "snowpack_model='single_layer_hourly'\nfresh_snow_density_kg_m3=100\nprecipitation_phase='harder_pomeroy_hourly'",
            Some((SingleLayerHourly, HarderPomeroyHourly, 1.)),
        ),
        ("precipitation_phase='legacy_rst'\nnewsnw=100", None),
        (
            "precipitation_phase='legacy_rst'\ncompaction_rate_multiplier=1",
            None,
        ),
        ("snowpack_model='hourly'", None),
        ("snowpack_model='single_layer_hourly'\nssd=250", None),
        (
            "snowpack_model='single_layer_hourly'\nsettling_density_threshold_kg_m3=250",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\nnewsnw=522.000001",
            None,
        ),
        ("snowpack_model='single_layer_hourly'\nnewsnw=0", None),
        ("snowpack_model='single_layer_hourly'\nnewsnw=nan", None),
        (
            "snowpack_model='single_layer_hourly'\nnewsnw=80\nfresh_snow_density_kg_m3=80",
            None,
        ),
        ("snowpack_model='single_layer_hourly'\nrst=inf", None),
        (
            "snowpack_model='single_layer_hourly'\ncompaction_rate_multiplier=0",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\ncompaction_rate_multiplier=-0.1",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\ncompaction_rate_multiplier=inf",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\ncompaction_rate_multiplier=nan",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\ncompaction_rate_multiplier=1\ncompaction_rate_multiplier=1",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\nsnowpack_model='single_layer_hourly'",
            None,
        ),
        (
            "snowpack_model='single_layer_hourly'\nalbedo_model='age_dependent'",
            None,
        ),
    ] {
        let read = |s: wepp_forest_rs::runfile::Snow| {
            (
                s.snowpack_model,
                s.precipitation_phase,
                s.compaction_rate_multiplier,
            )
        };
        fs::write(&path, format!("{hill}\n[inputs.snow]\n{body}")).unwrap();
        assert_eq!(
            Hillslope::read(&path)
                .ok()
                .map(|h| read(h.inputs.snow.unwrap())),
            expected,
            "{body}"
        );
        fs::write(&path, format!("{WS}\n[inputs.snow]\n{body}")).unwrap();
        assert_eq!(
            Watershed::read(&path)
                .ok()
                .map(|w| read(w.inputs.snow.unwrap())),
            expected,
            "{body}"
        );
    }
    for (value, valid) in [("1e-40", true), ("1e-310", false)] {
        fs::write(
            &path,
            format!("distributed_hydrology=false\n{hill}\n[inputs.snow]\nnewsnw={value}"),
        )
        .unwrap();
        assert!(Hillslope::read(&path).is_err());
        fs::write(&path, format!("{WS}\n[inputs.snow]\nnewsnw={value}")).unwrap();
        assert!(Watershed::read(&path).is_err());
        fs::write(&path,format!("distributed_hydrology=true\n{hill}\n[inputs.snow]\nsnowpack_model='single_layer_hourly'\nnewsnw={value}")).unwrap();
        assert_eq!(Hillslope::read(&path).is_ok(), valid);
    }
}

#[test]
fn soil_export_takes_only_the_document() {
    let tmp = tempfile::tempdir().unwrap();
    let yaml = include_str!("../docs/run-files/v1/cedar.soil.yaml");
    fs::write(tmp.path().join("hill.yaml"), yaml).unwrap();
    let command = ["export-soil", "hill.yaml"];
    let result = invoke(tmp.path(), &command);
    assert!(result.status.success());
    assert_eq!(
        result.stdout,
        wepp_forest_rs::soil_input::export(yaml).unwrap().as_bytes()
    );
    assert!(
        !invoke(tmp.path(), &["export-soil", "hill.yaml", "--ksat", "1"])
            .status
            .success()
    );
    fs::write(tmp.path().join("hill.yaml"), "schema: invalid").unwrap();
    let bad = invoke(tmp.path(), &command);
    assert!(!bad.status.success());
    assert!(bad.stdout.is_empty());
}

#[test]
fn versioned_recharge_defaults_do_not_reinterpret_old_controls() {
    let tmp = tempfile::tempdir().unwrap();
    let path = tmp.path().join("hill.toml");
    let v2 = HILL.replace("runfile-v1", "runfile-v2");
    let explicit = format!("{v2}\npass_layout='interval_recharge'");
    let read = |deck: &str| {
        fs::write(&path, deck).unwrap();
        Hillslope::read(&path)
    };
    assert!(!read(HILL).unwrap().recharge());
    assert!(read(&v2).unwrap().recharge());
    assert!(read(&explicit).unwrap().recharge());
    for invalid in [
        format!("{HILL}\npass_layout='interval_recharge'"),
        format!("{v2}\npass_layout='standard'"),
        format!("{v2}\npass_layout='forest_sources'"),
        format!("{v2}\ntotalwatsed3=true"),
        format!("distributed_hydrology=false\n{v2}"),
        v2.replace("[inputs]", "[inputs]\ngwcoeff='old.txt'"),
        v2.replace("pass = \"H1.hbp\"", ""),
    ] {
        assert!(read(&invalid).is_err(), "{invalid}");
    }
    let v3 = WS.replace("runfile-v1", "runfile-v3");
    fs::write(&path, &v3).unwrap();
    assert!(Watershed::read(&path).unwrap().recharge());
    for invalid in [
        v3.replace("runfile-v3", "runfile-v2"),
        v3.replace("[inputs]", "[inputs]\ngwcoeff='old.txt'"),
        v3.replace("[inputs]", "[inputs]\npass_layout='standard'"),
        format!("{v3}\n[inputs.aquifer]\ninitial_storage_mm=0.0"),
        v3.replace("[inputs]", "[routing]\nsediment_mode='auto'\n[inputs]"),
    ] {
        fs::write(&path, &invalid).unwrap();
        assert!(Watershed::read(&path).is_err(), "{invalid}");
    }
}

#[test]
fn rock_only_has_water_and_snow_but_no_mineral_source() {
    use openwepp_input_contract::parsers::hbp::recharge;
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path();
    for name in ["p4.man", "p4.slp", "p4.cli", "pmetpara.txt"] {
        fs::copy(
            Path::new("diagnostics/hillslopes/disturbed/p4-one-year").join(name),
            path.join(name),
        )
        .unwrap();
    }
    let run = HILL
        .replace("runfile-v1", "runfile-v2")
        .replace("../delicate-game/", "")
        .replace("p1.", "p4.")
        .replace("p4.sol", "rock.yaml");
    fs::write(path.join("rock.yaml"),"schema: wepp-forest-soil-v2\nfrost_and_conductivity_adjustment: true\nofes:\n- source_key: test-rock\n  rock_area_fraction: 1\n  mineral: null\n").unwrap();
    fs::write(path.join("hill.toml"), &run).unwrap();
    let result = invoke(path, &["write-pass", "hill.toml"]);
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    let days = recharge::read(&result.stdout, 1).unwrap();
    assert_eq!(days.len(), 366);
    let mut total = 0.;
    for d in days {
        assert_eq!(
            (d.bottom_drainage_m3, d.lateral_m3, d.tile_m3),
            (0., 0., 0.)
        );
        if let Some(e) = d.event {
            total += e.surface_m3;
            // A fully exposed OFE has only local bypass. Unclocked
            // supply occupies its whole hour even in a dry recession.
            for bins in e.intervals.chunks_exact(6) {
                assert!(bins.iter().all(|b| b[0] == bins[0][0]));
            }
            assert_eq!((e.detachment_kg, e.deposition_kg), (0., 0.));
            assert!(e.sediment_kg.iter().all(|&x| x == 0.));
        }
    }
    assert!(total > 0.);
    let bad = invoke(path, &["export-soil", "rock.yaml"]);
    assert!(!bad.status.success() && bad.stdout.is_empty());
    fs::write(
        path.join("hill.toml"),
        format!("distributed_hydrology = false\n{run}"),
    )
    .unwrap();
    assert!(!invoke(path, &["write-pass", "hill.toml"]).status.success());
}

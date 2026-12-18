// Manual mixed-layout readback. The parser checks the ID, payload and calendar.
use openwepp_input_contract::parsers::hbp::{HbpParseOptions, visit_hbp_days};
use std::{env, fs, path::PathBuf};

fn main() {
    for arg in env::args_os().skip(1) {
        let path = PathBuf::from(arg);
        let id = path.file_stem().unwrap().to_str().unwrap()[1..]
            .parse()
            .unwrap();
        let mut count = 0;
        let pass = visit_hbp_days(
            &fs::read(&path).unwrap(),
            &path,
            HbpParseOptions {
                expected_hillslope_id: Some(id),
            },
            |_| count += 1,
        )
        .unwrap();
        assert!(count > 0);
        println!(
            "{id} {}.{} {} {} {count}",
            pass.schema_major, pass.schema_minor, pass.nofe, pass.nyear
        );
    }
}

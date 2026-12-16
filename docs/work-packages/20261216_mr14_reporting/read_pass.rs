// Dump the actual pass slots before the watershed reader discards common-year padding.
use std::{env, error::Error, fs, path::PathBuf};
use wepp_forest_input_contract::parsers::hbp::{self, HbpLatestEventState as Record};

fn main() -> Result<(), Box<dyn Error>> {
    let path = PathBuf::from(env::args_os().nth(1).ok_or("expected path to H1.hbp")?);
    println!(
        "year,day,kind,surface_m3,lateral_m3,baseflow_m3,seep_m3,det_kg,dep_kg,peak_m3_s,hour_max_m3,interval_max_m3,interval_water_m3,interval_sed_kg"
    );
    use std::io::Write;
    let mut bins = Vec::new();
    writeln!(
        bins,
        "year,day,end_s,duration_s,hour_m3,hour_kg,m3,c1,c2,c3,c4,c5"
    )?;
    let parsed = hbp::visit_hbp_days(
        &fs::read(&path)?,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(1),
        },
        |record| match record {
            Record::NoEvent(e) => println!(
                "{},{},{:?},0,{},{},{},0,0,0,0,0,0,0",
                e.calendar_year,
                e.julian_day,
                e.source_event_kind,
                e.subsurface_flow_volume_m3.unwrap_or_default()
                    + e.tile_drainage_volume_m3.unwrap_or_default(),
                e.baseflow_volume_m3,
                e.deep_seepage_volume_m3,
            ),
            Record::EventPayload(e) => {
                let steps = e.intervals.expect("expected HBP 2.2 intervals");
                for (i, row) in steps.iter().enumerate() {
                    writeln!(
                        bins,
                        "{},{},{},{},{},{},{},{},{},{},{},{}",
                        e.calendar_year,
                        e.julian_day,
                        (i + 1) * 600,
                        e.duration_seconds,
                        e.hourly_runoff_volume_m3[i / 6],
                        e.hourly_sediment_mass_kg[i / 6],
                        row[0],
                        row[1],
                        row[2],
                        row[3],
                        row[4],
                        row[5]
                    )
                    .unwrap();
                }
                println!(
                    "{},{},Event,{},{},{},{},{},{},{},{},{},{},{}",
                    e.calendar_year,
                    e.julian_day,
                    e.runoff_volume_m3,
                    e.subsurface_flow_volume_m3 + e.tile_drainage_volume_m3,
                    e.baseflow_volume_m3,
                    e.deep_seepage_volume_m3,
                    e.total_detachment_kg,
                    e.total_deposition_kg,
                    e.peak_runoff_m3_s,
                    e.hourly_runoff_volume_m3.into_iter().fold(0., f64::max),
                    steps.iter().map(|s| s[0]).fold(0., f64::max),
                    steps.iter().map(|s| s[0]).sum::<f64>(),
                    steps.iter().flat_map(|s| &s[1..]).sum::<f64>(),
                );
            }
        },
    )?;
    assert!(parsed.hourly_surfaces && parsed.schema_minor == 2);
    fs::write(
        env::args_os().nth(2).ok_or("expected interval CSV path")?,
        bins,
    )?;
    Ok(())
}

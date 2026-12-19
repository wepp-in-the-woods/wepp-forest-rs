// Decode the same shard as PyO3. H.pass.parquet uses different detachment dates.
use std::{env, error::Error, fs, path::PathBuf};
use wepp_forest_input_contract::parsers::hbp::{
    self, HbpLatestEventState as Record, HbpNoEventKind,
};

fn main() -> Result<(), Box<dyn Error>> {
    let path = PathBuf::from(env::args_os().nth(1).ok_or("expected H*.hbp")?);
    let id: u32 = env::args().nth(2).ok_or("expected hillslope id")?.parse()?;
    println!(
        "wepp_id,year,julian,event,runvol,sbrunv,drrunv,gwbfv,gwdsv,tdet,tdep,peakro,dur,tcs,sedcon_1,sedcon_2,sedcon_3,sedcon_4,sedcon_5,clot,slot,saot,laot,sdot"
    );
    let result = hbp::visit_hbp_days(
        &fs::read(&path)?,
        &path,
        hbp::HbpParseOptions {
            expected_hillslope_id: Some(id),
        },
        |day| match day {
            Record::EventPayload(e) => {
                let f = e.particle_flow_fraction;
                let c = e.sediment_concentration_kg_m3;
                if let Some(rows) = e.intervals {
                    for k in 0..5 {
                        let kg: f64 = rows.iter().map(|r| r[k + 1]).sum();
                        let expected = c[k] * e.runoff_volume_m3;
                        assert!((kg - expected).abs() <= 8. * f64::from(f32::EPSILON) * kg);
                    }
                }
                assert_eq!(c.len(), 5);
                println!(
                    "{id},{},{},EVENT,{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                    e.calendar_year,
                    e.julian_day,
                    e.runoff_volume_m3,
                    e.subsurface_flow_volume_m3,
                    e.tile_drainage_volume_m3,
                    e.baseflow_volume_m3,
                    e.deep_seepage_volume_m3,
                    e.total_detachment_kg,
                    e.total_deposition_kg,
                    e.peak_runoff_m3_s,
                    e.duration_seconds,
                    e.time_of_concentration_hours,
                    c[0],
                    c[1],
                    c[2],
                    c[3],
                    c[4],
                    f[0],
                    f[1],
                    f[2],
                    f[3],
                    f[4],
                );
            }
            Record::NoEvent(e) => {
                let kind = match e.source_event_kind {
                    HbpNoEventKind::NoEvent => "NO EVENT",
                    HbpNoEventKind::Subevent => "SUBEVENT",
                };
                println!(
                    "{id},{},{},{kind},0,{},{},{},{},0,0,0,0,0,0,0,0,0,0,0,0,0,0,0",
                    e.calendar_year,
                    e.julian_day,
                    e.subsurface_flow_volume_m3.unwrap_or_default(),
                    e.tile_drainage_volume_m3.unwrap_or_default(),
                    e.baseflow_volume_m3,
                    e.deep_seepage_volume_m3,
                );
            }
        },
    )?;
    assert_eq!(result.record_count, result.nyear * 366);
    Ok(())
}

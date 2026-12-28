// Scratch driver. Only the daily hillslope path is linked to this command.
fn main() -> Result<(), Box<dyn std::error::Error>> {
    use std::io::Write;
    let path = std::env::args_os().nth(1).ok_or("missing hillslope TOML")?;
    let deck = wepp_forest_rs::runfile::Hillslope::read(std::path::Path::new(&path))?;
    if deck.water_quality.is_some() {
        return Err("subhourly diagnostics require a deck without water_quality".into());
    }
    // The diagnostic records the standard erosion driver’s accepted intervals.
    if deck.distributed_hydrology {
        return Err("subhourly diagnostics require distributed_hydrology = false".into());
    }
    let mut out = std::io::BufWriter::new(std::fs::File::create_new("hourly.csv")?);
    wepp_forest_rs::continuous::run_output(
        std::path::Path::new(&path),
        None,
        wepp_forest_rs::continuous::Output::Daily,
        &mut out,
    )?;
    out.flush()?;
    Ok(())
}

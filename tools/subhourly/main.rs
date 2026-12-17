// Scratch driver. Only the daily hillslope path is linked to this command.
fn main() -> Result<(), Box<dyn std::error::Error>> {
    use std::io::Write;
    let path = std::env::args_os().nth(1).ok_or("missing hillslope TOML")?;
    let mut out = std::io::BufWriter::new(std::fs::File::create_new("hourly.csv")?);
    wepp_forest_rs::continuous::run(std::path::Path::new(&path), None, &mut out)?;
    out.flush()?;
    Ok(())
}

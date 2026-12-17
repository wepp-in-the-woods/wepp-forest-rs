//! Make matching hourly and five-minute cumulative rainfall inputs for the
//! peak-flow experiment. Both grids sample the same CLIGEN storm reconstruction.
use openwepp_climate_runtime_adapter::{
    SharedClimateDailyForcing, SharedNoBreakpointForcing, build_forest_climate_runtime_request,
    forest_event_shape,
};
use openwepp_input_contract::parsers::climate::{
    ClimateDailyRecord, ParserMode, parse_climate_file,
};
use std::{
    error::Error,
    fs::{self, File},
    io::{BufWriter, Write},
    path::Path,
};

const MINUTES_PER_HOUR: usize = 60;
const STEP_MIN: usize = 5;
const STEP_S: f64 = STEP_MIN as f64 * 60.;
const PER_HOUR: usize = MINUTES_PER_HOUR / STEP_MIN;

// Forest DISAG as called in src/continuous/forcing.rs. Normalize the cumulative
// curve once to remove REAL rounding from the prescribed daily total.
fn curve(d: &SharedNoBreakpointForcing, mm: f64) -> Result<Vec<f64>, Box<dyn Error>> {
    if mm == 0. {
        return Ok(Vec::new());
    }
    let duration = (d.stmdur / 3600.) as f32 * 3600.;
    let shape = forest_event_shape(mm as f32 * 0.001, duration, d.timep as f32, d.ip as f32)?;
    let depths = cumulative(duration, &shape, mm);
    if depths.last() != Some(&mm) {
        return Err(format!("missing storm on {}-{}-{}", d.year, d.mon, d.day).into());
    }
    Ok(depths)
}

fn cumulative(duration: f32, shape: &[(f32, f32)], mm: f64) -> Vec<f64> {
    let steps = (f64::from(duration) / STEP_S).ceil() as usize;
    let mut depths = vec![0.; steps + 1];
    let mut start = 0.;
    for &(end, rate) in shape {
        let stop = f64::from(end.min(duration));
        for (i, depth) in depths.iter_mut().enumerate().skip(1) {
            let overlap = (stop.min(i as f64 * STEP_S) - start).max(0.);
            *depth += overlap * f64::from(rate);
        }
        start = stop;
    }
    let total = depths[steps];
    if !total.is_finite() || total <= 0. {
        return Vec::new();
    }
    for depth in &mut depths {
        *depth = (*depth / total) * mm;
    }
    depths
}

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let [input, output, years] = &args[..] else {
        return Err("expected non-breakpoint CLIGEN input, output directory and years".into());
    };
    let years: i32 = years.to_str().ok_or("invalid year count")?.parse()?;
    let mut source = parse_climate_file(input, ParserMode::Compatibility(Default::default()))?;
    if years < 1 || source.mode.breakpoint_enabled {
        return Err("expected positive years and non-breakpoint climate".into());
    }
    let stop = source
        .metadata
        .ibyear
        .checked_add(years)
        .ok_or("year overflow")?;
    source
        .daily_records
        .retain(|day| matches!(day, ClimateDailyRecord::NoBreakpoint(r) if r.year < stop));
    let forcing = build_forest_climate_runtime_request(&source)?;
    if !matches!(forcing.daily_forcing.last(), Some(SharedClimateDailyForcing::NoBreakpoint(r))
        if (r.year,r.mon,r.day)==(stop-1,12,31))
    {
        return Err("incomplete climate history".into());
    }
    let text = fs::read_to_string(input)?;
    let mut header: Vec<_> = text.lines().take(15).map(String::from).collect();
    header[1] = format!("1 1 {}", forcing.iwind);
    let meta: Vec<_> = header[4].split_whitespace().take(5).collect();
    header[4] = format!("{} {years} derived-from-CLIGEN", meta.join(" "));
    header[13] = "day mon year nbrkpt tmax tmin rad vwind wind tdpt".into();
    header[14] = "                    (C)  (C) (l/d) (m/s) (deg) (C)".into();
    let mut outputs = Vec::new();
    for stride in [1, PER_HOUR] {
        let file = Path::new(output).join(format!("bp{}.cli", stride * STEP_MIN));
        let mut out = BufWriter::new(File::create_new(file)?);
        writeln!(out, "{}", header.join("\n"))?;
        outputs.push((stride, out));
    }
    for (raw, day) in source.daily_records.iter().zip(forcing.daily_forcing) {
        let (ClimateDailyRecord::NoBreakpoint(raw), SharedClimateDailyForcing::NoBreakpoint(d)) =
            (raw, day)
        else {
            unreachable!()
        };
        let depths = curve(&d, raw.prcp)?;
        for (stride, out) in &mut outputs {
            let count = if depths.is_empty() {
                0
            } else {
                1 + (depths.len() - 1).div_ceil(*stride)
            };
            writeln!(
                out,
                "{} {} {} {} {} {} {} {} {} {}",
                d.day, d.mon, d.year, count, d.tmax, d.tmin, d.rad, d.vwind, d.wind, d.tdpt
            )?;
            for i in 0..count {
                let bin = i * *stride;
                let hours = bin as f64 / PER_HOUR as f64;
                writeln!(out, "{hours} {}", depths[bin.min(depths.len() - 1)])?;
            }
        }
    }
    for (_, mut out) in outputs {
        out.flush()?;
    }
    Ok(())
}

#[test]
fn storm_crossing_an_hour_preserves_a_dry_gap_and_total() {
    // Equal intensities for the first five minutes and the final minute.
    let depths = cumulative(3660., &[(300., 1.), (3600., 0.), (3660., 1.)], 6.);
    assert_eq!(depths[0], 0.);
    assert_eq!(&depths[1..=PER_HOUR], &[5.; PER_HOUR]);
    assert_eq!(depths[PER_HOUR + 1], 6.);
    for end in [299., 300., 301.] {
        let d = cumulative(end, &[(end, 1.)], 1.);
        assert_eq!(d.len(), if end > 300. { 3 } else { 2 });
        assert_eq!(d.last(), Some(&1.));
    }
}

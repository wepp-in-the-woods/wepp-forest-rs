#[path = "diagnostic_clock.rs"]
mod diagnostic_clock;
use diagnostic_clock::{MINUTES_PER_HOUR as MIN, SECONDS_PER_MINUTE as SECS};

pub(super) fn diagnose(
    plane: &SlopeOfe,
    soil: &SoilOfe,
    ini: &InitialCroplandData,
    day: &super::Daily,
    flow: &Flow,
    top: f64,
    active: bool,
    base: f64,
    year: i32,
    j: i32,
) -> Result<(), String> {
    let direct = flow.excess.iter().sum::<f64>();
    let water = flow.water.iter().sum::<f64>();
    let ret = flow
        .water
        .iter()
        .zip(flow.excess)
        .map(|(w, d)| w - d)
        .sum::<f64>();
    let p = flow.water.iter().copied().fold(0., f64::max) * 1000.;
    let eligible =
        active && direct > 0. && !day.melt && day.irrigation == 0. && day.contour.is_none();
    let label = if eligible {
        if ret > 0. { "mixed" } else { "direct" }
    } else if direct == 0. {
        "return"
    } else {
        "other"
    };
    let mut record = format!(
        "DAY,{year},{j},{label},{},{},{},{p},{base}",
        water * 1000.,
        direct * 1000.,
        ret * 1000.
    );
    if !eligible {
        eprintln!("{record}");
        return Ok(());
    }
    let series = diagnostic_clock::intervals(
        1,
        &day.rows,
        day.storm_duration,
        &flow.water,
        &flow.excess,
        &flow.rain,
    )?;
    let mut err: f64 = 0.;
    let mut mass_err: f64 = 0.;
    let mut excess_err: f64 = 0.;
    for (h, slot) in series.chunks(MIN).enumerate() {
        let s = slot.iter().map(|x| x.direct + x.returned).sum::<f64>();
        let rain = slot.iter().map(|x| x.rain).sum::<f64>();
        err = err
            .max((s - flow.water[h]).abs())
            .max((rain - flow.rain[h]).abs());
        for x in slot {
            excess_err = excess_err.max(x.direct - x.rain);
        }
    }
    for (minutes, mode) in [
        (60, "base"),
        (5, "flat"),
        (15, "timed"),
        (5, "timed"),
        (1, "timed"),
        (5, "selective"),
        (60, "rectangle"),
        (5, "mean_rain"),
    ] {
        let flat = matches!(mode, "base" | "flat" | "rectangle");
        let mut calls = 0;
        let mut width = day.surface.rill_width_m;
        let mut upper = top;
        let mut peak: f64 = 0.;
        let mut mass = 0.;
        let mut det = 0.;
        let mut dep = 0.;
        let mut inter = 0.;
        let mut sum = 0.;

        for (i, slot) in series.chunks(minutes).enumerate() {
            let h = i * minutes / MIN;
            let hourly = mode == "selective" && flow.excess[h] == 0.;
            if hourly && i * minutes % MIN != 0 {
                continue;
            }
            let fraction = if hourly {
                1.
            } else {
                minutes as f64 / MIN as f64
            };
            let (run, rain, excess) = if flat || hourly {
                (
                    flow.water[h] * fraction,
                    flow.rain[h] * fraction,
                    flow.excess[h] * fraction,
                )
            } else {
                (
                    slot.iter().map(|v| v.direct + v.returned).sum(),
                    slot.iter().map(|v| v.rain).sum(),
                    slot.iter().map(|v| v.direct).sum(),
                )
            };
            if run == 0. {
                continue;
            }
            sum += run;
            let rate = if mode == "rectangle" {
                slot.chunks(5)
                    .map(|part| {
                        part.iter().map(|x| x.direct + x.returned).sum::<f64>() * MIN as f64 / 5.
                    })
                    .fold(0., f64::max)
            } else {
                run / fraction
            };
            let seconds = if mode == "rectangle" {
                HOUR * run / rate
            } else {
                HOUR * fraction
            };
            calls += 1;
            peak = peak.max(rate * 1000.);
            let mut rows = [crate::event::Row::default(); 2];
            rows[0].rainfall_rate = if matches!(mode, "rectangle" | "mean_rain") {
                (flow.rain[h] / HOUR) as f32
            } else {
                (rain / seconds) as f32
            };
            rows[1].time = seconds as f32;
            rows[1].excess = excess as f32;
            let mut boundary = None;
            let length = plane.slplen as f32;
            assert_eq!(day.effective.max(length), length);
            let q = Quantum {
                runoff: run as f32,
                duration: seconds as f32,
                peak: run as f32 / seconds as f32,
                width,
                rows: &rows,
                length,
                furrow: 0.,
            };
            let (w, m) = solve(plane, soil, ini, day, 0., 0., &mut upper, &mut boundary, q)
                .map_err(|e| format!("{year} {j} {minutes}min slot {i}: {e}"))?;
            width = w;
            let b = boundary.unwrap();
            mass += m;
            det += b.det / plane.fwidth;
            dep += b.dep / plane.fwidth;
            inter += b.interrill_kg_m2;
            if mode == "timed" && minutes == 5 {
                eprintln!(
                    "BIN,{year},{j},{},{},{},{},{},{}",
                    i * minutes,
                    rain * 1000.,
                    excess * 1000.,
                    (run - excess) * 1000.,
                    run * 1000. / fraction,
                    m
                );
            }
        }
        if mode == "base" {
            assert_eq!(mass, base);
            record += &format!(",{calls},{det},{dep},{inter}");
            continue;
        }
        err = err.max((water - sum).abs());
        mass_err = mass_err.max((det - dep - mass).abs());
        record += &format!(",{peak},{mass},{det},{dep},{inter},{calls}");
    }
    // Secondary hydraulic stress test on direct-only days. No sediment
    // rerun on this branch. Account for the finite day-end recession.
    let alpha = f64::from(crate::event::alpha(&day.surface));
    if ret == 0. && alpha > 0. {
        let mut wave = super::wave::Plane::new(16);
        let mut routed = Vec::new();
        let mut fine = super::wave::Plane::new(32);
        let mut check = Vec::new();
        for x in series {
            check.push(fine.step(x.direct, plane.slplen, alpha, SECS as f64));
            routed.push(wave.step(x.direct, plane.slplen, alpha, SECS as f64));
        }
        let crest = |n| {
            routed
                .chunks(n)
                .map(|s| s.iter().sum::<f64>() * 1000. * MIN as f64 / n as f64)
                .fold(0., f64::max)
        };
        for (i, chunk) in routed.chunks(5).enumerate() {
            eprintln!(
                "WAVE,{year},{j},{},{}",
                5 * i,
                chunk.iter().sum::<f64>() * 1000. * MIN as f64 / 5.
            );
        }
        let check_peak = check
            .chunks(5)
            .map(|v| v.iter().sum::<f64>() * 1000. * MIN as f64 / 5.)
            .fold(0., f64::max);
        err = err.max((check.iter().sum::<f64>() + fine.stored() - water).abs());
        err = err.max((routed.iter().sum::<f64>() + wave.stored() - water).abs());
        record += &format!(
            ",{},{},{},{},{check_peak}",
            crest(60),
            crest(5),
            crest(1),
            wave.stored() * 1000.
        );
    } else {
        record += ",,,,,";
    }
    eprintln!(
        "{record},{},{},{}",
        err * 1000.,
        mass_err,
        excess_err * 1000.
    );
    Ok(())
}

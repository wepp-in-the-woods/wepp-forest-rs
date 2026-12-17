// Diagnostic appended only in scratch to access the production solve.
#[derive(Clone, Copy, Default)]
struct Minute {
    direct: f64,
    rain: f64,
    returned: f64,
}
const SECS: usize = 60; // seconds per minute
const MIN: usize = 60; // minutes per hour
const DAY: usize = 24 * MIN;

// Integrate each piecewise constant GRNA increment by overlap.
fn clock(day: &super::Daily, flow: &Flow) -> Vec<Minute> {
    let mut entries = vec![Minute::default(); DAY];
    for pair in day.rows.windows(2) {
        let (a, b) = (pair[0], pair[1]);
        let start = f64::from(a.time);
        let end = f64::from(b.time.min(day.storm_duration));
        if end <= start {
            continue;
        }
        for (i, v) in entries.iter_mut().enumerate().skip(start as usize / SECS) {
            let left = (i * SECS) as f64;
            if left >= end {
                break;
            }
            let share = (end.min(left + SECS as f64) - start.max(left)) / (end - start);
            v.direct += share * f64::from((b.excess - a.excess).max(0.));
            v.rain += share * f64::from((b.liquid - a.liquid).max(0.));
        }
    }
    for (h, slot) in entries.chunks_mut(MIN).enumerate() {
        let d = slot.iter().map(|v| v.direct).sum::<f64>();
        let r = slot.iter().map(|v| v.rain).sum::<f64>();
        let e = flow.excess[h];
        assert!(flow.water[h] >= e && (e == 0. || d > 0.) && (flow.rain[h] == 0. || r > 0.));
        for v in slot {
            if d > 0. {
                v.direct *= e / d;
            }
            if r > 0. {
                v.rain *= flow.rain[h] / r;
            }
            v.returned = (flow.water[h] - e) / MIN as f64;
        }
    }
    entries
}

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
    let series = clock(day, flow);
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

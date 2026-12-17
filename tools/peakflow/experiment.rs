//! Compiled only in a manual scratch copy of continuous::erosion.
use super::{
    Csv, DiagResult, InitialCroplandData, Quantum, SlopeOfe, SoilOfe, diagnostic_clock, factors,
    solve_generated,
};
use std::io::Write;
use std::time::Instant;

mod contract;
mod window;
include!("families.rs");
use super::super::Daily;
use contract::{Flux, Input, Output};
use window::{DAY, WINDOW, integrate, rolling};

pub(super) fn open() -> Result<Csv, std::io::Error> {
    let mut out = Csv::new(std::fs::File::create_new("candidates.csv")?);
    writeln!(
        out,
        "year,julian_day,ofe,candidate,source_mm,return_mm,native_export_kg_m,out_mm,storage_mm,residual_mm,peak_mm_h,start_s,aligned_mm_h,hourly_mm_h,step_mm_h,last_input_s,tail_mm,export_kg_m,detachment_kg_m,deposition_kg_m,steps,rejected,solves,active_bins,gaps,route_ns,erosion_ns,sediment_ok"
    )?;
    Ok(out)
}

fn grid(seconds: usize) -> Vec<f64> {
    (seconds..=DAY as usize)
        .step_by(seconds)
        .map(|i| i as f64)
        .collect()
}

fn hourly(hour: &[f64]) -> Output {
    Output {
        fluxes: hour
            .iter()
            .enumerate()
            .filter(|(_, v)| **v > 0.)
            .map(|(i, &depth_m)| Flux {
                start_s: i as f64 * 3600.,
                end_s: (i + 1) as f64 * 3600.,
                depth_m,
            })
            .collect(),
        erosion_ends_s: grid(3600),
        ..Default::default()
    }
}

struct Trial<'a> {
    plane: &'a SlopeOfe,
    soil: &'a SoilOfe,
    ini: &'a InitialCroplandData,
    day: &'a Daily,
    upper: f64,
    input: Input<'a>,
    returned: f64,
    base: f64,
    year: i32,
    j: i32,
}

#[allow(clippy::too_many_arguments)]
pub(super) fn record(
    out: &mut Csv,
    plane: &SlopeOfe,
    soil: &SoilOfe,
    ini: &InitialCroplandData,
    day: &Daily,
    upper: f64,
    active: bool,
    base: f64,
    year: i32,
    j: i32,
    breakpoint: bool,
) -> DiagResult {
    let flow = day.flow.as_ref().ok_or("missing hourly flow")?;
    let mut excess = [0.; 1440];
    let mut rain = [0.; 1440];
    let mut native = Output::default();
    let (hour, returned) = if let Some(history) = &day.history {
        let clock = diagnostic_clock::Clock::new(1)?;
        for step in &history.steps {
            let i = clock.slot(step.start, step.end)?;
            let n = step.strips.len() as f64;
            excess[i] += step.strips.iter().map(|s| s.spill).sum::<f64>() / n;
            rain[i] += step.rain_rate * step.dt;
            let depth_m = step.strips.last().unwrap().out / n;
            if depth_m > 0. {
                native.fluxes.push(Flux {
                    start_s: step.start,
                    end_s: step.end,
                    depth_m,
                });
            }
        }
        if native.fluxes.is_empty() && !excess.iter().any(|v| *v > 0.) {
            return Ok(());
        }
        native.advances = history.steps.len();
        (
            integrate(&native.fluxes, &grid(3600)),
            history.returns_m3.iter().sum::<f64>() / history.area_m2,
        )
    } else {
        if breakpoint
            || !active
            || day.melt
            || day.contour.is_some()
            || flow.excess.iter().all(|v| *v == 0.)
        {
            return Ok(());
        }
        let bins = diagnostic_clock::intervals(
            1,
            &day.rows,
            day.storm_duration,
            &flow.water,
            &flow.excess,
            &flow.rain,
        )?;
        for (i, b) in bins.iter().enumerate() {
            excess[i] = b.direct;
            rain[i] = b.rain;
        }
        (
            flow.excess.to_vec(),
            flow.water.iter().zip(flow.excess).map(|(w, d)| w - d).sum(),
        )
    };
    let input = Input {
        excess_m: &excess,
        rain_m: &rain,
        length_m: plane.slplen,
        alpha: crate::event::alpha(&day.surface).into(),
        slope: day.surface.slope.into(),
        critical_pa: soil.shcrit * factors(day, soil)?.tcadjf,
    };
    let trial = Trial {
        plane,
        soil,
        ini,
        day,
        upper,
        input,
        returned,
        base,
        year,
        j,
    };
    trial.report(out, "P0", hourly(&hour), 0)?;
    if breakpoint {
        trial.report(out, "P5", native, 0)?;
    }
    for &(names, simulate) in FAMILIES {
        for name in names {
            let t = Instant::now();
            let result =
                simulate(name, &trial.input).map_err(|e| format!("{name} routing: {e}"))?;
            trial
                .report(out, name, result, t.elapsed().as_nanos())
                .map_err(|e| format!("{name}: {e}"))?;
        }
    }
    Ok(())
}

impl Trial<'_> {
    fn report(&self, out: &mut Csv, name: &str, model: Output, ns: u128) -> DiagResult {
        let flux = &model.fluxes;
        let mut previous = 0.;
        let mut max_rate = 0_f64;
        for f in flux {
            if !(f.start_s >= previous
                && f.start_s < f.end_s
                && f.end_s <= DAY
                && f.depth_m.is_finite()
                && f.depth_m >= 0.)
            {
                return Err(format!("invalid outlet after {previous}: {f:?}").into());
            }
            previous = f.end_s;
            max_rate = max_rate.max(f.depth_m / (f.end_s - f.start_s));
        }
        let source = self.input.excess_m.iter().sum::<f64>();
        let last = self
            .input
            .excess_m
            .iter()
            .rposition(|v| *v > 0.)
            .map_or(0., |i| (i + 1) as f64 * 60.);
        let total = flux.iter().map(|f| f.depth_m).sum::<f64>();
        let tail = integrate(flux, &[last, DAY])[1];
        let residual = source - total - model.storage_m;
        let (storage, balance) = if matches!(name, "P0" | "P5") {
            (String::new(), String::new())
        } else {
            // First-order summation bound, covering source, outlet, accepted
            // updates and roundoff in the residual comparison.
            let bound = (1440 + flux.len() + model.advances + 3) as f64
                * f64::EPSILON
                * (source + total + model.storage_m);
            if !(model.storage_m >= 0. && model.storage_m.is_finite() && residual.abs() <= bound) {
                return Err(format!(
                    "water residual {residual} m exceeds {bound}, storage {} m",
                    model.storage_m
                )
                .into());
            }
            (
                (model.storage_m * 1000.).to_string(),
                (residual * 1000.).to_string(),
            )
        };
        let p = rolling(flux);
        let aligned = integrate(flux, &grid(300)).into_iter().fold(0., f64::max);
        let hour = integrate(flux, &grid(3600)).into_iter().fold(0., f64::max);
        let start = Instant::now();
        let ends = if model.erosion_ends_s.is_empty() {
            grid(300)
        } else {
            model.erosion_ends_s
        };
        if ends.last() != Some(&DAY)
            || ends[0] <= 0.
            || ends.windows(2).any(|p| p[0] >= p[1] || !p[0].is_finite())
        {
            return Err("invalid erosion clock".into());
        }
        let minute_flux = |depths: &[f64]| -> Vec<Flux> {
            depths
                .iter()
                .enumerate()
                .filter(|(_, d)| **d > 0.)
                .map(|(i, &depth_m)| Flux {
                    start_s: i as f64 * 60.,
                    end_s: (i + 1) as f64 * 60.,
                    depth_m,
                })
                .collect()
        };
        let liquid = minute_flux(self.input.rain_m);
        let generated = minute_flux(self.input.excess_m);
        let mut success = true;
        let mut width = self.day.surface.rill_width_m;
        let mut upper = self.upper;
        let (mut mass, mut det, mut dep, mut calls) = (0., 0., 0., 0);
        let mut activity = [false; 288];
        let mut begin = 0.;
        for (((&end, run), rain), local) in ends
            .iter()
            .zip(integrate(flux, &ends))
            .zip(integrate(&liquid, &ends))
            .zip(integrate(&generated, &ends))
        {
            let dt = end - begin;
            if run > 0. {
                let mut rows = [crate::event::Row::default(); 2];
                rows[0].rainfall_rate = (rain / dt) as f32;
                rows[1].time = dt as f32;
                rows[1].excess = local as f32;
                let q = Quantum {
                    runoff: run as f32,
                    duration: dt as f32,
                    peak: run as f32 / dt as f32,
                    width,
                    rows: &rows,
                    length: self.plane.slplen as f32,
                };
                let mut boundary = None;
                let result = solve_generated(
                    self.plane,
                    self.soil,
                    self.ini,
                    self.day,
                    0.,
                    0.,
                    &mut upper,
                    &mut boundary,
                    q,
                    local as f32,
                );
                calls += 1;
                let (next, export, b) = match (result, boundary) {
                    (Ok((next, export)), Some(b))
                        if [export, b.det, b.dep]
                            .iter()
                            .all(|v| v.is_finite() && *v >= 0.) =>
                    {
                        (next, export, b)
                    }
                    (result, _) => {
                        let why = result
                            .err()
                            .map_or("invalid sediment result".to_owned(), |e| e.to_string());
                        eprintln!(
                            "SEDIMENT_HOLD,{},{},1,{name},{begin},{end},{run},{local},{why}",
                            self.year, self.j
                        );
                        success = false;
                        break;
                    }
                };
                width = next;
                mass += export;
                det += b.det / self.plane.fwidth;
                dep += b.dep / self.plane.fwidth;
                if b.det > 0. {
                    activity[(begin / WINDOW) as usize..(end / WINDOW).ceil() as usize].fill(true);
                }
            }
            begin = end;
        }
        let elapsed = start.elapsed().as_nanos();
        let active = activity.iter().filter(|v| **v).count();
        let gaps = activity
            .windows(2)
            .filter(|w| w[0] && !w[1])
            .count()
            .saturating_sub(usize::from(!activity[287]));
        if ![mass, det, dep].iter().all(|v| v.is_finite() && *v >= 0.) {
            return Err("invalid sediment".into());
        }
        let sediment = if success {
            format!("{mass},{det},{dep}")
        } else {
            ",,".into()
        };
        let counts = if success {
            format!("{active},{gaps}")
        } else {
            ",".into()
        };
        writeln!(
            out,
            "{},{},1,{name},{},{},{},{},{storage},{balance},{},{},{},{},{},{last},{},{sediment},{},{},{calls},{counts},{ns},{elapsed},{success}",
            self.year,
            self.j,
            source * 1000.,
            self.returned * 1000.,
            self.base,
            total * 1000.,
            p.depth_m * 12000.,
            p.start_s,
            aligned * 12000.,
            hour * 1000.,
            max_rate * 3600000.,
            tail * 1000.,
            model.advances,
            model.rejected
        )?;
        Ok(())
    }
}

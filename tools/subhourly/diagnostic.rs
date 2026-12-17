// Compiled only in the diagnostic's scratch copy of continuous/erosion.rs.
#[path = "diagnostic_clock.rs"]
mod diagnostic_clock;
use diagnostic_clock::{MINUTES_PER_HOUR, SECONDS_PER_MINUTE};
use std::io::{BufWriter, Write};
type Csv = BufWriter<std::fs::File>;
type DiagResult = Result<(), Box<dyn std::error::Error>>;

pub(super) struct Diagnostic {
    minutes: usize,
    daily: Csv,
    bins: Csv,
    refined: usize,
}

impl Diagnostic {
    pub(super) fn open() -> Result<Self, Box<dyn std::error::Error>> {
        let minutes = std::env::var("DIAGNOSTIC_MINUTES")?.parse::<usize>()?;
        if minutes == 0 || !MINUTES_PER_HOUR.is_multiple_of(minutes) {
            return Err("step must divide one hour into whole minutes".into());
        }
        let mut daily = BufWriter::new(std::fs::File::create_new("comparison.csv")?);
        let mut bins = BufWriter::new(std::fs::File::create_new("intervals.csv")?);
        writeln!(
            daily,
            "year,julian_day,ofe,method,minutes,runoff_mm,hourly_peak_mm_h,peak_mm_h,hourly_export_kg_m,export_kg_m"
        )?;
        writeln!(
            bins,
            "year,julian_day,ofe,start_min,minutes,net_rain_mm,direct_mm,return_mm,rate_mm_h,export_kg_m,detachment_kg_m,deposition_kg_m"
        )?;
        Ok(Self {
            minutes,
            daily,
            bins,
            refined: 0,
        })
    }

    #[allow(clippy::too_many_arguments)]
    pub(super) fn record(
        &mut self,
        plane: &SlopeOfe,
        soil: &SoilOfe,
        ini: &InitialCroplandData,
        day: &super::Daily,
        mut upper: f64,
        active: bool,
        base: f64,
        year: i32,
        j: i32,
    ) -> DiagResult {
        let flow = day.flow.as_ref().ok_or("missing hourly partition")?;
        let water = flow.water.iter().sum::<f64>();
        let hourly = flow.water.iter().copied().fold(0., f64::max) * 1000.;
        let reason = if water == 0. {
            "dry"
        } else if !active {
            "inactive"
        } else if day.melt {
            "melt"
        } else if day.contour.is_some() {
            "contour"
        } else if flow.excess.iter().all(|&x| x == 0.) {
            "return_only"
        } else {
            "refined"
        };
        if reason != "refined" {
            writeln!(
                self.daily,
                "{year},{j},1,{reason},60,{},{hourly},{hourly},{base},{base}",
                water * 1000.
            )?;
            return Ok(());
        }
        if day.history.is_some() || day.effective > plane.slplen as f32 {
            return Err("unsupported routed or connected event".into());
        }
        self.refined += 1;
        let minutes = self.minutes;
        let dt = (minutes * SECONDS_PER_MINUTE) as f64;
        let mut width = day.surface.rill_width_m;
        let mut peak = 0_f64;
        let mut mass = 0.;
        let bins = diagnostic_clock::intervals(
            minutes,
            &day.rows,
            day.storm_duration,
            &flow.water,
            &flow.excess,
            &flow.rain,
        )?;
        for (i, bin) in bins.iter().enumerate() {
            let diagnostic_clock::Bin {
                rain,
                direct,
                returned,
                water: run,
            } = *bin;
            let rate = if minutes == MINUTES_PER_HOUR {
                run * 1000.
            } else {
                run * 1000. * HOUR / dt
            };
            peak = peak.max(rate);
            let (export, det, dep) = if run > 0. {
                let mut rows = [crate::event::Row::default(); 2];
                rows[0].rainfall_rate = (rain / dt) as f32;
                rows[1].time = dt as f32;
                rows[1].excess = direct as f32;
                let step = Quantum {
                    runoff: run as f32,
                    duration: dt as f32,
                    peak: run as f32 / dt as f32,
                    width,
                    rows: &rows,
                    length: plane.slplen as f32,
                };
                let mut boundary = None;
                let (next, export) = solve(
                    plane,
                    soil,
                    ini,
                    day,
                    0.,
                    0.,
                    &mut upper,
                    &mut boundary,
                    step,
                )
                .map_err(|e| format!("minute {}: {e}", i * minutes))?;
                let b = boundary.ok_or("missing sediment result")?;
                width = next;
                (export, b.det / plane.fwidth, b.dep / plane.fwidth)
            } else {
                (0., 0., 0.)
            };
            mass += export;
            writeln!(
                self.bins,
                "{year},{j},1,{},{minutes},{},{},{},{rate},{export},{det},{dep}",
                i * minutes,
                rain * 1000.,
                direct * 1000.,
                returned * 1000.
            )?;
        }
        if minutes == MINUTES_PER_HOUR && (peak != hourly || mass != base) {
            return Err(format!(
                "hourly control mismatch: peaks {peak}/{hourly} mm/h, exports {mass}/{base} kg/m"
            )
            .into());
        }
        writeln!(
            self.daily,
            "{year},{j},1,{reason},{minutes},{},{hourly},{peak},{base},{mass}",
            water * 1000.
        )?;
        Ok(())
    }

    pub(super) fn finish(mut self) -> DiagResult {
        self.daily.flush()?;
        self.bins.flush()?;
        eprintln!(
            "Refined {} day(s) at {} minutes. Soil balance and next-day state remain hourly.",
            self.refined, self.minutes
        );
        Ok(())
    }
}

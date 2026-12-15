//! Single-plane diagnostic. The hourly erosion variant follows openWEPP
//! ce22bcd direct_runtime/erosion.rs:732-839 (hourly volume, duration,
//! rainfall excess and width carry). Preserve Rust's day activation.
use super::{Daily, erosion, event, wave};
use openwepp_input_contract::parsers::{
    management::InitialCroplandData, slope::SlopeOfe, soil::SoilOfe,
};
use std::{error::Error, io::Write};

pub(super) struct Sources {
    pub direct: [f64; 24],
    pub returned: [f32; 24],
    pub soil: [f32; 24],
}
#[derive(Default)]
struct Flux {
    mass: f64,
    det: f64,
    dep: f64,
    inter: f64,
    width: f32,
    shear: f64,
    critical: f64,
    productive: usize,
}
struct Deck<'a> {
    plane: &'a SlopeOfe,
    soil: &'a SoilOfe,
    ini: &'a InitialCroplandData,
}
impl Deck<'_> {
    fn solve(&self, day: &Daily) -> Result<Flux, erosion::DirectRuntimeError> {
        let mut boundary = None;
        let (width, mass) = erosion::route(
            self.plane,
            self.soil,
            self.ini,
            day,
            0.,
            0.,
            &mut 0.,
            &mut boundary,
        )?;
        let b = boundary.unwrap();
        Ok(Flux {
            width,
            mass,
            det: b.det / self.plane.fwidth,
            dep: b.dep / self.plane.fwidth,
            shear: b.shear_pa,
            critical: b.critical_pa,
            inter: b.interrill_kg_m2 * self.plane.slplen,
            productive: usize::from(mass > 0.),
        })
    }

    fn hours(
        &self,
        day: &mut Daily,
        depths: &[f64; 24],
        trace: bool,
        label: &str,
    ) -> Result<Flux, erosion::DirectRuntimeError> {
        let mut total = Flux {
            width: day.surface.rill_width_m,
            ..Default::default()
        };
        let mut rows = std::mem::take(&mut day.rows);
        day.rows = vec![event::Row::default(); 2];
        day.rows[1].time = wave::HOUR as f32;
        day.duration = wave::HOUR as f32;
        for (h, &depth) in depths.iter().enumerate() {
            if depth == 0. {
                continue;
            }
            // Use throughfall after interception on direct-excess hours.
            // No new interrill supply when all runoff is soil return.
            let direct = day.sources.direct[h];
            let rain = if day.melt {
                0.
            } else {
                direct + f64::from(day.sources.soil[h])
            };
            day.rows[0].rainfall_rate = (rain / wave::HOUR) as f32;
            day.rows[1].excess = direct as f32;
            day.q = depth as f32;
            day.equivalent_runoff = day.q;
            day.surface.rill_width_m = total.width;
            let f = self.solve(day)?;
            total.width = f.width;
            total.mass += f.mass;
            total.dep += f.dep;
            total.det += f.det;
            total.inter += f.inter;
            total.productive += f.productive;
            if trace {
                eprintln!(
                    "BIN,{label},{},{},{},{},{},{},{},{}",
                    h + 1,
                    direct * 1000.,
                    f64::from(day.sources.returned[h]) * 1000.,
                    depth * 1000.,
                    f.shear,
                    f.critical,
                    f.mass,
                    f.width
                );
            }
        }
        std::mem::swap(&mut day.rows, &mut rows);
        Ok(total)
    }
}
pub(super) struct Study {
    plane: wave::Plane,
    feed: String,
    log: std::io::BufWriter<std::fs::File>,
}
impl Study {
    pub fn new() -> Result<Self, Box<dyn Error>> {
        let mut log = std::io::BufWriter::new(std::fs::File::create(std::env::var("LEDGER")?)?);
        writeln!(
            log,
            "year,j,generated_mm,outlet_mm,storage_mm,water_error_mm,active,alpha,return_mm,direct_mm,peak,travel_peak,day,no_rill,no_inter,travel,byhour,both,shear_pa,critical_pa,inter,hr_inter,routed_hr_inter,wet_hours,erosive_hours,routed_erosive_hours,both_det,both_dep,hr_det,hr_dep,travel_det,travel_dep,frozen"
        )?;
        let feed = std::env::var("FEED")?;
        assert!(matches!(
            feed.as_str(),
            "day" | "byhour" | "both" | "travel" | "tail" | "uniform"
        ));
        Ok(Self {
            plane: wave::Plane::new(std::env::var("CELLS")?.parse()?),
            feed,
            log,
        })
    }

    pub fn eval(
        &mut self,
        day: &mut Daily,
        plane: &SlopeOfe,
        soil: &SoilOfe,
        ini: &InitialCroplandData,
        year: i32,
        j: i32,
        active: bool,
        trace: bool,
        mass: f64,
        width: &mut f32,
    ) -> Result<(), Box<dyn Error>> {
        let deck = Deck { plane, soil, ini };
        let alpha = f64::from(event::alpha(&day.surface));
        let old = self.plane.stored();
        let raw: [f64; 24] =
            std::array::from_fn(|h| day.sources.direct[h] + f64::from(day.sources.returned[h]));
        let routed: [f64; 24] = std::array::from_fn(|h| {
            day.sources.direct[h]
                + self.plane.step(
                    f64::from(day.sources.returned[h]),
                    plane.slplen,
                    alpha,
                    wave::HOUR,
                )
        });
        let before = raw.iter().sum::<f64>();
        let after = routed.iter().sum::<f64>();
        let peak = raw.iter().copied().fold(0., f64::max);
        let high = routed.iter().copied().fold(0., f64::max);
        let stored = self.plane.stored();
        let error = old + before - stored - after;
        let mut base = Flux::default();
        let mut no_rill = 0.;
        let mut no_inter = 0.;
        let mut travel = Flux::default();
        let mut hours = Flux::default();
        let mut both = Flux::default();
        let gate = active && day.q > 0.;
        if gate {
            base = deck.solve(day)?;
            assert_eq!(base.mass, mass);
            assert_eq!(base.width, *width);
            // Set only the eta switch, after computing the original frost adjustments.
            day.suppress_rill = true;
            no_rill = deck.solve(day)?.mass;
            day.suppress_rill = false;
            day.suppress_inter = true;
            no_inter = deck.solve(day)?.mass;
            day.suppress_inter = false;
            let saved = (
                day.q,
                day.equivalent_runoff,
                day.duration,
                day.surface.rill_width_m,
            );
            day.q = after as f32;
            day.equivalent_runoff = day.q;
            day.duration = day.q / (high / wave::HOUR) as f32;
            travel = deck.solve(day)?;
            hours = deck.hours(day, &raw, trace, "hours")?;
            day.surface.rill_width_m = saved.3;
            both = deck.hours(day, &routed, trace, "both")?;
            (
                day.q,
                day.equivalent_runoff,
                day.duration,
                day.surface.rill_width_m,
            ) = saved;
            *width = match self.feed.as_str() {
                "byhour" => hours.width,
                "both" => both.width,
                "travel" => travel.width,
                _ => *width,
            };
        } else if self.feed == "tail" && after > 0. {
            // Stress test the flow left after the original activation gate
            // closes. Use the daily rectangle and rill supply alone.
            let saved = (day.q, day.equivalent_runoff, day.duration);
            day.q = after as f32;
            day.equivalent_runoff = day.q;
            day.duration = day.q / (high / wave::HOUR) as f32;
            day.suppress_inter = true;
            travel = deck.solve(day)?;
            day.suppress_inter = false;
            (day.q, day.equivalent_runoff, day.duration) = saved;
        }
        let r = day
            .sources
            .returned
            .iter()
            .copied()
            .map(f64::from)
            .sum::<f64>();
        let d = day.sources.direct.iter().sum::<f64>();
        let wet = raw.iter().filter(|&&x| x > 0.).count();
        writeln!(
            self.log,
            "{year},{j},{},{},{},{},{},{alpha},{},{},{},{},{mass},{no_rill},{no_inter},{},{},{},{},{},{},{},{},{wet},{},{},{},{},{},{},{},{},{}",
            before * 1000.,
            after * 1000.,
            stored * 1000.,
            error * 1000.,
            gate as u8,
            r * 1000.,
            d * 1000.,
            peak * 1000.,
            high * 1000.,
            travel.mass,
            hours.mass,
            both.mass,
            base.shear,
            base.critical,
            base.inter,
            hours.inter,
            both.inter,
            hours.productive,
            both.productive,
            both.det,
            both.dep,
            hours.det,
            hours.dep,
            travel.det,
            travel.dep,
            day.surface_frozen as u8
        )?;
        Ok(())
    }
    pub fn finish(&mut self) -> std::io::Result<()> {
        self.log.flush()
    }
}

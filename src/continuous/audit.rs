//! Independent trial ledger. Fluxes and stocks cross this boundary in m³.
//! Compare actual intakes with donor releases as in openWEPP ce22bcd
//! direct_runtime/laned_active.rs, including midnight transit and soil.
use super::{PlaneState, soil::Column};

pub(super) fn soil(c: &Column) -> f64 {
    c.layers
        .iter()
        .map(|l| f64::from(l.st) + f64::from(l.ice) + f64::from(l.dz) * f64::from(l.wp))
        .sum()
}

pub(super) fn stock(s: &PlaneState, area: f64) -> f64 {
    let wave = s.event.surface.mean();
    (soil(&s.column)
        + wave.mobile_m
        + wave.retained_m
        + f64::from(s.annual_state.carry)
        + f64::from(s.pack.swe())
        + s.pack.pending_m()
        + s.event.pending_m()
        + s.frost.as_ref().map_or(0., |f| f64::from(f.thaw_storage())))
        * area
        + s.event.transit.volume()
}

#[derive(Default, Clone, Copy)]
struct Check {
    drift: f64,
    worst: f64,
    bound: f64,
    date: (i32, i32, usize),
}
impl Check {
    fn record(
        &mut self,
        label: &str,
        date: (i32, i32, usize),
        residual: f64,
        bound: f64,
    ) -> Result<(), String> {
        if !residual.is_finite() || residual.abs() > bound {
            return Err(format!(
                "{label} at {date:?}: residual {residual} m3 exceeds {bound} m3"
            ));
        }
        self.drift += residual;
        if residual.abs() > self.worst.abs() {
            self.worst = residual;
            self.bound = bound;
            self.date = date;
        }
        Ok(())
    }
}

fn gamma(n: usize, eps: f64) -> f64 {
    let nu = n as f64 * eps / 2.;
    nu / (1. - nu)
}

#[derive(Default, Clone, Copy)]
pub(super) struct Ledger {
    surface: Check,
    soil: Check,
    link: Check,
    lateral: Check,
    hill: Check,
    outlet: f64,
    subsurface: f64,
    delta: f64,
    external: f64,
    scale: f64,
    pub days: usize,
}
impl Ledger {
    #[allow(clippy::too_many_arguments)]
    pub fn plane(
        &mut self,
        date: (i32, i32, usize),
        area: f64,
        net: f64,
        entry: f64,
        received: f64,
        opening: f64,
        closing: f64,
        transit_in: f64,
        transit_out: f64,
        outlet: f64,
        returned: f64,
        lat_in: f64,
        lat_out: f64,
        deep: f64,
        tile: f64,
        soil_et: f64,
        initial: f64,
        final_stock: f64,
        steps: usize,
        cells: usize,
    ) -> Result<(), String> {
        // Per step the longest f64 path includes the strip sum,
        // source splitting, withdrawal, face update and area conversions.
        // Nonlinear capacities only partition a conserved supply.
        let round = gamma((steps + 24) * (cells + 32), f64::EPSILON);
        let real = |n| gamma(n, f32::EPSILON.into());
        let surface = (net - entry + opening - closing) * area + received + returned - outlet;
        let volume = (net + entry + opening + closing) * area + received + returned + outlet;
        self.surface
            .record("surface", date, surface, (round + real(2)) * volume)?;
        self.link.record(
            "surface link",
            date,
            self.outlet + transit_in - received - transit_out,
            round * (self.outlet + transit_in + received + transit_out),
        )?;
        self.lateral.record(
            "lateral link",
            date,
            self.subsurface - lat_in,
            real(24 + 3) * (lat_in + self.subsurface),
        )?;
        let soil = (entry - soil_et - deep - tile + initial - final_stock) * area + lat_in
            - lat_out
            - returned;
        // Each hourly layer update rounds input split, downward transfer,
        // redistribution, tile, lateral and return, followed by daily ET.
        let scale = (entry + soil_et.abs() + deep + tile + initial + final_stock) * area
            + lat_in
            + lat_out
            + returned;
        self.soil
            .record("soil", date, soil, real(24 * 8 + 8) * scale)?;
        self.outlet = outlet;
        self.subsurface = lat_out;
        Ok(())
    }
    pub fn external(&mut self, opening: f64, closing: f64, rain: f64, loss: f64) {
        self.delta += closing - opening;
        self.external += rain - loss;
        self.scale += opening + closing + rain.abs() + loss.abs();
    }
    pub fn finish_day(&mut self, date: (i32, i32, usize)) -> Result<(), String> {
        // Soil operations plus hourly snow mixing/settling and frost
        // ingress/egress, two conversions each for precip, ET and exits.
        let residual = self.external - self.delta - self.outlet - self.subsurface;
        self.hill.record(
            "hillslope",
            date,
            residual,
            gamma(24 * (8 + 12) + 12, f32::EPSILON.into()) * self.scale,
        )?;
        self.days += 1;
        self.delta = 0.;
        self.external = 0.;
        self.scale = 0.;
        self.outlet = 0.;
        self.subsurface = 0.;
        Ok(())
    }
    pub fn report(self) {
        for (name, c) in [
            ("surface", self.surface),
            ("soil", self.soil),
            ("link", self.link),
            ("lateral", self.lateral),
            ("hill", self.hill),
        ] {
            eprintln!(
                "balance={name} days={} drift_m3={} max_signed_m3={} bound_m3={} at={:?}",
                self.days, c.drift, c.worst, c.bound, c.date
            );
        }
    }
}

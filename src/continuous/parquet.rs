//! Direct hillslope reports. Forest WATBAL, WATBAL_HOURLY, CONTIN,
//! SLOSS and SEDOUT. PASS shares its event decisions with the HBP encoder.
use super::{Daily, Output, erosion, hbp, irrigation};
use crate::interchange::HillPollutant;
use crate::interchange::{
    Annual, AnnualBalance, Dataset, Date, Element, Event, Loss, Pass, PassEvent, Peak, Row, Soil,
    Table, Wat, Wq, reporting,
};
use crate::runfile::{Constituent, Hillslope, same_panel};
use openwepp_input_contract::parsers::{slope::SlopeOfe, soil::SoilOfe};
use std::{error::Error, path::Path};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

mod batch;
mod projection;
pub use batch::{run_hillslopes, run_hillslopes_with, run_parquet, run_parquet_with_sources};

// Buffer at most one row group's worth of observations across *all* tables
// per worker. The ordered writer retains the original Arrow batch boundaries.
const WINDOW: usize = 4 * crate::interchange::BATCH_ROWS;
struct Buffer<'a> {
    rows: Vec<Observation>,
    write: &'a mut dyn FnMut(&mut Vec<Observation>) -> Result<()>,
}
impl Buffer<'_> {
    fn push(&mut self, row: impl Into<Observation>) -> Result<()> {
        self.rows.push(row.into());
        if self.rows.len() == WINDOW {
            self.flush()?;
        }
        Ok(())
    }
    fn flush(&mut self) -> Result<()> {
        (self.write)(&mut self.rows)
    }
}

macro_rules! reports {
    ($($name:ident : $row:ident),+) => {
        struct Tables {
            $($name: Table<$row>,)+
            pass: Option<Table<Pass>>,
            quality: Option<Table<Wq>>,
            pollutants: Option<Table<HillPollutant>>,
        }
        #[derive(serde::Serialize, serde::Deserialize)]
        enum Observation { Pass(Pass), $($row($row),)+ Wq(Wq), Pollutant(HillPollutant) }
        $(impl From<$row> for Observation {
            fn from(row: $row) -> Self { Self::$row(row) }
        })+
        impl Tables {
            fn new(dataset: &Dataset, plan: &mut super::wq::report::Plan, recharge: bool) -> Result<Self> {
                Ok(Self { pass: if recharge { None } else { Some(Table::new(dataset)?) }, $($name: Table::new(dataset)?,)+ pollutants: None, quality: plan.table(dataset)? })
            }
            fn push(&mut self, row: Observation) -> Result<()> {
                match row {
                    $(Observation::$row(r) => self.$name.push(r),)+
                    Observation::Pass(r) => self.pass.as_mut().ok_or("unexpected withdrawal table")?.push(r),
                    Observation::Pollutant(r) => self.pollutants.as_mut().ok_or("missing pollutant table")?.push(r),
                    Observation::Wq(r) => self.quality.as_mut().ok_or("missing WQ table")?.push(r),
                }
            }
            fn finish(self, mut done: impl FnMut(&str) -> Result<()>) -> Result<()> {
                $(self.$name.finish()?; done($row::FILE)?;)+
                if let Some(table) = self.pass { table.finish()?; done(Pass::FILE)?; }
                if let Some(table) = self.pollutants {
                    table.finish()?;
                    done(HillPollutant::FILE)?;
                }
                if let Some(wq) = self.quality {
                    wq.finish()?;
                    done(Wq::FILE)?;
                }
                Ok(())
            }
        }
    };
}
reports!(wat: Wat, soil: Soil, element: Element, events: Event, peak: Peak, loss: Loss, annual: Annual);

#[derive(Default)]
struct Supply {
    surface: f64,
    lateral: f64,
    base: f64,
    sediment: f64,
}

pub(super) struct Hill<'a> {
    panel: &'a [Constituent],
    totals: Supply,
    id: i32,
    annual: Option<AnnualBalance>,
    source: Option<reporting::HillSource>,
    projection: Option<projection::Projection>,
    rows: Buffer<'a>,
    quality: Option<super::wq::report::Report<'a>>,
    progress: &'a mut dyn FnMut(usize, bool) -> Result<()>,
    exported: [f64; 5],
}

pub(super) fn mm(m: f32) -> f64 {
    f64::from(m) * 1000.
}

impl Hill<'_> {
    pub(super) fn configure(
        &mut self,
        planes: &[SlopeOfe],
        days: usize,
        config: Option<&openwepp_input_contract::parsers::gwcoeff::GwcoeffFile>,
    ) -> Result<()> {
        self.annual = Some(AnnualBalance::new(
            self.id,
            planes.iter().map(|p| p.fwidth * p.slplen).collect(),
        )?);
        if let Some(config) = config {
            self.source = Some(reporting::HillSource::new(
                self.id,
                planes.len(),
                days,
                config,
            )?);
        }
        Ok(())
    }

    pub(super) fn completed(&mut self, days: usize, last: bool) -> Result<()> {
        if days > 0
            && let Some(row) = self
                .annual
                .as_mut()
                .ok_or("missing WAT geometry")?
                .close(days, last)?
        {
            self.rows.push(row)?;
        }
        (self.progress)(days, last)
    }

    pub(super) fn chemistry(
        &mut self,
        date: Date,
        sim: &super::wq::Simulation,
        days: &[Daily],
        count: usize,
    ) -> Result<()> {
        let report = self.quality.as_mut().ok_or("missing WQ table")?;
        report.day(self.id, date, sim, days, |row| {
            self.rows.push(Observation::Wq(row))
        })?;
        if date.sim_day_index as usize == count {
            report.complete(self.id, count)?;
        }
        Ok(())
    }

    pub(super) fn peak(
        &mut self,
        date: Date,
        estimate: Option<super::peakflow::Peak>,
        area_m2: f64,
    ) -> Result<()> {
        self.rows.push(Peak {
            wepp_id: self.id,
            year: date.year,
            sim_day_index: date.sim_day_index,
            julian: date.julian,
            peak_5min_mm_h: estimate.map(|p| p.mm_h()),
            peak_5min_m3_s: estimate.map(|p| p.discharge(area_m2)),
            start_s: estimate.and_then(|p| p.start()),
        })
    }

    #[allow(clippy::too_many_arguments)]
    pub(super) fn plane(
        &mut self,
        date: Date,
        index: usize,
        d: &Daily,
        plane: &SlopeOfe,
        soil: &SoilOfe,
        width: f32,
        peak: f32,
        sediment: f64,
        boundary: Option<&erosion::Boundary>,
        element_day: bool,
        event_day: bool,
        event: &mut EventProfile,
    ) -> Result<()> {
        let Date {
            year,
            sim_day_index,
            month,
            day_of_month,
            julian,
            water_year,
        } = date;
        let wepp_id = self.id;
        let ofe = i16::try_from(index + 1)?;
        let [
            p,
            q,
            snow_water,
            latqcc,
            _,
            rm,
            _,
            ep,
            _,
            dp,
            upstrmq,
            subrin,
            _,
        ] = d.water.map(f64::from);
        let Profile {
            liquid,
            frozen,
            total,
            depth,
            porosity,
            fc,
            wp,
            saturation,
            tsw,
            tsmf,
        } = Profile::new(&d.layers, d.frost.as_ref());
        // EVAPPM includes intercepted residue water in Es. Daily ET
        // reports it separately. The existing daily CSV combines both.
        let er = mm(d.residue_evap);
        let wat = Wat {
            wepp_id,
            ofe_id: ofe,
            year,
            sim_day_index,
            julian,
            month,
            day_of_month,
            water_year,
            ofe,
            p,
            rm,
            q,
            ep,
            es: mm(d.soil_evap),
            er,
            dp,
            upstrmq,
            subrin,
            latqcc,
            total_soil_water: liquid,
            frozwt: frozen,
            snow_water,
            qofe: q,
            tile: mm(d.tile),
            irr: mm(d.irrigation),
            area: plane.fwidth * plane.slplen,
            soilwatertotal: total,
            profiledepth: depth,
            profileporositycap: porosity,
            profilefcstore: fc,
            profilewpstore: wp,
            interceptionstorage: mm(d.interception_storage),
        };
        self.annual
            .as_mut()
            .ok_or("missing WAT geometry")?
            .observe(&wat)?;
        self.rows.push(wat)?;
        let top = &d.top;
        let adj = erosion::factors(d, soil)?;
        let keff = f64::from(d.ks) * d.mineral * 3.6e6;
        self.rows.push(Soil {
            wepp_id,
            ofe_id: ofe,
            year,
            sim_day_index,
            julian,
            month,
            day_of_month,
            water_year,
            ofe,
            poros: f64::from(if top.rock_porosity {
                top.por * top.cpm
            } else {
                top.por
            }) * 100.,
            keff,
            suct: mm(d.suction) * d.mineral,
            fc: top.theta_fc.into(),
            wp: top.wp.into(),
            rough: mm(d.surface.roughness_m),
            ki: adj.kiadjf,
            kr: adj.kradjf,
            tauc: adj.tcadjf,
            saturation,
            tsw,
            tsmf,
        })?;
        if event_day {
            event.add(plane.slplen, d.contour.is_some(), sediment, boundary);
        }
        if !element_day {
            return Ok(());
        }
        let [rain, snow, _] =
            irrigation::partition(d.q, d.tailwater, d.furrow_return, d.melt && d.water[5] > 0.);
        self.rows.push(Element {
            wepp_id,
            ofe_id: ofe,
            year,
            julian,
            month,
            day_of_month,
            water_year,
            ofe,
            precip: if !event_day && d.melt { 0. } else { p },
            runoff: q,
            effint: boundary.map_or(0., |b| b.intensity_m_s * 3.6e6),
            peakro: f64::from(peak) * 3.6e6,
            effdur: if event_day {
                f64::from(d.duration) / 3600.
            } else {
                0.
            },
            enrich: boundary.map_or(0., |b| b.enrichment),
            keff,
            sm: liquid,
            leafarea: d.lai.into(),
            canhgt: d.post_growth_canopy_height_m.into(),
            cancov: f64::from(d.canopy_cover) * 100.,
            intcov: f64::from(d.surface.interrill_cover) * 100.,
            rilcov: f64::from(d.surface.rill_cover) * 100.,
            livbio: d.live_biomass.into(),
            deadbio: d.dead_biomass.into(),
            // SEDOUT unit scaling is part of the native ELEMENT contract.
            ki: soil.ki * d.mineral * adj.kiadjf / 1e6,
            kr: soil.kr * d.mineral * adj.kradjf * 1000.,
            tcrit: soil.shcrit * adj.tcadjf,
            rilwid: width.into(),
            sedleave: sediment,
            qrain: mm(rain),
            qsnow: mm(snow),
        })
    }

    pub(super) fn outlet(
        &mut self,
        date: Date,
        d: &Daily,
        sediment: f64,
        boundary: Option<&erosion::Boundary>,
        event_day: bool,
        profile: &EventProfile,
    ) -> Result<()> {
        if !event_day {
            return Ok(());
        }
        let Date {
            year,
            sim_day_index,
            month,
            day_of_month,
            julian,
            water_year,
        } = date;
        if let Some(b) = boundary {
            for (mass, f) in self.exported.iter_mut().zip(b.fractions) {
                *mass += f * sediment;
            }
        }
        let det = &profile.det;
        let dep = &profile.dep;
        self.rows.push(Event {
            wepp_id: self.id,
            year,
            sim_day_index,
            month,
            day_of_month,
            julian,
            water_year,
            precip: d.water[0].into(),
            runoff: d.water[1].into(),
            ir_det: profile.interrill / profile.length,
            av_det: det.average(),
            mx_det: det.extreme,
            det_point: det.point,
            av_dep: dep.average(),
            max_dep: dep.extreme,
            dep_point: dep.point,
            sed_del: sediment,
            er: boundary.map_or(0., |b| b.enrichment),
            det_len: Some(det.length),
            dep_len: Some(dep.length),
        })
    }

    pub(super) fn loss(&mut self, d: &Daily) -> Result<()> {
        let total = self.exported.iter().sum::<f64>();
        for (i, p) in erosion::particles(&d.top)?.iter().enumerate() {
            let class = i8::try_from(i + 1)?;
            self.rows.push(Loss {
                wepp_id: self.id,
                class_id: class,
                class,
                diameter: p.dia_m * 1000.,
                specific_gravity: p.spg,
                sand: p.frsnd * 100.,
                silt: p.frslt * 100.,
                clay: p.frcly * 100.,
                o_m: p.frorg * 100.,
                sediment_fraction: p.frac,
                in_flow_exiting: if total > 0. {
                    self.exported[i] / total
                } else {
                    0.
                },
            })?;
        }
        Ok(())
    }

    pub(super) fn pass(&mut self, date: Date, record: &hbp::Record, timed: bool) -> Result<()> {
        if let Some(projection) = &mut self.projection {
            return projection.push(date, record);
        }
        let Date {
            year,
            sim_day_index,
            month,
            day_of_month,
            julian,
            water_year,
        } = date;
        let f = &record.flux;
        let event = match record.kind() {
            2 => PassEvent::Event,
            1 => PassEvent::Subevent,
            _ => PassEvent::None,
        };
        let surface = f.surface > 0.;
        let [sedcon_1, sedcon_2, sedcon_3, sedcon_4, sedcon_5] = if surface {
            f.classes.map(|mass| mass / f64::from(f.surface))
        } else {
            [0.; 5]
        };
        let [clot, slot, saot, laot, sdot] = if surface { record.fractions } else { [0.; 5] };
        if !self.panel.is_empty() {
            let t = &mut self.totals;
            t.surface += hbp::pass_value(f.surface);
            t.lateral += hbp::pass_value(f.lateral) + hbp::pass_value(record.tile_volume);
            t.base += hbp::pass_value(f.base);
            t.sediment += record.delivered_sediment()?;
            if (month, day_of_month) == (12, 31) {
                let area_ha = f64::from(record.area) / 10_000.;
                for c in self.panel {
                    let [surface_kg, lateral_kg, baseflow_kg] =
                        c.loads(t.surface, t.lateral, t.base);
                    let dissolved_kg = surface_kg + lateral_kg + baseflow_kg;
                    let particulate_kg = t.sediment * c.sediment_fraction();
                    let total_kg = dissolved_kg + particulate_kg;
                    if !total_kg.is_finite() {
                        return Err(format!("{}: nonfinite hillslope load in {year}", c.id).into());
                    }
                    self.rows.push(Observation::Pollutant(HillPollutant {
                        year,
                        wepp_id: self.id,
                        constituent_id: c.id.clone(),
                        area_ha,
                        surface_kg,
                        lateral_kg,
                        baseflow_kg,
                        dissolved_kg,
                        particulate_kg,
                        total_kg,
                        yield_kg_ha: total_kg / area_ha,
                    }))?;
                }
                *t = Supply::default();
            }
        }
        self.rows.push(Observation::Pass(Pass {
            wepp_id: self.id,
            event,
            year,
            sim_day_index,
            julian,
            month,
            day_of_month,
            water_year,
            dur: if surface { record.duration() } else { 0. },
            tcs: record.tcs.into(),
            oalpha: if surface { record.alpha().into() } else { 0. },
            runoff: record.runoff_m.into(),
            runvol: f.surface.into(),
            sbrunf: (f.lateral / record.area).into(),
            sbrunv: f.lateral.into(),
            drainq: (record.tile_volume / record.area).into(),
            drrunv: record.tile_volume.into(),
            peakro: if surface { record.peak() } else { 0. },
            // Internal erosion and settling can occur even if the last OFE
            // absorbs all runon. Only EVENT has a mineral payload in HBP.
            tdet: if surface || timed { record.det } else { 0. },
            tdep: if surface || timed { record.dep } else { 0. },
            sedcon_1,
            sedcon_2,
            sedcon_3,
            sedcon_4,
            sedcon_5,
            clot,
            slot,
            saot,
            laot,
            sdot,
            gwbfv: f.base.into(),
            gwdsv: record.seep.into(),
        }))
    }
}

// SLOSS defines net loss on each interval by the difference in its boundary
// loads. Weight each cell by its actual length across unequal OFEs. Keep the
// negative sign of deposition and locate each extreme at the cell centre.
#[derive(Default)]
pub(super) struct EventProfile {
    length: f64,
    interrill: f64,
    det: Region,
    dep: Region,
}
#[derive(Default)]
struct Region {
    length: f64,
    load: f64,
    extreme: f64,
    point: f64,
}
impl Region {
    fn add(&mut self, load: f64, dx: f64, point: f64) {
        if load == 0. {
            return;
        }
        self.length += dx;
        self.load += load;
        let rate = load / dx;
        if rate.abs() > self.extreme.abs() {
            self.extreme = rate;
            self.point = point;
        }
    }
    fn average(&self) -> f64 {
        if self.length > 0. {
            self.load / self.length
        } else {
            0.
        }
    }
}
impl EventProfile {
    fn add(
        &mut self,
        length: f64,
        contour: bool,
        sediment: f64,
        boundary: Option<&erosion::Boundary>,
    ) {
        let start = self.length;
        self.length += length;
        let Some(b) = boundary else { return };
        self.interrill += length * b.interrill_kg_m2;
        if !b.gross.is_empty() {
            let dx = length / b.gross.len() as f64;
            for (i, cell) in b.gross.iter().enumerate() {
                let point = start + (i as f64 + 0.5) * dx;
                self.det.add(cell[0], dx, point);
                self.dep.add(cell[1], dx, point);
            }
            return;
        }
        if b.loads.len() < 2 {
            return;
        }
        let dx = length / (b.loads.len() - 1) as f64;
        for (i, w) in b.loads.windows(2).enumerate() {
            let load = if contour {
                sediment * dx / length
            } else {
                (w[1] - w[0]) * b.load_scale_kg_m
            };
            if load == 0. {
                continue;
            }
            let region = if load > 0. {
                &mut self.det
            } else {
                &mut self.dep
            };
            region.add(load, dx, start + (i as f64 + 0.5) * dx);
        }
    }
}

#[derive(Default)]
pub(super) struct Profile {
    pub liquid: f64,
    pub frozen: f64,
    pub total: f64,
    pub depth: f64,
    pub porosity: f64,
    pub fc: f64,
    pub wp: f64,
    pub saturation: f64,
    pub tsw: f64,
    pub tsmf: f64,
}

impl Profile {
    pub(super) fn new(layers: &[super::soil::Layer], frost: Option<&super::PassFrost>) -> Self {
        let Some(top) = layers.first() else {
            return Self::default();
        };
        let mut liquid = 0.;
        let mut frozen = 0.;
        let mut depth = 0.;
        let mut porosity = 0.;
        let mut fc = 0.;
        let mut wp = 0.;
        let eff_por = |l: &super::soil::Layer| {
            if l.rock_porosity {
                l.por * l.cpm
            } else {
                l.por
            }
        };
        for (i, l) in layers.iter().enumerate() {
            let thickness = frost.and_then(|f| f.layers.get(i)).map_or(0., |v| v.0);
            let (water, ice) = hbp::water_stores(l.st, l.ice, l.wp, l.dz, thickness);
            liquid += mm(water);
            frozen += mm(ice);
            depth += mm(l.dz);
            porosity += if l.rock_porosity {
                mm(l.ul + l.wp * l.dz)
            } else {
                mm(l.por * l.dz)
            };
            fc += mm(l.theta_fc * l.dz);
            wp += mm(l.wp * l.dz);
        }
        let total = liquid + frozen;
        // WATBAL's TSW and saturation refer to the upper 10 cm.
        const SURFACE_M: f32 = 0.1;
        let (tsw, pores) = if top.dz < SURFACE_M {
            // A surveyed profile shallower than 200 mm has two shorter
            // surface cells. Only count the material present in the top 100 mm.
            let mut left = SURFACE_M;
            let mut water = 0.;
            let mut capacity = 0.;
            for layer in layers.iter().take(2) {
                let dz = left.min(layer.dz);
                water += mm(layer.st * (dz / layer.dz) + layer.wp * dz);
                capacity += mm(eff_por(layer) * dz);
                left -= dz;
            }
            (water, capacity)
        } else {
            (
                mm(top.st + top.wp * SURFACE_M),
                mm(eff_por(top) * SURFACE_M),
            )
        };
        let fraction = |stock: f64, capacity: f64| {
            if capacity > 0. {
                (stock / capacity).clamp(0., 1.)
            } else {
                0.
            }
        };

        Self {
            liquid,
            frozen,
            total,
            depth,
            porosity,
            fc,
            wp,
            saturation: fraction(tsw, pores),
            tsw,
            tsmf: fraction(total, porosity),
        }
    }
}

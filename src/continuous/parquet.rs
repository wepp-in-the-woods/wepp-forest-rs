//! Direct hillslope reports. Forest WATBAL, WATBAL_HOURLY, CONTIN,
//! SLOSS and SEDOUT. PASS shares its event decisions with the HBP encoder.
use super::{Daily, Output, erosion, hbp, irrigation};
use crate::interchange::{Dataset, Date, Element, Event, Loss, Pass, Peak, Soil, Table, Wat};
use crate::runfile::Hillslope;
use openwepp_input_contract::parsers::{slope::SlopeOfe, soil::SoilOfe};
use std::{error::Error, path::Path};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

struct Tables {
    quality: Option<super::wq::report::Report>,
    wat: Table<Wat>,
    soil: Table<Soil>,
    element: Table<Element>,
    events: Table<Event>,
    pass: Table<Pass>,
    peak: Table<Peak>,
    loss: Table<Loss>,
}

/// Simulate each hillslope once and combine the reports in numeric ID order.
pub fn run_parquet(output: &Path, decks: Vec<(i32, &Path)>, write_pass: bool) -> Result<()> {
    run_parquet_with_sources(output, decks, write_pass, false)
}

pub fn run_parquet_with_sources(
    output: &Path,
    decks: Vec<(i32, &Path)>,
    write_pass: bool,
    forest_sources: bool,
) -> Result<()> {
    let jobs = decks
        .into_iter()
        .map(|(id, path)| Ok((id, path, Hillslope::read(path)?, write_pass)))
        .collect::<Result<Vec<_>>>()?;
    batch(output, jobs, Some(forest_sources))
}

/// Each TOML file describes one hillslope and its optional pass.
pub fn run_hillslopes(output: &Path, files: &[String]) -> Result<()> {
    let jobs = files
        .iter()
        .map(|name| {
            let path = Path::new(name);
            let run = Hillslope::read(path)?;
            let pass = run.outputs.pass.is_some();
            Ok((run.hillslope_id, path, run, pass))
        })
        .collect::<Result<Vec<_>>>()?;
    batch(output, jobs, None)
}

fn batch(
    output: &Path,
    mut decks: Vec<(i32, &Path, Hillslope, bool)>,
    forest_sources: Option<bool>,
) -> Result<()> {
    decks.sort_unstable_by_key(|job| job.0);
    if decks.is_empty() || decks[0].0 <= 0 || decks.windows(2).any(|w| w[0].0 == w[1].0) {
        return Err("expected one or more distinct positive hillslope IDs".into());
    }
    let dataset = Dataset::new(output)?;
    let quality = super::wq::report::Report::prepare(
        &dataset,
        decks
            .iter()
            .map(|(id, path, run, pass)| (*id, *path, run, *pass)),
    )?;
    let mut tables = Tables {
        quality,
        wat: Table::new(&dataset)?,
        soil: Table::new(&dataset)?,
        element: Table::new(&dataset)?,
        events: Table::new(&dataset)?,
        pass: Table::new(&dataset)?,
        peak: Table::new(&dataset)?,
        loss: Table::new(&dataset)?,
    };
    for (id, deck, run, write_pass) in decks {
        let mut hill = Hill {
            id,
            tables: &mut tables,
            exported: [0.; 5],
        };
        if write_pass {
            let mut file = dataset.pass_file(id)?;
            super::simulate(
                deck,
                &run,
                None,
                match forest_sources {
                    None => super::pass_mode(&run),
                    Some(true) => Output::ForestPass(id.try_into()?),
                    Some(false) => Output::Pass(id.try_into()?),
                },
                &mut file,
                Some(&mut hill),
            )
        } else {
            super::simulate(
                deck,
                &run,
                None,
                Output::Boundary,
                &mut std::io::sink(),
                Some(&mut hill),
            )
        }
        .map_err(|e| format!("hillslope {id} ({}): {e}", deck.display()))?;
    }
    tables.wat.finish()?;
    tables.soil.finish()?;
    tables.element.finish()?;
    tables.events.finish()?;
    tables.pass.finish()?;
    tables.peak.finish()?;
    tables.loss.finish()?;
    if let Some(report) = tables.quality {
        report.finish()?;
    }
    dataset.publish()
}

pub(super) struct Hill<'a> {
    id: i32,
    tables: &'a mut Tables,
    exported: [f64; 5],
}

pub(super) fn mm(m: f32) -> f64 {
    f64::from(m) * 1000.
}

impl Hill<'_> {
    pub(super) fn chemistry(
        &mut self,
        date: Date,
        sim: &super::wq::Simulation,
        days: &[Daily],
        count: usize,
    ) -> Result<()> {
        let report = self.tables.quality.as_mut().ok_or("missing WQ table")?;
        report.day(self.id, date, sim, days)?;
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
        self.tables.peak.push(Peak {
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
        self.tables.wat.push(Wat {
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
        })?;
        let top = &d.top;
        let adj = erosion::factors(d, soil)?;
        let keff = f64::from(d.ks) * 3.6e6;
        self.tables.soil.push(Soil {
            wepp_id,
            ofe_id: ofe,
            year,
            sim_day_index,
            julian,
            month,
            day_of_month,
            water_year,
            ofe,
            poros: f64::from(top.por) * 100.,
            keff,
            suct: mm(d.suction),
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
        self.tables.element.push(Element {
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
            ki: soil.ki * adj.kiadjf / 1e6,
            kr: soil.kr * adj.kradjf * 1000.,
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
        self.tables.events.push(Event {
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
            self.tables.loss.push(Loss {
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
            2 => "EVENT",
            1 => "SUBEVENT",
            _ => "NO EVENT",
        };
        let surface = f.surface > 0.;
        let [sedcon_1, sedcon_2, sedcon_3, sedcon_4, sedcon_5] = if surface {
            f.classes.map(|mass| mass / f64::from(f.surface))
        } else {
            [0.; 5]
        };
        let [clot, slot, saot, laot, sdot] = if surface { record.fractions } else { [0.; 5] };
        self.tables.pass.push(Pass {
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
        })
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
    pub(super) fn new(
        layers: &[super::soil::Layer],
        frost: Option<&super::frost::PassFrost>,
    ) -> Self {
        let top = &layers[0];
        let mut liquid = 0.;
        let mut frozen = 0.;
        let mut depth = 0.;
        let mut porosity = 0.;
        let mut fc = 0.;
        let mut wp = 0.;
        for (i, l) in layers.iter().enumerate() {
            let thickness = frost.and_then(|f| f.layers.get(i)).map_or(0., |v| v.0);
            let (water, ice) = hbp::water_stores(l.st, l.ice, l.wp, l.dz, thickness);
            liquid += mm(water);
            frozen += mm(ice);
            depth += mm(l.dz);
            porosity += mm(l.por * l.dz);
            fc += mm(l.theta_fc * l.dz);
            wp += mm(l.wp * l.dz);
        }
        let total = liquid + frozen;
        // WATBAL's TSW and saturation refer to the upper 10 cm.
        const SURFACE_M: f32 = 0.1;
        let tsw = mm(top.st + top.wp * SURFACE_M);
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
            saturation: fraction(tsw, mm(top.por * SURFACE_M)),
            tsw,
            tsmf: fraction(total, porosity),
        }
    }
}

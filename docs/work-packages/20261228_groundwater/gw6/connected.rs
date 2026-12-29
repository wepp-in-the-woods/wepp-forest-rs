// Isolated GW6 coupling. All exchange volumes and stores are cubic metres.
use super::*;
use crate::pass_store::PassStore;
use chrono::NaiveDate;
use serde::Deserialize;
use std::path::PathBuf;
use wepp_forest_rs::{groundwater as gw, runfile};
type Result<T> = std::result::Result<T, Box<dyn Error>>;
#[path = "groundwater_reports.rs"]
mod reports;
#[path = "groundwater_restart.rs"]
mod restart;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Definition {
    schema: String,
    pub(super) hydraulics: PathBuf,
    reaches: Vec<Section>,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Section {
    reach_id: usize,
    drainable_depth_m: f64,
    shallow_turnover_days: f64,
    local_return_fraction: f64,
    initial_shallow_fraction: f64,
}
impl Definition {
    pub(super) fn read(path: &Path, n: usize) -> Result<Self> {
        let mut d: Self = toml::from_str(&fs::read_to_string(path)?)?;
        d.reaches.sort_unstable_by_key(|r| r.reach_id);
        if d.schema != "wepp-forest-channel-groundwater-v1"
            || d.reaches.len() != n
            || d.reaches
                .iter()
                .enumerate()
                .any(|(i, r)| r.reach_id != i + 1)
        {
            return Err("expected complete one-based reach table".into());
        }
        d.hydraulics = path.parent().unwrap().join(d.hydraulics);
        Ok(d)
    }
}
pub(super) struct System {
    laws: Vec<gw::Reach>,
    stocks: Vec<gw::Stock>,
    aquifer: gw::Aquifer,
    regional: f64,
    area: f64,
    opening: f64,
    ledger: reports::Table<13>,
    gauge: reports::Table<13>,
    intervals: reports::Table<4>,
    checkpoint: restart::Checkpoint,
}
impl System {
    pub(super) fn new(
        def: Definition,
        channels: &[ChannelState],
        dimensions: &[(f64, f64)],
        passes: &PassStore,
        run: &runfile::Watershed,
        stage: &Path,
        deck: &Path,
        files: &[PathBuf],
        resume: Option<&Path>,
    ) -> Result<Self> {
        let mut hills = vec![false; passes.areas.len()];
        let mut upstream = vec![false; channels.len()];
        let mut laws = Vec::new();
        let mut stocks = Vec::new();
        for ((ch, p), &(l, w)) in channels.iter().zip(def.reaches).zip(dimensions) {
            for id in ch.hills.into_iter().filter(|&i| i > 0) {
                if std::mem::replace(&mut hills[id as usize - 1], true) {
                    return Err("duplicate hill".into());
                }
            }
            for &i in &ch.parents {
                if std::mem::replace(&mut upstream[i], true) {
                    return Err("duplicate tributary".into());
                }
            }
            let law = gw::Reach::new(
                l,
                w,
                p.drainable_depth_m,
                p.shallow_turnover_days,
                p.local_return_fraction,
            )?
            .with_soil_area(ch.water.soil_area())?;
            stocks.push(law.initial(p.initial_shallow_fraction)?);
            laws.push(law);
        }
        if !hills.iter().all(|v| *v)
            || upstream.pop() != Some(false)
            || !upstream.iter().all(|v| *v)
        {
            return Err("expected unique hill assignments and a single terminal reach".into());
        }
        let a = run.inputs.aquifer.as_ref().unwrap();
        let area = passes.catchment();
        let aquifer = gw::Aquifer::new(area, a.recession_per_mm_day)?;
        let regional = aquifer.initial(a.initial_storage_mm)?;
        let dir = stage.join("interchange");
        Ok(Self {
            laws,
            stocks,
            aquifer,
            regional,
            area,
            opening: 0.,
            ledger: reports::Table::new(&dir, "ledger")?,
            gauge: reports::Table::new(&dir, "gauge")?,
            intervals: reports::Table::new(&dir, "interval")?,
            checkpoint: restart::Checkpoint::new(
                stage,
                deck,
                files,
                passes,
                run,
                &def.hydraulics,
                resume,
            )?,
        })
    }
    pub(super) fn open(&mut self, channels: &mut [ChannelState]) -> Result<()> {
        self.opening = self.regional;
        for ((ch, law), &stock) in channels.iter_mut().zip(&self.laws).zip(&self.stocks) {
            ch.water.receiver = Some(law.open(stock)?);
            self.opening += stock.shallow() + stock.pending() + ch.reach.storage + ch.water.stock();
        }
        Ok(())
    }
    pub(super) fn close(
        &mut self,
        channels: &mut [ChannelState],
        passes: &PassStore,
        day: usize,
        results: &[OnceLock<RoutedDay>],
        year: i32,
        j: u16,
        last: bool,
    ) -> Result<()> {
        let date = NaiveDate::from_yo_opt(year, j.into()).ok_or("invalid day")?;
        let stamp = (date - NaiveDate::from_ymd_opt(1970, 1, 1).unwrap()).num_days() as i32;
        let mut balances = Vec::with_capacity(channels.len());
        let mut basin = self.opening;
        for (i, ch) in channels.iter_mut().enumerate() {
            let mut hill = 0.;
            for id in ch.hills.into_iter().filter(|id| *id > 0) {
                let h = passes.get(id as usize - 1, day);
                hill += h.recharge;
                basin += h.loss.runoff + h.loss.lateral + h.recharge;
            }
            let w = &mut ch.water;
            let b = w.receiver.take().unwrap().close(hill)?;
            let s = self.stocks[i];
            let next = b.closing;
            let residual = s.shallow() + hill + b.channel_recharge
                - b.spring
                - b.seepage
                - next.shallow()
                - next.pending();
            self.ledger.push(
                stamp,
                (i + 1) as u32,
                [
                    self.laws[i].capacity(),
                    s.shallow(),
                    s.pending(),
                    hill,
                    b.channel_recharge,
                    b.spring,
                    s.pending(),
                    b.seepage,
                    w.intake,
                    w.returned,
                    next.shallow(),
                    next.pending(),
                    residual,
                ],
                None,
            )?;
            self.stocks[i] = next;
            balances.push(b);
            basin += w.soil_supply
                - w.soil_et
                - w.stock()
                - ch.reach.storage
                - next.shallow()
                - next.pending();
        }
        let a = self.aquifer.advance(self.regional, &balances)?;
        let outlet = results.last().unwrap().get().unwrap();
        // Drainage leaving terminal channel soil has no downstream column.
        basin -= outlet.flux.drainage_m3.iter().sum::<f64>();
        let loads = &outlet.intervals.as_ref().unwrap().load;
        let mut routed = 0.;
        let mut total = 0.;
        let mut classes = [0.; 5];
        let mut flagged = false;
        for (i, gain) in gw::intervals(a.gain).enumerate() {
            let q = 0.5 * f64::from(DT) * (f64::from(outlet.out[i]) + f64::from(outlet.out[i + 1]));
            let kg = loads[i].iter().sum::<f64>();
            flagged |= q + gain == 0. && kg > 0.;
            self.intervals.push(
                stamp,
                (i * STEP_SECONDS) as u32,
                [q, gain, q + gain, kg],
                Some((loads[i], flagged && q + gain == 0. && kg > 0.)),
            )?;
            for (c, m) in classes.iter_mut().zip(loads[i]) {
                *c += m;
            }
            routed += q;
            total += q + gain;
        }
        let peak = f64::from(outlet.peak);
        let residual = self.regional + a.seepage - a.closing - a.gain;
        basin -= total + a.closing;
        self.gauge.push(
            stamp,
            0,
            [
                self.area,
                self.regional,
                a.seepage,
                a.closing,
                residual,
                routed,
                a.gain,
                total,
                peak,
                peak + a.gain / 86400.,
                classes.iter().sum(),
                routed + a.gain - total,
                basin,
            ],
            Some((classes, flagged)),
        )?;
        self.regional = a.closing;
        if last || date.succ_opt().unwrap().year() != year {
            self.checkpoint.boundary(
                date.succ_opt().unwrap(),
                channels,
                &self.laws,
                &mut self.stocks,
                &mut self.regional,
                last,
            )?;
        }
        Ok(())
    }
    pub(super) fn finish(self) -> Result<()> {
        self.checkpoint.finish()?;
        self.ledger.finish()?;
        self.gauge.finish()?;
        self.intervals.finish()
    }
}
use chrono::Datelike;

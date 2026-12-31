// Daily groundwater exchange for recharge watersheds. All exchange volumes and stores are cubic metres.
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
    reaches: Option<Vec<Section>>,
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
        if d.schema != "wepp-forest-channel-groundwater-v2" {
            return Err("expected wepp-forest-channel-groundwater-v2".into());
        }
        if let Some(rows) = &mut d.reaches {
            rows.sort_unstable_by_key(|r| r.reach_id);
            if rows.len() != n || rows.iter().enumerate().any(|(i, r)| r.reach_id != i + 1) {
                return Err("expected complete one-based reach table".into());
            }
        }
        d.hydraulics = path.parent().unwrap().join(d.hydraulics);
        Ok(d)
    }
}
// GW8 reference: preserve the channel footprint allowance on reaches
// without hills, then distribute remaining space by direct recharge area.
// This is effective storage, not a measured depth to bedrock.
const BASIN_DEPTH_M: f64 = 0.100;
const FOOTPRINT_DEPTH_M: f64 = 0.6;
const TURNOVER_DAYS: f64 = 30.;
fn default_sections(geometry: &[(f64, f64)], direct: &[f64]) -> Result<Vec<Section>> {
    let basin = direct.iter().sum::<f64>();
    let area = geometry.iter().map(|(l, w)| l * w).sum::<f64>();
    let extra = BASIN_DEPTH_M * basin - FOOTPRINT_DEPTH_M * area;
    if extra < 0. || basin <= 0. {
        return Err(
            "default groundwater capacity cannot cover channel footprints; supply explicit reaches"
                .into(),
        );
    }
    Ok(geometry
        .iter()
        .zip(direct)
        .enumerate()
        .map(|(i, (&(l, w), &hill))| Section {
            reach_id: i + 1,
            drainable_depth_m: FOOTPRINT_DEPTH_M + extra * (hill / basin) / (l * w),
            shallow_turnover_days: TURNOVER_DAYS,
            local_return_fraction: 1.,
            initial_shallow_fraction: 0.,
        })
        .collect())
}
pub(super) struct System {
    laws: Vec<gw::Reach>,
    stocks: Vec<gw::Stock>,
    deep: f64,
    area: f64,
    opening: f64,
    ledger: reports::Table<13>,
    gauge: reports::Table<11>,
    intervals: reports::Table<3>,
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
        let sections = match def.reaches {
            Some(rows) => rows,
            None => {
                let direct = channels
                    .iter()
                    .map(|ch| {
                        ch.hills
                            .into_iter()
                            .filter(|&i| i > 0)
                            .map(|id| passes.recharge_area(id as usize - 1))
                            .sum()
                    })
                    .collect::<Vec<f64>>();
                default_sections(dimensions, &direct)?
            }
        };
        for ((ch, p), &(l, w)) in channels.iter().zip(sections).zip(dimensions) {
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
        let dir = stage.join("interchange");
        Ok(Self {
            laws,
            stocks,
            deep: 0.,
            area: passes.catchment(),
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
        self.opening = 0.;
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
        // One-way recharge to a terminal deep aquifer, in resolved reach order.
        let mut seepage = 0.;
        let mut correction = 0.;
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
            let add = b.seepage - correction;
            let sum = seepage + add;
            correction = (sum - seepage) - add;
            seepage = sum;
            basin += w.soil_supply
                - w.soil_et
                - w.stock()
                - ch.reach.storage
                - next.shallow()
                - next.pending();
        }
        let closing = self.deep + seepage;
        if !closing.is_finite() {
            return Err("invalid deep aquifer storage".into());
        }
        let outlet = results.last().unwrap().get().unwrap();
        // Drainage leaving terminal channel soil has no downstream column.
        basin -= outlet.flux.drainage_m3.iter().sum::<f64>();
        let loads = &outlet.intervals.as_ref().unwrap().load;
        let mut routed = 0.;
        let mut classes = [0.; 5];
        let mut flagged = false;
        for (i, load) in loads.iter().enumerate() {
            let q = 0.5 * f64::from(DT) * (f64::from(outlet.out[i]) + f64::from(outlet.out[i + 1]));
            let kg = load.iter().sum::<f64>();
            let dry_load = q == 0. && kg > 0.;
            flagged |= dry_load;
            self.intervals.push(
                stamp,
                (i * STEP_SECONDS) as u32,
                [q, q, kg],
                Some((*load, dry_load)),
            )?;
            for (c, m) in classes.iter_mut().zip(load) {
                *c += m;
            }
            routed += q;
        }
        let peak = f64::from(outlet.peak);
        // Count the deep stock change exactly once in the full balance.
        let deep_change = closing - self.deep;
        let residual = seepage - deep_change;
        basin -= routed + deep_change;
        self.gauge.push(
            stamp,
            0,
            [
                self.area,
                self.deep,
                seepage,
                closing,
                residual,
                routed,
                routed,
                peak,
                peak,
                classes.iter().sum(),
                basin,
            ],
            Some((classes, flagged)),
        )?;
        self.deep = closing;
        if last || date.succ_opt().unwrap().year() != year {
            self.checkpoint.boundary(
                date.succ_opt().unwrap(),
                channels,
                &self.laws,
                &mut self.stocks,
                &mut self.deep,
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

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basin_storage_uses_direct_hill_area_and_reserves_confluences() {
        let geom = [(20., 2.), (30., 1.), (60., 1.)];
        let r = default_sections(&geom, &[1000., 3000., 0.]).unwrap();
        let v: Vec<_> = r
            .iter()
            .zip(geom)
            .map(|(p, (l, w))| p.drainable_depth_m * l * w)
            .collect();
        // The allocation converts cubic metres to depth and back.
        for (got, expected) in v.into_iter().zip([104.5, 259.5, 36.]) {
            assert!((got - expected).abs() <= 3. * f64::EPSILON * expected);
        }
        assert!(r.iter().all(|p| p.shallow_turnover_days == 30.
            && p.initial_shallow_fraction == 0.
            && p.local_return_fraction == 1.));
        assert!(default_sections(&geom, &[1., 1., 0.]).is_err());
    }
}

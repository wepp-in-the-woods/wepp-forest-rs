//! Passive hillslope-derived mass. Water storage and net infiltration are
//! available daily. Sediment exchange and parent exports use MC4 intervals.
use super::*;
use crate::pass_store::PassStore;
use wepp_forest_rs::{interchange::Export, runfile::Constituent};

type Mass = [f64; 5];

#[derive(Default, Clone)]
struct Stock {
    dissolved: f64,
    bed: Mass,
    today: Export,
    year: Export,
}

struct ReachLoads {
    stocks: Vec<Stock>,
    discharge: f64,
    opening: f64,
    closing: f64,
    // Reused in topological order for one constituent at a time.
    moving: Box<[Mass; N]>,
    bypass: f64,
}

pub(super) struct Router {
    reaches: Vec<ReachLoads>,
}

// Divide a well-mixed day's mass among the accepted destinations. On a
// closed water budget their sum equals opening storage + inflow. MC4 can
// have a nonzero water residual. Normalizing by the destination sum keeps
// that residual from becoming a pollutant source or sink. Negative net
// transmission is additional channel water with zero pollutant input.
fn mix(mass: f64, out: f64, stored: f64, loss: f64) -> Result<(f64, f64), Box<dyn Error>> {
    let volume = out + stored + loss.max(0.);
    if mass == 0. {
        return Ok((0., 0.));
    }
    if volume <= 0. || !mass.is_finite() || mass < 0. {
        return Err(format!("cannot distribute {mass} kg over {volume} m³").into());
    }
    Ok((mass * (out / volume), mass * (stored / volume)))
}

fn exchange(bed: &mut Mass, incoming: Mass, release: f64, pass: Mass) -> Mass {
    std::array::from_fn(|k| {
        let released = bed[k] * release;
        let moving = incoming[k] + released;
        let exported = moving * pass[k];
        bed[k] = (bed[k] - released) + (moving - exported);
        exported
    })
}

impl Router {
    pub(super) fn new(channels: usize, count: usize) -> Self {
        Self {
            reaches: (0..channels)
                .map(|_| ReachLoads {
                    stocks: vec![Stock::default(); count],
                    discharge: 0.,
                    opening: 0.,
                    closing: 0.,
                    moving: Box::new([[0.; 5]; N]),
                    bypass: 0.,
                })
                .collect(),
        }
    }

    pub(super) fn route(
        &mut self,
        channels: &[ChannelState],
        passes: &PassStore,
        day: usize,
        results: &[OnceLock<RoutedDay>],
    ) -> Result<(), Box<dyn Error>> {
        let panel = &passes.panels[0];
        for (p, chemical) in panel.iter().enumerate() {
            for (i, state) in channels.iter().enumerate() {
                let result = results[i].get().unwrap();
                let history = result.intervals.as_ref().unwrap().history.as_ref().unwrap();
                let (previous, rest) = self.reaches.split_at_mut(i);
                let reach = &mut rest[0];
                let parents = state.parents.iter().map(|&j| &previous[j]);
                let stock = &mut reach.stocks[p];
                let mut water = stock.dissolved;
                let mut base = 0.;
                for parent in parents.clone() {
                    water += parent.stocks[p].today.dissolved;
                    base += parent.bypass;
                }
                let mut local = [[0.; 5]; 24];
                for id in state.hills.into_iter().filter(|&id| id > 0) {
                    let hill = id as usize - 1;
                    let source = &passes.panels[hill][p];
                    let flux = passes.get(hill, day);
                    let v = &flux.loss;
                    let [surface, lateral, groundwater] = source.loads(v.runoff, v.lateral, v.base);
                    water += surface + lateral;
                    base += groundwater;
                    if source.sediment_mg_kg > 0. && !history.splits.is_empty() {
                        let weights = passes.weights(hill, day).unwrap();
                        for (hour, &weight) in local.iter_mut().zip(weights) {
                            if weight == 0. {
                                continue;
                            }
                            let fraction = weight / interval::PER_HOUR as f64;
                            for (x, kg) in hour.iter_mut().zip(flux.classes) {
                                *x += kg * fraction * source.sediment_fraction();
                            }
                        }
                    }
                }
                // The water driver admits all contributing baseflow at once.
                // A bypass at the outlet never entered the routed network.
                reach.bypass = if result.admitted_base > 0. {
                    water += base;
                    0.
                } else {
                    base
                };
                let (dissolved, retained) = mix(
                    water,
                    result.volume.into(),
                    state.reach.storage.into(),
                    result.flux.loss_m3.into(),
                )
                .map_err(|e| format!("reach {} {}: {e}", i + 1, chemical.id))?;
                stock.dissolved = retained;
                let mut particulate = 0.;
                // All IDs use the same active steps. Clear yesterday's steps
                // only once, then overwrite each active step for every ID.
                if p == 0 {
                    reach.moving.fill([0.; 5]);
                }
                for split in &history.splits {
                    let t = split.step;
                    let mut incoming = local[t / interval::PER_HOUR];
                    for parent in parents.clone() {
                        for (mass, kg) in incoming.iter_mut().zip(parent.moving[t]) {
                            *mass += kg;
                        }
                    }
                    let moved = exchange(&mut stock.bed, incoming, split.release, split.pass);
                    reach.moving[t] = moved;
                    particulate += moved.iter().sum::<f64>();
                }
                stock.today = Export {
                    dissolved,
                    particulate,
                };
                stock.year.dissolved += dissolved;
                stock.year.particulate += particulate;
                if p == 0 {
                    reach.discharge += f64::from(result.volume);
                    reach.closing = history.stored_hill();
                }
            }
        }
        Ok(())
    }

    pub(super) fn report(
        &mut self,
        index: usize,
        day: &ChannelDay,
        panel: &[Constituent],
        tables: &mut Watershed,
        year_end: bool,
    ) -> Result<(), Box<dyn Error>> {
        let outlet = index + 1 == self.reaches.len();
        let reach = &mut self.reaches[index];
        if outlet || year_end {
            for (c, stock) in panel.iter().zip(&mut reach.stocks) {
                if outlet {
                    tables.outlet_pollutant(day, &c.id, stock.today)?;
                }
                if year_end {
                    tables.channel_pollutant(
                        day,
                        &c.id,
                        std::mem::take(&mut stock.year),
                        reach.discharge,
                        reach.closing,
                        reach.closing - reach.opening,
                    )?;
                }
            }
        }
        if year_end {
            reach.opening = reach.closing;
            reach.discharge = 0.;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn complete_mixing_handles_storage_dilution_and_transmission() {
        // Day one of the independent two-year fixture, in g and m³.
        let (out, held) = mix(6., 1200., 300., 300.).unwrap();
        assert_eq!((out, held, 6. - out - held), (4., 1., 1.));
        assert_eq!(mix(held, 300., 0., 0.).unwrap(), (1., 0.));
        assert_eq!(mix(0., 0., 0., 0.).unwrap(), (0., 0.));
        assert_eq!(mix(0., 300., 500., -800.).unwrap(), (0., 0.));
        assert_eq!(mix(1., 300., 0., -200.).unwrap(), (1., 0.));
        assert_eq!(mix(1., 0., 0., 300.).unwrap(), (0., 0.));
        assert!(mix(1., 0., 0., 0.).is_err());
    }

    #[test]
    fn deposited_mass_survives_bed_visits_without_new_load() {
        let mut bed = [0.; 5];
        let none = [0.; 5];
        let pulse = [2., 4., 8., 0., 0.];
        let dry = exchange(&mut bed, pulse, 0., none);
        assert_eq!((dry, bed), (none, pulse));
        let moved = exchange(&mut bed, none, 0.5, [1., 0.5, 0., 1., 1.]);
        assert_eq!(moved, [1., 1., 0., 0., 0.]);
        assert_eq!(bed, [1., 3., 8., 0., 0.]);
        assert_eq!(exchange(&mut bed, none, 1., [1.; 5]), [1., 3., 8., 0., 0.]);
        assert_eq!(exchange(&mut bed, none, 1., [1.; 5]), none);
        assert_eq!(bed, none);
    }
}

//! Adapted from wepppyo3 fd01cc0 wepp_interchange/src/totalwatsed.rs
//! (aggregate_pass, aggregate_hill, finish_row and stage_days). See NOTICE.
use super::{schema::Total, *};

// Fixed reference solid densities, kg/m³ in PASS class order. They are
// reporting conventions, independent of the erosion particle properties.
const DENSITY: [f64; 5] = [2600., 2650., 1800., 1600., 2650.];
const MM_PER_M: f64 = 1000.;

#[derive(Default)]
pub(super) struct Daily {
    row: Total,
    moisture: Weighted,
    rain: Weighted,
    snow: Weighted,
}

#[derive(Default)]
struct Weighted {
    value: f64,
    area: f64,
}
impl Weighted {
    fn add(&mut self, value: Option<f64>, area: f64, scale: f64) {
        if let Some(x) = value {
            self.value += x * scale * area;
            self.area += area;
        }
    }
    fn mean(&self, scale: f64) -> Option<f64> {
        (self.area > 0.).then(|| self.value / self.area * scale)
    }
}

// Bind the WAT projection once per batch. The test can supply scalar values
// through the same field list without constructing an Arrow batch.
macro_rules! water_columns {
    ($($field:ident:$name:literal),+) => {
        pub(super) struct Water<T> {
            $($field: T,)+
            latqcc: T,
        }
        impl<T> Water<T> {
            pub(super) fn bind(mut column: impl FnMut(&'static str) -> T) -> Self {
                Self { $($field: column($name),)+ latqcc: column("latqcc") }
            }
        }
        impl Daily {
            pub(super) fn water<T>(
                &mut self, area: f64, terminal: bool, columns: &Water<T>,
                mut get: impl FnMut(&T) -> Result<f64>,
            ) -> Result<()> {
                let r = &mut self.row;
                r.area += area;
                $(r.$field += get(&columns.$field)? * 0.001 * area;)+
                if terminal {
                    r.latqcc += get(&columns.latqcc)? * 0.001 * area;
                }
                Ok(())
            }
        }
    };
}
water_columns!(
    p: "P",
    rm: "RM",
    q: "Q",
    dp: "Dp",
    qofe: "QOFE",
    ep: "Ep",
    es: "Es",
    er: "Er",
    upstrmq: "UpStrmQ",
    subrin: "SubRIn",
    total_soil_water: "Total-Soil Water",
    frozwt: "frozwt",
    snow_water: "Snow-Water",
    tile: "Tile",
    irr: "Irr",
    soilwatertotal: "SoilWaterTotal",
    profiledepth: "ProfileDepth",
    profileporositycap: "ProfilePorosityCap",
    profilefcstore: "ProfileFCStore",
    profilewpstore: "ProfileWPStore",
    interceptionstorage: "InterceptionStorage"
);

impl Daily {
    pub(super) fn pass(
        &mut self,
        date: Date,
        volume: f64,
        lateral: f64,
        det: f64,
        dep: f64,
        classes: [f64; 5],
    ) {
        let r = &mut self.row;
        r.year = date.year;
        r.month = date.month;
        r.day_of_month = date.day_of_month;
        r.water_year = date.water_year;
        r.julian = date.julian;
        r.sim_day_index = date.sim_day_index;
        r.runvol += volume;
        r.sbrunv += lateral;
        r.tdet += det;
        r.tdep += dep;
        for (mass, c) in [
            &mut r.seddep_1,
            &mut r.seddep_2,
            &mut r.seddep_3,
            &mut r.seddep_4,
            &mut r.seddep_5,
        ]
        .into_iter()
        .zip(classes)
        {
            *mass += c * volume;
        }
    }
    pub(super) fn soil(&mut self, area: f64, tsmf: Option<f64>) {
        self.moisture.add(tsmf, area, 1.);
    }
    pub(super) fn element(&mut self, area: f64, rain: Option<f64>, snow: Option<f64>) {
        self.rain.add(rain, area, 0.001);
        self.snow.add(snow, area, 0.001);
    }
    fn finish(self) -> Result<Total> {
        let mut r = self.row;
        if !r.area.is_finite() || r.area <= 0. || r.runvol < 0. {
            return Err("invalid daily area or PASS runoff".into());
        }
        let mass = [r.seddep_1, r.seddep_2, r.seddep_3, r.seddep_4, r.seddep_5];
        r.sed_del = mass.iter().sum();
        if r.runvol > 0. {
            let solids: f64 = mass.into_iter().zip(DENSITY).map(|(m, d)| m / d).sum();
            r.sed_vol_conc = solids / r.runvol;
            r.sed_plus_ash_vol_conc = r.sed_vol_conc;
        }
        let depth = |v: f64| v / r.area * MM_PER_M;
        for value in [
            &mut r.upstrmq,
            &mut r.subrin,
            &mut r.total_soil_water,
            &mut r.frozwt,
            &mut r.snow_water,
            &mut r.tile,
            &mut r.irr,
            &mut r.soilwatertotal,
            &mut r.profiledepth,
            &mut r.profileporositycap,
            &mut r.profilefcstore,
            &mut r.profilewpstore,
            &mut r.interceptionstorage,
        ] {
            *value = depth(*value);
        }
        r.tsmf = self.moisture.mean(1.);
        r.qrain = self.rain.mean(MM_PER_M);
        r.qsnow = self.snow.mean(MM_PER_M);
        r.precipitation = depth(r.p);
        r.rain_plus_melt = depth(r.rm);
        r.percolation = depth(r.dp);
        r.lateral_flow = depth(r.latqcc);
        r.runoff = depth(r.runvol);
        r.transpiration = depth(r.ep);
        r.evaporation = depth(r.es + r.er);
        r.et = depth(r.ep + r.es + r.er);
        Ok(r)
    }
}

pub(super) fn write(
    days: Vec<Daily>,
    gw: Groundwater,
    table: &mut Table<Total>,
    progress: &mut Progress,
) -> Result<()> {
    let count = days.len();
    let mut storage = 0.;
    let mut base = 0.;
    for (index, day) in days.into_iter().enumerate() {
        let mut r = day.finish()?;
        // TotalWatSed3 initializes on day one and books losses only when
        // another day follows. HBP has its own daily recharge and withdrawals.
        if let Groundwater::Linear {
            initial_mm,
            bfcoeff,
            dscoeff,
        } = gw
        {
            if index == 0 {
                storage = initial_mm;
            } else {
                storage = storage - base + r.percolation - storage * dscoeff;
                base = storage * bfcoeff;
            }
            r.reservoir_volume = storage;
            r.baseflow = base;
            if index + 1 < count {
                r.aquifer_losses = storage * dscoeff;
            }
        }
        r.streamflow = r.runoff + r.lateral_flow + r.baseflow;
        table.push(r)?;
        if (index + 1) % BATCH_ROWS == 0 || index + 1 == count {
            progress(json!({"event":"aggregate","table":TOTAL,"rows":index+1}))?;
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn suppressed_pass_is_not_physical_runoff() {
        // Bounded legacy event gate. Current HBP admits small flows. The
        // report must use the supplied PASS volume in either case.
        for (q, runvol) in [
            (1_f64.next_down(), 0.),
            (1., 1.),
            (1_f64.next_up(), 1_f64.next_up()),
        ] {
            let mut balance = AnnualBalance::new(1, vec![1000.]).unwrap();
            let w = Wat {
                wepp_id: 1,
                ofe: 1,
                ofe_id: 1,
                area: 1000.,
                year: 2000,
                month: 2,
                day_of_month: 29,
                julian: 60,
                water_year: 2000,
                sim_day_index: 1,
                q,
                qofe: 5.,
                ..Default::default()
            };
            balance.observe(&w).unwrap();
            let annual = balance.close(1, true).unwrap().unwrap();
            let mut d = Daily::default();
            d.pass(
                Date {
                    year: 2000,
                    month: 2,
                    day_of_month: 29,
                    julian: 60,
                    water_year: 2000,
                    sim_day_index: 1,
                },
                runvol,
                0.,
                2.,
                1.,
                [0.05; 5],
            );
            d.water(w.area, true, &Water::bind(|name| name), |key| {
                Ok(match *key {
                    "Q" => w.q,
                    "QOFE" => w.qofe,
                    _ => 0.,
                })
            })
            .unwrap();
            let r = d.finish().unwrap();
            assert_eq!(annual.q, q);
            assert!((r.runoff - runvol).abs() <= f64::EPSILON);
            assert!((r.q - q).abs() <= f64::EPSILON);
            assert_eq!(
                (r.qofe, r.tdet, r.tdep, r.qrain, r.qsnow),
                (5., 2., 1., None, None)
            );
            let concentration = if runvol == 0. {
                0.
            } else {
                1.159943960651508e-4
            };
            assert!((r.sed_vol_conc - concentration).abs() <= 5. * f64::EPSILON * concentration);
            let expected = 0.25 * runvol;
            assert!((r.sed_del - expected).abs() <= 5. * f64::EPSILON * expected);
        }
    }
}

//! Physical water reduction per WEPPpy ADR-0099 and
//! docs/schemas/hillslope-water-aggregation-contract.md (mofe-water-v2).
use super::*;
use chrono::{Datelike, NaiveDate};

table! { #[derive(serde::Serialize, serde::Deserialize)] Annual, "H.wat.annual.parquet",
    @metadata &[("hillslope_watbal_aggregation", "mofe-water-v2")];
    id: i32 => "wepp_id", "", "Native WEPP hillslope identifier";
    year: i16 => "water_year", "", "Year ending September 30, including partial years";
    area: f64 => "Area", "m^2", "Stationary modeled hillslope footprint";
    p: f64 => "P", "mm", "Accumulated area-weighted precipitation";
    dp: f64 => "Dp", "mm", "Accumulated area-weighted deep percolation";
    q: f64 => "Q", "mm", "Accumulated physical outlet runoff including subthreshold flow";
    lateral: f64 => "latqcc", "mm", "Terminal lateral export over the full hillslope";
    et: f64 => "ET", "mm", "Accumulated plant transpiration plus soil and residue evaporation";
}

impl Date {
    pub(super) fn physical(self) -> Result<NaiveDate> {
        let date = NaiveDate::from_yo_opt(self.year.into(), self.julian.try_into()?)
            .ok_or("invalid Julian day")?;
        if self.month != date.month() as i8
            || self.day_of_month != date.day() as i8
            || i32::from(self.water_year) != date.year() + i32::from(date.month() >= 10)
            || self.sim_day_index <= 0
        {
            return Err("inconsistent physical date".into());
        }
        Ok(date)
    }
}

#[derive(Default)]
struct Day {
    date: Option<Date>,
    last_ofe: usize,
    area: f64,
    local: [f64; 5],
    outlet: Option<(f64, f64)>,
}

pub(crate) struct Balance {
    id: i32,
    areas: Vec<f64>,
    area: f64,
    previous: Option<NaiveDate>,
    day: Day,
    sum: [f64; 5],
}

impl Balance {
    pub(crate) fn new(id: i32, areas: Vec<f64>) -> Result<Self> {
        let area: f64 = areas.iter().sum();
        if areas.is_empty() || !area.is_finite() || areas.iter().any(|x| !x.is_finite() || *x <= 0.)
        {
            return Err("invalid hillslope geometry".into());
        }
        Ok(Self {
            id,
            areas,
            area,
            previous: None,
            day: Day::default(),
            sum: [0.; 5],
        })
    }

    // Observe exactly the typed row handed to the daily writer. The native
    // stream is in increasing flow order. Gaps never redefine the terminal.
    pub(crate) fn observe(&mut self, w: &Wat) -> Result<()> {
        let date = Date {
            year: w.year,
            month: w.month,
            day_of_month: w.day_of_month,
            julian: w.julian,
            water_year: w.water_year,
            sim_day_index: w.sim_day_index,
        };
        let i = usize::try_from(w.ofe_id)?;
        let d = &mut self.day;
        if w.wepp_id != self.id
            || w.ofe != w.ofe_id
            || i <= d.last_ofe
            || self.areas.get(i - 1) != Some(&w.area)
        {
            return Err("duplicate, unordered or inconsistent WAT footprint".into());
        }
        if *d.date.get_or_insert(date) != date {
            return Err("mixed WAT dates".into());
        }
        d.last_ofe = i;
        d.area += w.area;
        for (sum, v) in d.local.iter_mut().zip([w.p, w.dp, w.ep, w.es, w.er]) {
            // Local native NaNs contribute zero with their area represented.
            if !v.is_nan() {
                *sum += v * w.area;
            }
        }
        if i == self.areas.len() {
            d.outlet = Some((w.q, w.latqcc * w.area / self.area));
        }
        Ok(())
    }

    pub(crate) fn close(&mut self, index: usize, last: bool) -> Result<Option<Annual>> {
        let d = std::mem::take(&mut self.day);
        let date = d.date.ok_or("missing WAT day")?;
        let physical = date.physical()?;
        if date.sim_day_index as usize != index
            || self
                .previous
                .is_some_and(|p| p.succ_opt() != Some(physical))
        {
            return Err("nonconsecutive WAT dates".into());
        }
        self.previous = Some(physical);
        let (q, lateral) = d.outlet.ok_or("missing terminal WAT observation")?;
        let [p, dp, ep, es, er] = d.local.map(|x| x / d.area);
        for (sum, value) in self.sum.iter_mut().zip([p, dp, q, lateral, ep + es + er]) {
            *sum += value;
            if !sum.is_finite() {
                return Err("invalid WAT flux or annual overflow".into());
            }
        }
        if !last && (date.month, date.day_of_month) != (9, 30) {
            return Ok(None);
        }
        let [p, dp, q, lateral, et] = std::mem::take(&mut self.sum);
        Ok(Some(Annual {
            id: self.id,
            year: date.water_year,
            area: self.area,
            p,
            dp,
            q,
            lateral,
            et,
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn wat(ofe: i16) -> Wat {
        Wat {
            wepp_id: 1,
            ofe_id: ofe,
            ofe,
            area: if ofe == 1 { 250. } else { 750. },
            year: 2000,
            julian: 274,
            month: 9,
            day_of_month: 30,
            water_year: 2000,
            sim_day_index: 1,
            p: if ofe == 1 { 4. } else { 12. },
            q: 8.,
            qofe: 99.,
            latqcc: 6.,
            dp: 7.,
            ep: 2.,
            es: 2.,
            er: 1.,
            ..Wat::default()
        }
    }
    fn start() -> Balance {
        Balance::new(1, vec![250., 750.]).unwrap()
    }

    #[test]
    fn unequal_areas_partial_years_sparse_upstream_and_local_missing() {
        let mut balance = start();
        let mut top = wat(1);
        top.q = f64::NAN;
        top.latqcc = 90.;
        balance.observe(&top).unwrap();
        balance.observe(&wat(2)).unwrap();
        let r = balance.close(1, false).unwrap().unwrap();
        assert_eq!(
            (r.year, r.area, r.p, r.q, r.lateral, r.dp, r.et),
            (2000, 1000., 10., 8., 4.5, 7., 5.)
        );
        let mut next = wat(2);
        next.julian += 1;
        next.sim_day_index += 1;
        next.month = 10;
        next.day_of_month = 1;
        next.water_year += 1;
        next.es = f64::NAN;
        balance.observe(&next).unwrap();
        let r = balance.close(2, true).unwrap().unwrap();
        assert_eq!(
            (r.year, r.area, r.p, r.q, r.lateral, r.et),
            (2001, 1000., 12., 8., 4.5, 3.)
        );
    }

    #[test]
    fn geometry_dates_duplicates_outlet_and_overflow_fail_closed() {
        for area in [0., -1., f64::INFINITY, f64::NAN, f64::MAX] {
            assert!(Balance::new(1, vec![area, area]).is_err());
        }
        let mut b = start();
        b.observe(&wat(1)).unwrap();
        assert!(b.observe(&wat(1)).is_err());
        assert!(b.close(1, true).is_err());
        for change in [
            |w: &mut Wat| w.area += 1.,
            |w: &mut Wat| w.julian = 367,
            |w: &mut Wat| w.water_year += 1,
            |w: &mut Wat| w.sim_day_index = 2,
            |w: &mut Wat| w.q = f64::NAN,
            |w: &mut Wat| w.latqcc = f64::INFINITY,
            |w: &mut Wat| w.es = f64::INFINITY,
            |w: &mut Wat| w.p = f64::MAX,
        ] {
            let mut w = wat(2);
            change(&mut w);
            let mut b = start();
            assert!(b.observe(&w).and_then(|_| b.close(1, true)).is_err());
        }
    }
}

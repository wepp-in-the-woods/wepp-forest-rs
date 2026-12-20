//! One sequential pass per native input. PASS establishes the common physical
//! calendar. WAT establishes stationary areas for the soil and sparse event
//! joins. Only daily totals, hill geometry and one Arrow batch stay resident.
use super::{
    daily::{Daily, Water},
    *,
};
use arrow_array::{Array, PrimitiveArray, cast::AsArray, types::*};
use chrono::NaiveDate;
use parquet::arrow::{ProjectionMask, arrow_reader::ParquetRecordBatchReaderBuilder};

// The full native schema is checked before projection. Bind typed columns
// outside the row loop, retaining per-value checks only for selected rows.
struct Column<'a, T: ArrowPrimitiveType> {
    data: &'a PrimitiveArray<T>,
    name: &'static str,
}
impl<'a, T: ArrowPrimitiveType> Column<'a, T> {
    fn bind(batch: &'a RecordBatch, name: &'static str) -> Self {
        Self {
            data: batch.column_by_name(name).unwrap().as_primitive::<T>(),
            name,
        }
    }
    fn required(&self, row: usize) -> Result<T::Native> {
        if self.data.is_null(row) {
            return Err(format!("missing {}", self.name).into());
        }
        Ok(self.data.value(row))
    }
}
impl Column<'_, Float64Type> {
    fn optional(&self, row: usize) -> Result<Option<f64>> {
        if self.data.is_null(row) {
            return Ok(None);
        }
        self.value(row).map(Some)
    }
    fn value(&self, row: usize) -> Result<f64> {
        let v = self.required(row)?;
        if !v.is_finite() {
            return Err(format!("nonfinite {}", self.name).into());
        }
        Ok(v)
    }
}
const PASS: [&str; 9] = [
    "runvol", "sbrunv", "tdet", "tdep", "sedcon_1", "sedcon_2", "sedcon_3", "sedcon_4", "sedcon_5",
];

struct History<'a> {
    hills: &'a BTreeMap<i32, &'a HillSource>,
    selected: &'a BTreeSet<i32>,
    calendar: Calendar,
    days: Vec<Daily>,
    areas: BTreeMap<i32, Vec<f64>>,
}

#[derive(PartialEq, Clone, Copy)]
enum Kind {
    Pass,
    Wat,
    Soil,
    Element,
}

// The first selected PASS history supplies the physical calendar. Subsequent
// dense rows compare all fields directly instead of converting dates again.
// Sparse ELEMENT has no simulation index, so it still needs a date lookup.
#[derive(Default)]
struct Calendar {
    origin: Option<NaiveDate>,
    dates: Vec<Date>,
}
impl Calendar {
    fn index(&mut self, kind: Kind, date: &mut Date) -> Result<usize> {
        if kind == Kind::Element {
            let origin = self.origin.ok_or("missing PASS calendar")?;
            date.sim_day_index = i32::try_from((date.physical()? - origin).num_days() + 1)?;
        }
        let index = usize::try_from(date.sim_day_index)?
            .checked_sub(1)
            .ok_or("invalid daily index")?;
        if kind == Kind::Pass && index == self.dates.len() {
            let physical = date.physical()?;
            let origin = *self.origin.get_or_insert(physical);
            if (physical - origin).num_days() != index as i64 {
                return Err(format!("inconsistent PASS calendar at {physical}").into());
            }
            self.dates.push(*date);
        } else if self.dates.get(index) != Some(date) {
            return Err(
                format!("mismatched date for simulation day {}", date.sim_day_index).into(),
            );
        }
        Ok(index)
    }
}

impl Kind {
    fn projection(self, builder: &ParquetRecordBatchReaderBuilder<File>) -> ProjectionMask {
        let needed = |name: &str| match name {
            "wepp_id" | "year" | "julian" | "month" | "day_of_month" | "water_year"
            | "sim_day_index" | "ofe_id" | "OFE" => true,
            _ => match self {
                Kind::Pass => PASS.contains(&name),
                Kind::Wat => true,
                Kind::Soil => name == "TSMF",
                Kind::Element => matches!(name, "QRain" | "QSnow"),
            },
        };
        let indices = builder
            .schema()
            .fields()
            .iter()
            .enumerate()
            .filter_map(|(i, f)| needed(f.name()).then_some(i));
        ProjectionMask::roots(builder.parquet_schema(), indices)
    }
}

impl History<'_> {
    fn scan<R: Row>(&mut self, inputs: &Inputs, kind: Kind, progress: &mut Progress) -> Result<()> {
        let builder =
            ParquetRecordBatchReaderBuilder::try_new(inputs.sources[R::FILE].file.try_clone()?)?;
        let schema = builder.schema();
        if schema
            .fields()
            .iter()
            .map(|f| f.as_ref())
            .ne(R::fields().iter())
            || schema.metadata().get("dataset_version").map(String::as_str) != Some("1.2")
            || schema.metadata().get("schema_version").map(String::as_str) != Some("1")
        {
            return Err(format!("incompatible source {}", R::FILE).into());
        }
        let mask = kind.projection(&builder);
        let mut previous = None;
        let mut rows = 0;
        let mut observed = 0;
        for batch in builder
            .with_projection(mask)
            .with_batch_size(BATCH_ROWS)
            .build()?
        {
            let batch = batch?;
            let ids = batch
                .column_by_name("wepp_id")
                .unwrap()
                .as_primitive::<Int32Type>();
            let i16s = |name| Column::<Int16Type>::bind(&batch, name);
            let years = i16s("year");
            let julian = i16s("julian");
            let months = Column::<Int8Type>::bind(&batch, "month");
            let days = Column::<Int8Type>::bind(&batch, "day_of_month");
            let water_years = i16s("water_year");
            let planes = (kind != Kind::Pass).then(|| (i16s("ofe_id"), i16s("OFE")));
            let day_indices =
                (kind != Kind::Element).then(|| Column::<Int32Type>::bind(&batch, "sim_day_index"));
            let float = |name| Column::<Float64Type>::bind(&batch, name);
            let pass = (kind == Kind::Pass).then(|| PASS.map(float));
            let water = (kind == Kind::Wat).then(|| (float("Area"), Water::bind(float)));
            let soil = (kind == Kind::Soil).then(|| float("TSMF"));
            let element = (kind == Kind::Element).then(|| (float("QRain"), float("QSnow")));
            // Native tables are ordered by hill. A run may cross a batch
            // boundary, so order and area history still live outside this loop.
            if ids.null_count() != 0 {
                return Err("missing wepp_id".into());
            }
            let mut end = 0;
            for group in ids.values().chunk_by(|a, b| a == b) {
                let id = group[0];
                let start = end;
                end += group.len();
                if !self.selected.contains(&id) {
                    continue;
                }
                let h = self.hills[&id];
                let areas = self.areas.entry(id).or_default();
                for row in start..end {
                    let ofe = if let Some((ofes, aliases)) = &planes {
                        let o = ofes.required(row)?;
                        if o <= 0 || o as usize > h.ofes || aliases.required(row)? != o {
                            return Err("invalid source OFE".into());
                        }
                        o as usize
                    } else {
                        1
                    };
                    let mut date = Date {
                        year: years.required(row)?,
                        sim_day_index: day_indices.as_ref().map_or(Ok(1), |i| i.required(row))?,
                        julian: julian.required(row)?,
                        month: months.required(row)?,
                        day_of_month: days.required(row)?,
                        water_year: water_years.required(row)?,
                    };
                    let index = self.calendar.index(kind, &mut date)?;
                    if index >= h.days || previous.is_some_and(|p| p >= (id, index, ofe)) {
                        return Err(format!(
                            "duplicate, unordered or out of range at hill {id} day {} OFE {ofe}",
                            date.sim_day_index
                        )
                        .into());
                    }
                    if index == self.days.len() {
                        self.days.push(Daily::default());
                    }
                    previous = Some((id, index, ofe));
                    observed += 1;
                    let day = &mut self.days[index];
                    if let Some([volume, lateral, det, dep, c1, c2, c3, c4, c5]) = &pass {
                        day.pass(
                            date,
                            volume.value(row)?,
                            lateral.value(row)?,
                            det.value(row)?,
                            dep.value(row)?,
                            [
                                c1.value(row)?,
                                c2.value(row)?,
                                c3.value(row)?,
                                c4.value(row)?,
                                c5.value(row)?,
                            ],
                        );
                    } else if let Some((area, columns)) = &water {
                        let area = area.value(row)?;
                        if index == 0 {
                            areas.push(area);
                        }
                        if area <= 0. || areas.get(ofe - 1) != Some(&area) {
                            return Err("invalid or changing WAT area".into());
                        }
                        day.water(area, ofe == h.ofes, columns, |column| column.value(row))?;
                    } else if let Some(tsmf) = &soil {
                        day.soil(areas[ofe - 1], tsmf.optional(row)?);
                    } else if let Some((rain, snow)) = &element {
                        day.element(areas[ofe - 1], rain.optional(row)?, snow.optional(row)?);
                    }
                }
            }
            rows += batch.num_rows();
            progress(json!({"event":"aggregate","table":R::FILE,"rows":rows}))?;
        }
        // Strict order and bounded keys plus cardinality imply a complete
        // rectangle. ELEMENT intentionally contains only observed events.
        if kind != Kind::Element {
            let mut expected = 0usize;
            for id in self.selected {
                let h = self.hills[id];
                let width = if kind == Kind::Pass { 1 } else { h.ofes };
                expected = expected
                    .checked_add(h.days.checked_mul(width).ok_or("source size overflow")?)
                    .ok_or("source size overflow")?;
            }
            if observed != expected {
                return Err(format!("incomplete {}: {observed} of {expected}", R::FILE).into());
            }
        }
        Ok(())
    }
}
pub(super) fn reduce(
    inputs: &Inputs,
    hills: &BTreeMap<i32, &HillSource>,
    selected: &BTreeSet<i32>,
    progress: &mut Progress,
) -> Result<Vec<Daily>> {
    let mut history = History {
        hills,
        selected,
        calendar: Calendar::default(),
        days: Vec::new(),
        areas: BTreeMap::new(),
    };
    history.scan::<Pass>(inputs, Kind::Pass, progress)?;
    history.scan::<Wat>(inputs, Kind::Wat, progress)?;
    history.scan::<Soil>(inputs, Kind::Soil, progress)?;
    history.scan::<Element>(inputs, Kind::Element, progress)?;
    Ok(history.days)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dense_and_sparse_observations_must_match_pass_dates() {
        let mut calendar = Calendar::default();
        let mut leap = Date {
            year: 2000,
            month: 2,
            day_of_month: 29,
            julian: 60,
            water_year: 2000,
            sim_day_index: 1,
        };
        let mut march = Date {
            month: 3,
            day_of_month: 1,
            julian: 61,
            sim_day_index: 2,
            ..leap
        };
        assert_eq!(calendar.index(Kind::Pass, &mut leap).unwrap(), 0);
        assert_eq!(calendar.index(Kind::Pass, &mut march).unwrap(), 1);
        let mut event = Date {
            sim_day_index: 1,
            ..march
        };
        assert_eq!(calendar.index(Kind::Element, &mut event).unwrap(), 1);
        assert!(
            calendar
                .index(
                    Kind::Wat,
                    &mut Date {
                        sim_day_index: 1,
                        ..march
                    }
                )
                .is_err()
        );
        assert!(
            calendar
                .index(
                    Kind::Soil,
                    &mut Date {
                        water_year: 2001,
                        ..march
                    }
                )
                .is_err()
        );
        assert!(
            calendar
                .index(
                    Kind::Pass,
                    &mut Date {
                        julian: 63,
                        day_of_month: 3,
                        sim_day_index: 3,
                        ..march
                    }
                )
                .is_err()
        );
    }
}

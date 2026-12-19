//! One sequential pass per native input. PASS establishes the common physical
//! calendar. WAT establishes stationary areas for the soil and sparse event
//! joins. Only daily totals, hill geometry and one Arrow batch stay resident.
use super::{daily::Daily, *};
use arrow_array::{Array, cast::AsArray, types::*};
use chrono::NaiveDate;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;

struct Input<'a> {
    batch: &'a RecordBatch,
    row: usize,
}
impl Input<'_> {
    fn column(&self, name: &str) -> &ArrayRef {
        // The full ordered native schema was checked before decoding.
        self.batch.column_by_name(name).unwrap()
    }
    fn required<T: ArrowPrimitiveType>(&self, name: &str) -> Result<T::Native> {
        let col = self.column(name).as_primitive::<T>();
        if col.is_null(self.row) {
            return Err(format!("missing {name}").into());
        }
        Ok(col.value(self.row))
    }
    fn optional(&self, name: &str) -> Result<Option<f64>> {
        if self.column(name).is_null(self.row) {
            return Ok(None);
        }
        self.value(name).map(Some)
    }
    fn value(&self, name: &str) -> Result<f64> {
        let v = self.required::<Float64Type>(name)?;
        if !v.is_finite() {
            return Err(format!("nonfinite {name}").into());
        }
        Ok(v)
    }
    fn date(&self, index: i32) -> Result<Date> {
        Ok(Date {
            year: self.required::<Int16Type>("year")?,
            sim_day_index: index,
            julian: self.required::<Int16Type>("julian")?,
            month: self.required::<Int8Type>("month")?,
            day_of_month: self.required::<Int8Type>("day_of_month")?,
            water_year: self.required::<Int16Type>("water_year")?,
        })
    }
}

struct History<'a> {
    hills: &'a BTreeMap<i32, &'a HillSource>,
    selected: &'a BTreeSet<i32>,
    origin: Option<NaiveDate>,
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

impl History<'_> {
    fn scan<R: Row>(&mut self, dir: &Path, kind: Kind, progress: &mut Progress) -> Result<()> {
        let builder = ParquetRecordBatchReaderBuilder::try_new(regular(&dir.join(R::FILE))?)?;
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
        let mut previous = None;
        let mut rows = 0;
        let mut observed = 0;
        for batch in builder.with_batch_size(BATCH_ROWS).build()? {
            let batch = batch?;
            for row in 0..batch.num_rows() {
                let input = Input { batch: &batch, row };
                let id = input.required::<Int32Type>("wepp_id")?;
                if !self.selected.contains(&id) {
                    continue;
                }
                let h = self.hills[&id];
                let ofe = if kind == Kind::Pass {
                    1
                } else {
                    let o = input.required::<Int16Type>("ofe_id")?;
                    if o <= 0 || o as usize > h.ofes || input.required::<Int16Type>("OFE")? != o {
                        return Err("invalid source OFE".into());
                    }
                    o as usize
                };
                let mut date = input.date(if kind == Kind::Element {
                    1
                } else {
                    input.required::<Int32Type>("sim_day_index")?
                })?;
                let physical = date.physical()?;
                let origin = *self.origin.get_or_insert(physical);
                let index = usize::try_from((physical - origin).num_days())?;
                if kind == Kind::Element {
                    date.sim_day_index = i32::try_from(index + 1)?;
                }
                if index >= h.days
                    || index + 1 != date.sim_day_index as usize
                    || previous.is_some_and(|p| p >= (id, index, ofe))
                {
                    return Err(format!(
                        "duplicate, unordered or mismatched date at hill {id} {physical} OFE {ofe}"
                    )
                    .into());
                }
                previous = Some((id, index, ofe));
                observed += 1;
                if index == self.days.len() {
                    self.days.push(Daily::default());
                }
                let day = self.days.get_mut(index).ok_or("missing daily history")?;
                let get = |name: &str| input.value(name);
                match kind {
                    Kind::Pass => day.pass(
                        date,
                        get("runvol")?,
                        get("sbrunv")?,
                        get("tdet")?,
                        get("tdep")?,
                        [
                            get("sedcon_1")?,
                            get("sedcon_2")?,
                            get("sedcon_3")?,
                            get("sedcon_4")?,
                            get("sedcon_5")?,
                        ],
                    ),
                    Kind::Wat => {
                        let area = get("Area")?;
                        let areas = self.areas.entry(id).or_default();
                        if index == 0 {
                            areas.push(area);
                        }
                        if area <= 0. || areas.get(ofe - 1) != Some(&area) {
                            return Err("invalid or changing WAT area".into());
                        }
                        day.water(area, ofe == h.ofes, get)?;
                    }
                    Kind::Soil => day.soil(self.areas[&id][ofe - 1], input.optional("TSMF")?),
                    Kind::Element => day.element(
                        self.areas[&id][ofe - 1],
                        input.optional("QRain")?,
                        input.optional("QSnow")?,
                    ),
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
    dir: &Path,
    hills: &BTreeMap<i32, &HillSource>,
    selected: &BTreeSet<i32>,
    progress: &mut Progress,
) -> Result<Vec<Daily>> {
    let mut history = History {
        hills,
        selected,
        origin: None,
        days: Vec::new(),
        areas: BTreeMap::new(),
    };
    history.scan::<Pass>(dir, Kind::Pass, progress)?;
    history.scan::<Wat>(dir, Kind::Wat, progress)?;
    history.scan::<Soil>(dir, Kind::Soil, progress)?;
    history.scan::<Element>(dir, Kind::Element, progress)?;
    Ok(history.days)
}

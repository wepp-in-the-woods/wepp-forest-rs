//! GW2 daily projection. Write one bounded row group per worker directly
//! into the batch's private stage. Only physical dates reach this writer.
use super::{Dataset, Date, Result, hbp};
use arrow_array::{
    Date32Array, Float64Array, RecordBatch, UInt8Array, UInt32Array,
    builder::{FixedSizeListBuilder, Float64Builder},
};
use arrow_schema::{DataType, Field, Schema};
use chrono::NaiveDate;
use parquet::arrow::ArrowWriter;
use std::{fs::File, sync::Arc};

struct Row {
    date: i32,
    kind: u8,
    water: [f64; 4],
    classes: [f64; 5],
}

pub(super) struct Projection {
    writer: ArrowWriter<File>,
    schema: Arc<Schema>,
    id: u32,
    rows: Vec<Row>,
}

pub(super) fn name(id: i32) -> String {
    format!("H{id}.recharge.parquet")
}

fn element() -> Arc<Field> {
    Arc::new(Field::new("element", DataType::Float64, false))
}

impl Projection {
    pub(super) fn new(dataset: &Dataset, id: i32) -> Result<Self> {
        let file = File::create_new(dataset.staged().join(name(id)))?;
        let mut fields = vec![
            Field::new("hillslope_id", DataType::UInt32, false),
            Field::new("date", DataType::Date32, false),
            Field::new("kind", DataType::UInt8, false),
        ];
        for key in [
            "surface_m3",
            "lateral_m3",
            "tile_m3",
            "bottom_drainage_m3",
            "sediment_kg",
        ] {
            fields.push(Field::new(key, DataType::Float64, false));
        }
        fields.push(Field::new(
            "class_kg",
            DataType::FixedSizeList(element(), 5),
            false,
        ));
        let schema = Schema::new_with_metadata(
            fields,
            std::collections::HashMap::from([(
                "schema".to_owned(),
                "wepp-forest-hill-recharge-v1".to_owned(),
            )]),
        );
        let schema = Arc::new(schema);
        let writer = ArrowWriter::try_new(file, schema.clone(), None)?;
        Ok(Self {
            writer,
            schema,
            id: id.try_into()?,
            rows: Vec::new(),
        })
    }

    pub(super) fn push(&mut self, date: Date, record: &hbp::Record) -> Result<()> {
        let [surface, lateral, tile] =
            [record.flux.surface, record.flux.lateral, record.tile_volume].map(hbp::pass_value);
        let mut classes = [0.; 5];
        if surface > 0. {
            for bins in record
                .flux
                .intervals
                .as_ref()
                .ok_or("missing interval arrivals")?
                .iter()
            {
                for (mass, kg) in classes.iter_mut().zip(&bins[1..]) {
                    *mass += kg;
                }
            }
        }
        let day = NaiveDate::from_yo_opt(date.year.into(), date.julian.try_into()?)
            .ok_or("invalid recharge date")?;
        self.rows.push(Row {
            date: (day - NaiveDate::from_ymd_opt(1970, 1, 1).unwrap())
                .num_days()
                .try_into()?,
            kind: hbp::event_kind(surface > 0., lateral > 0. || tile > 0.),
            water: [surface, lateral, tile, record.bottom_drainage_m3],
            classes,
        });
        if self.rows.len() == crate::interchange::BATCH_ROWS {
            self.flush()?;
        }
        Ok(())
    }

    fn flush(&mut self) -> Result<()> {
        let r = &self.rows;
        if r.is_empty() {
            return Ok(());
        }
        let mut arrays: Vec<arrow_array::ArrayRef> = vec![
            Arc::new(UInt32Array::from(vec![self.id; r.len()])),
            Arc::new(Date32Array::from_iter_values(r.iter().map(|row| row.date))),
            Arc::new(UInt8Array::from_iter_values(r.iter().map(|row| row.kind))),
        ];
        for j in 0..4 {
            arrays.push(Arc::new(Float64Array::from_iter_values(
                r.iter().map(|row| row.water[j]),
            )));
        }
        arrays.push(Arc::new(Float64Array::from_iter_values(
            r.iter().map(|row| row.classes.iter().sum::<f64>()),
        )));
        let mut classes = FixedSizeListBuilder::new(Float64Builder::new(), 5).with_field(element());
        for row in r {
            classes.values().append_slice(&row.classes);
            classes.append(true);
        }
        arrays.push(Arc::new(classes.finish()));
        self.writer
            .write(&RecordBatch::try_new(self.schema.clone(), arrays)?)?;
        self.writer.flush()?;
        self.rows.clear();
        Ok(())
    }

    pub(super) fn finish(mut self) -> Result<()> {
        self.flush()?;
        self.writer.close()?;
        Ok(())
    }
}

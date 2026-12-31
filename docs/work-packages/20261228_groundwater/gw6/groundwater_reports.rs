// Bounded Arrow batches. Schema order and names come from the frozen GW2 contract.
use super::*;
use arrow_array::{
    ArrayRef, BooleanArray, Date32Array, Float64Array, RecordBatch, UInt32Array,
    builder::{FixedSizeListBuilder, Float64Builder},
};
use arrow_schema::{DataType, Field, Schema};
use parquet::arrow::ArrowWriter;
use std::sync::Arc;
struct Row<const K: usize> {
    date: i32,
    index: u32,
    water: [f64; K],
    load: Option<([f64; 5], bool)>,
}
pub(super) struct Table<const K: usize> {
    sink: ArrowWriter<fs::File>,
    schema: Arc<Schema>,
    rows: Vec<Row<K>>,
    gauge: bool,
}
fn item() -> Arc<Field> {
    Arc::new(Field::new("element", DataType::Float64, false))
}
impl<const K: usize> Table<K> {
    pub(super) fn new(dir: &Path, role: &str) -> Result<Self> {
        let tables: serde_json::Value = serde_json::from_str(include_str!(
            "../docs/work-packages/20261228_groundwater/gw2/interfaces.json"
        ))?;
        let ids: serde_json::Value = serde_json::from_str(include_str!(
            "../docs/work-packages/20261228_groundwater/gw2/ids.json"
        ))?;
        let table = &tables["tables"][role];
        let fields = table["fields"]
            .as_array()
            .unwrap()
            .iter()
            .map(|pair| {
                let ty = pair[1].as_str().unwrap();
                let dt = match ty {
                    "u32" => DataType::UInt32,
                    "f64" | "f64?" => DataType::Float64,
                    "date32" => DataType::Date32,
                    "bool" => DataType::Boolean,
                    "f64[5]" => DataType::FixedSizeList(item(), 5),
                    _ => unreachable!(),
                };
                Field::new(pair[0].as_str().unwrap(), dt, ty.ends_with('?'))
            })
            .collect::<Vec<_>>();
        let schema = Arc::new(Schema::new_with_metadata(
            fields,
            std::collections::HashMap::from([(
                "schema".into(),
                ids[role].as_str().unwrap().into(),
            )]),
        ));
        let file = fs::File::create_new(dir.join(table["file"].as_str().unwrap()))?;
        let sink = ArrowWriter::try_new(file, schema.clone(), None)?;
        Ok(Self {
            sink,
            schema,
            rows: Vec::new(),
            gauge: role == "gauge",
        })
    }
    pub(super) fn push(
        &mut self,
        date: i32,
        index: u32,
        water: [f64; K],
        load: Option<([f64; 5], bool)>,
    ) -> Result<()> {
        self.rows.push(Row {
            date,
            index,
            water,
            load,
        });
        if self.rows.len() == 8192 {
            self.flush()?;
        }
        Ok(())
    }
    fn flush(&mut self) -> Result<()> {
        let r = &self.rows;
        if r.is_empty() {
            return Ok(());
        }
        let mut arrays: Vec<ArrayRef> = vec![Arc::new(Date32Array::from_iter_values(
            r.iter().map(|a| a.date),
        ))];
        if !self.gauge {
            arrays.push(Arc::new(UInt32Array::from_iter_values(
                r.iter().map(|a| a.index),
            )));
        }
        let field = |i: usize| -> ArrayRef {
            Arc::new(Float64Array::from_iter_values(r.iter().map(|a| a.water[i])))
        };
        let scalars = if self.gauge { K - 2 } else { K };
        arrays.extend((0..scalars).map(field));
        if r[0].load.is_some() {
            let mut classes =
                FixedSizeListBuilder::new(Float64Builder::new(), 5).with_field(item());
            let mut concentration = Float64Builder::new();
            for a in r {
                classes.values().append_slice(&a.load.unwrap().0);
                classes.append(true);
                let volume = a.water[if self.gauge { 7 } else { 2 }];
                if volume > 0. {
                    concentration.append_value(1000. * a.water[scalars - 1] / volume)
                } else {
                    concentration.append_null()
                }
            }
            arrays.push(Arc::new(classes.finish()));
            arrays.push(Arc::new(concentration.finish()));
            arrays.push(Arc::new(BooleanArray::from_iter(
                r.iter().map(|a| Some(a.load.unwrap().1)),
            )));
        }
        arrays.extend((scalars..K).map(field));
        self.sink
            .write(&RecordBatch::try_new(self.schema.clone(), arrays)?)?;
        self.rows.clear();
        Ok(())
    }
    pub(super) fn finish(mut self) -> Result<()> {
        self.flush()?;
        self.sink.close()?;
        Ok(())
    }
}

//! Direct WEPPpy interchange. Each report owns a bounded batch and Parquet
//! writer. No text reports, Python interpreter or native extension are needed.
use arrow_array::{
    ArrayRef, Float64Array, Int8Array, Int16Array, Int32Array, RecordBatch, StringArray,
};
use arrow_schema::{DataType, Field, Schema, SchemaRef};
use parquet::{arrow::ArrowWriter, basic::Compression, file::properties::WriterProperties};
use std::{
    error::Error,
    fs::{self, File},
    path::Path,
    sync::Arc,
};

type Result<T> = std::result::Result<T, Box<dyn Error>>;
const MANIFEST: &str = "interchange_version.json";
// Same representation as WEPPpy versioning.write_version_manifest.
const VERSION: &str = r#"{
  "major": 1,
  "minor": 2,
  "version": "1.2"
}"#;

// Keep file creation outside the simulation. On a fresh run publish the
// directory by rename. Allow the other driver to add disjoint tables later.
pub(crate) struct Dataset<'a> {
    output: &'a Path,
    stage: tempfile::TempDir,
}

impl<'a> Dataset<'a> {
    pub(crate) fn new(output: &'a Path) -> Result<Self> {
        fs::create_dir_all(output)?;
        let stage = tempfile::Builder::new()
            .prefix(".interchange-")
            .tempdir_in(output)?;
        fs::create_dir(stage.path().join("interchange"))?;
        Ok(Self { output, stage })
    }

    pub(crate) fn pass_file(&self, id: i32) -> Result<File> {
        Ok(File::create_new(
            self.stage.path().join(format!("H{id}.hbp")),
        )?)
    }

    pub(crate) fn publish(self) -> Result<()> {
        let target = self.output.join("interchange");
        let staged = self.stage.path().join("interchange");
        let extend = target.try_exists()? && fs::read_dir(&target)?.next().is_some();
        if extend {
            if fs::read_to_string(target.join(MANIFEST))? != VERSION {
                return Err("expected a WEPPpy interchange 1.2 directory".into());
            }
        } else {
            fs::write(staged.join(MANIFEST), VERSION)?;
        }
        let mut published = Vec::new();
        let result = (|| -> Result<()> {
            // HBP files sit alongside interchange. Use hard links for
            // no-clobber publication when adding files to an existing directory.
            for (source, dest) in [
                (self.stage.path(), self.output),
                (&staged, target.as_path()),
            ] {
                if source == staged && !extend {
                    fs::rename(&staged, &target)?;
                    break;
                }
                for entry in fs::read_dir(source)? {
                    let entry = entry?;
                    if !entry.file_type()?.is_file() {
                        continue;
                    }
                    let path = dest.join(entry.file_name());
                    fs::hard_link(entry.path(), &path)
                        .map_err(|e| format!("cannot publish {}: {e}", path.display()))?;
                    published.push(path);
                }
            }
            Ok(())
        })();
        if let Err(error) = result {
            for file in published {
                let _ = fs::remove_file(file);
            }
            return Err(error);
        }
        Ok(())
    }
}

trait Column: Clone {
    const NULLABLE: bool = false;
    const TYPE: DataType;
    fn array(values: impl Iterator<Item = Self>) -> ArrayRef;
}
macro_rules! column {
    ($ty:ty, $kind:ident, $array:ty) => {
        impl Column for $ty {
            const TYPE: DataType = DataType::$kind;
            fn array(values: impl Iterator<Item = Self>) -> ArrayRef {
                Arc::new(<$array>::from(values.collect::<Vec<_>>()))
            }
        }
    };
}
column!(i8, Int8, Int8Array);
column!(i16, Int16, Int16Array);
column!(i32, Int32, Int32Array);
column!(f64, Float64, Float64Array);
impl Column for Option<f64> {
    const NULLABLE: bool = true;
    const TYPE: DataType = DataType::Float64;
    fn array(values: impl Iterator<Item = Self>) -> ArrayRef {
        Arc::new(Float64Array::from_iter(values))
    }
}
column!(String, Utf8, StringArray);
column!(&'static str, Utf8, StringArray);

fn field(name: &str, kind: DataType, units: Option<&str>, description: &str) -> Field {
    let metadata: std::collections::HashMap<_, _> = [
        ("units", units),
        (
            "description",
            (!description.is_empty()).then_some(description),
        ),
    ]
    .into_iter()
    .filter_map(|(k, v)| Some((k.to_owned(), v?.to_owned())))
    .collect();
    Field::new(name, kind, true).with_metadata(metadata)
}

pub(crate) trait Row: Sized {
    const FILE: &'static str;
    fn fields() -> Vec<Field>;
    fn columns(rows: &[Self]) -> Vec<ArrayRef>;
}

// WEPPpyo3 distinguishes missing units from an explicit empty unit.
macro_rules! units {
    ([$unit:literal]) => {
        Some($unit)
    };
    ("") => {
        None
    };
    ($unit:expr) => {
        Some($unit)
    };
}

// Generate the typed row and the projection together so reordering fields
// cannot silently swap two measurements of the same Arrow type.
macro_rules! table {
    ($row:ident, $file:expr, $($id:ident: $ty:ty => $name:literal, $units:tt, $desc:literal;)+) => {
        table!(@fields $row, $file, $($id: $ty => $name, $units, $desc, true;)+);
    };
    // New schemas declare nullability in the Rust type. Preserve the
    // nullable columns of the existing WEPPpy tables above.
    (typed $row:ident, $file:expr, $($id:ident: $ty:ty => $units:tt, $desc:literal;)+) => {
        table!(@fields $row, $file, $($id: $ty => stringify!($id), $units, $desc, <$ty>::NULLABLE;)+);
    };
    (@fields $row:ident, $file:expr, $($id:ident: $ty:ty => $name:expr, $units:tt, $desc:literal, $nullable:expr;)+) => {
        pub(crate) struct $row { $(pub $id: $ty,)+ }
        impl Row for $row {
            const FILE: &'static str = $file;
            fn fields() -> Vec<Field> {
                vec![$(field($name, <$ty>::TYPE, units!($units), $desc).with_nullable($nullable)),+]
            }
            fn columns(rows: &[Self]) -> Vec<ArrayRef> {
                vec![$(<$ty>::array(rows.iter().map(|r| &r.$id).cloned())),+]
            }
        }
    };
}
mod pollutants;
pub use pollutants::Export;
pub(crate) use pollutants::HillPollutant;
mod schema;
pub(crate) use schema::*;
mod loss;
pub use loss::HillTotals;
mod watershed;
pub use watershed::{ChannelDay, Watershed};

// One batch holds at most about 1 MiB of unencoded measurements even
// for the widest (32 column) reports.
const BATCH_ROWS: usize = 4096;
pub(crate) struct Table<R> {
    writer: ArrowWriter<File>,
    schema: SchemaRef,
    rows: Vec<R>,
}

impl<R: Row> Table<R> {
    pub(crate) fn new(dataset: &Dataset) -> Result<Self> {
        Self::with_metadata(dataset, &[])
    }

    fn with_metadata(dataset: &Dataset, extra: &[(&str, &str)]) -> Result<Self> {
        let metadata: std::collections::HashMap<_, _> = [
            ("dataset_version", "1.2"),
            ("dataset_version_major", "1"),
            ("dataset_version_minor", "2"),
            ("schema_version", "1"),
        ]
        .into_iter()
        .chain(extra.iter().copied())
        .map(|(k, v)| (k.to_owned(), v.to_owned()))
        .collect();
        let schema = Arc::new(Schema::new_with_metadata(R::fields(), metadata));
        let properties = WriterProperties::builder()
            .set_compression(Compression::SNAPPY)
            .set_max_row_group_row_count(Some(4 * BATCH_ROWS))
            .build();
        let writer = ArrowWriter::try_new(
            File::create_new(dataset.stage.path().join("interchange").join(R::FILE))?,
            schema.clone(),
            Some(properties),
        )?;
        Ok(Self {
            writer,
            schema,
            rows: Vec::new(),
        })
    }
    pub(crate) fn push(&mut self, row: R) -> Result<()> {
        self.rows.push(row);
        if self.rows.len() == BATCH_ROWS {
            self.flush()?;
        }
        Ok(())
    }
    fn flush(&mut self) -> Result<()> {
        if !self.rows.is_empty() {
            let batch = RecordBatch::try_new(self.schema.clone(), R::columns(&self.rows))?;
            self.writer.write(&batch)?;
            self.rows.clear();
        }
        Ok(())
    }
    pub(crate) fn finish(mut self) -> Result<()> {
        self.flush()?;
        self.writer.close()?;
        Ok(())
    }
}

#[derive(Clone, Copy)]
pub struct Date {
    pub(crate) year: i16,
    pub(crate) month: i8,
    pub(crate) day_of_month: i8,
    pub(crate) julian: i16,
    pub(crate) water_year: i16,
    pub(crate) sim_day_index: i32,
}
impl Date {
    pub fn new(
        day: &openwepp_climate_runtime_adapter::SharedNoBreakpointForcing,
        julian: i32,
        index: usize,
    ) -> Result<Self> {
        Ok(Self {
            year: day.year.try_into()?,
            month: day.mon.try_into()?,
            day_of_month: day.day.try_into()?,
            julian: julian.try_into()?,
            water_year: (day.year + i32::from(day.mon >= 10)).try_into()?,
            sim_day_index: i32::try_from(index)?
                .checked_add(1)
                .ok_or("simulation day overflow")?,
        })
    }
}

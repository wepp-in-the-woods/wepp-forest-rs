//! Standalone cligen-rs climate v2 and v3 (cli-parquet-v{2,3}.fields.json,
//! climate-header-v2.schema.json). Keep the Forest parametric adapter
//! responsible for storm shaping and unit conversion for both formats.
pub use super::phase::Humidity;
use arrow_array::{
    Array, BooleanArray, FixedSizeListArray, Float64Array, Int8Array, Int32Array, RecordBatch,
    StringArray,
};
use chrono::{Datelike, NaiveDate};
use openwepp_input_contract::parsers::climate::{
    self, ClimateDailyRecord, ClimateFile, ClimateMetadata, ClimateModeFlags, ClimateMonthlyStats,
    NoBreakpointDay,
};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use serde::Deserialize;
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{error::Error, fs::File, path::Path};

type Result<T> = std::result::Result<T, Box<dyn Error>>;
const SCHEMA: &str = "org.openwepp.cligen.cli.parquet";
const H4: &str = "melodist_h4_v1";
const VPD: &str = "linear_vpd_v1";

pub struct Input {
    pub climate: ClimateFile,
    /// Present for v2 and v3, aligned one-to-one with the untrimmed calendar.
    pub days: Option<Vec<Day>>,
    /// V3 only. Validate and hash the original Float64 values before
    /// projection to the winter routine's air precision.
    pub hourly_air: Option<Vec<[f32; 24]>>,
}

pub struct Day {
    pub humidity: Humidity,
    /// Observation eligibility only. Every row supplies forcing.
    pub source_observed: bool,
}

pub fn read(path: &Path) -> Result<Input> {
    if path
        .as_os_str()
        .as_encoded_bytes()
        .ends_with(b".cli.parquet")
    {
        return read_parquet(path)
            .map_err(|e| format!("{}: climate Parquet: {e}", path.display()).into());
    }
    Ok(Input {
        climate: climate::parse_climate_file(
            path,
            climate::ParserMode::Compatibility(Default::default()),
        )?,
        days: None,
        hourly_air: None,
    })
}

#[derive(Deserialize)]
struct Header {
    version: f64,
    isim: i32,
    itemp: i32,
    igcode: i32,
    station_id: String,
    latitude_deg: f64,
    longitude_deg: f64,
    elevation_m: f64,
    observed_years: i32,
    begin_year: i32,
    simulated_years: i32,
    command_echo: String,
    monthly_tmax_c: [f64; 12],
    monthly_tmin_c: [f64; 12],
    monthly_solar_langley_per_day: [f64; 12],
    monthly_precip_mm: [f64; 12],
}

impl Header {
    fn into_climate(self) -> ClimateFile {
        ClimateFile {
            datver: self.version,
            // CLIGEN and Forest name the first two positions differently.
            mode: ClimateModeFlags {
                itemp: self.isim,
                breakpoint_enabled: self.itemp != 0,
                iwind: self.igcode,
            },
            station_id: self.station_id,
            metadata: ClimateMetadata {
                deglat: self.latitude_deg,
                deglon: self.longitude_deg,
                elev: self.elevation_m,
                obsyrs: self.observed_years,
                ibyear: self.begin_year,
                numyr: self.simulated_years,
                generator_cmd: Some(self.command_echo),
            },
            monthly: ClimateMonthlyStats {
                obmaxt: self.monthly_tmax_c,
                obmint: self.monthly_tmin_c,
                radave: self.monthly_solar_langley_per_day,
                obrain: self.monthly_precip_mm,
            },
            daily_records: Vec::new(),
        }
    }
}

struct Contract<'a> {
    run: &'a str,
    station: &'a str,
    profile: &'a str,
    method: &'a str,
    observed: Option<bool>,
    next: NaiveDate,
    end: NaiveDate,
}

fn identity(value: &Value) -> Result<&str> {
    value
        .as_str()
        .filter(|s| s.len() == 64 && s.bytes().all(|b| b.is_ascii_hexdigit()))
        .ok_or_else(|| "missing or invalid SHA-256 identity".into())
}

fn contract<'a>(
    h: &Header,
    raw: &str,
    p: &'a Value,
    profile: &'a str,
    revision: &str,
    schema_version: &str,
) -> Result<Contract<'a>> {
    let spec = &p["effective_runspec"];
    let diagnostics = &p["diagnostics"];
    let actual = &p["actual"];
    let (version, generated) = match profile {
        "observed_hourly_parquet_v1" => (6, false),
        "observed_parquet_v1" => (2, false),
        "observed_parquet_wepppy_k10_v1" => (4, false),
        "stochastic_parquet_v1" | "stochastic_parquet_wepppy_k10_v1" => (5, true),
        _ => return Err(format!("unsupported generation profile {profile}").into()),
    };
    if p["provenance_schema_version"] != version
        || revision != version.to_string()
        || p["generation"]["profile"] != profile
        || spec["generation_profile"] != profile
        || p["artifact"]["output_schema"]["id"] != SCHEMA
        || p["artifact"]["output_schema"]["version"] != schema_version
        || (version == 6) != (schema_version == "3")
    {
        return Err("inconsistent generation profile or provenance version".into());
    }
    let (method, observed, location) = if generated {
        if spec["humidity"]["method"] != H4 {
            return Err("expected generated H4 humidity".into());
        }
        (H4, Some(false), &diagnostics["station_location"])
    } else {
        let obs = &spec["observed"];
        let method = match obs["humidity_method"].as_str() {
            Some(H4) => H4,
            Some(VPD) => VPD,
            _ => return Err("unknown humidity method".into()),
        };
        let observed = match obs["calendar"].as_str() {
            Some("gregorian_v1") => Some(true),
            Some("masked_gregorian_v1") => None,
            _ => return Err("unknown observed calendar".into()),
        };
        let location = if obs["location"] == "station" {
            &diagnostics["station_location"]
        } else {
            &obs["location"]
        };
        (method, observed, location)
    };
    if diagnostics["climate_header_sha256"] != format!("{:x}", Sha256::digest(raw))
        || diagnostics["station_id"] != h.station_id
        || h.station_id.trim().is_empty()
        || location["latitude_deg"] != h.latitude_deg
        || location["longitude_deg"] != h.longitude_deg
        || location["elevation_m"] != h.elevation_m
        || !(-90.0..=90.).contains(&h.latitude_deg)
        || !(-180.0..=180.).contains(&h.longitude_deg)
        || h.version <= 0.
        || h.observed_years < 0
        || (h.isim, h.itemp) != (1, 0)
        || !matches!(h.igcode, 0 | 1)
    {
        return Err("invalid climate header, flags, station or location".into());
    }
    let first = h.begin_year;
    let after = first
        .checked_add(h.simulated_years)
        .ok_or("year overflow")?;
    let january = |y| NaiveDate::from_ymd_opt(y, 1, 1).ok_or("invalid climate year");
    let next = january(first)?;
    let end = january(after)?;
    if first < 0
        || after <= first
        || spec["begin_year"] != first
        || spec["years"] != h.simulated_years
        || actual["first_date"] != serde_json::json!({"year":first,"month":1,"day":1})
        || actual["last_date"] != serde_json::json!({"year":after-1,"month":12,"day":31})
        || actual["emitted_day_count"] != (end - next).num_days()
    {
        return Err("inconsistent climate coverage".into());
    }
    Ok(Contract {
        run: identity(&p["effective_runspec_sha256"])?,
        station: identity(&p["station"]["parameter_set_sha256"])?,
        profile,
        method,
        observed,
        next,
        end,
    })
}

// SPEC-OBSERVED-HOURLY-PARQUET, cligen-rs b63800b. Check identity
// against the producer's compact JSON bytes, without reordering fields.
fn hourly_lineage(raw: &str, p: &Value) -> Result<()> {
    #[derive(Deserialize)]
    struct Envelope<'a> {
        #[serde(borrow)]
        effective_runspec: &'a serde_json::value::RawValue,
    }
    let envelope: Envelope = serde_json::from_str(raw)?;
    let spec = &p["effective_runspec"];
    let h = &spec["hourly"];
    identity(&h["input_sha256"])?;
    identity(&spec["observed"]["input_sha256"])?;
    if h["method"] != "bounded_smooth_v1"
        || h["seed_set"] != "cligen_5_32_3_block_data"
        || !matches!(h["utc_offset_minutes"].as_i64(), Some(-840..=840))
        || spec["observed"]["input_sha256"] != p["observed_input"]["input_sha256"]
        || p["effective_runspec_sha256"]
            != format!(
                "{:x}",
                Sha256::digest(envelope.effective_runspec.get().as_bytes())
            )
    {
        return Err("inconsistent v3 hourly air lineage".into());
    }
    Ok(())
}

#[derive(Default)]
struct HourlyAir {
    rows: Vec<[f32; 24]>,
    digest: Sha256,
}

impl HourlyAir {
    fn append(&mut self, batch: &RecordBatch, records: &[ClimateDailyRecord]) -> Result<()> {
        let lists =
            column::<FixedSizeListArray>(batch, 23, "hourly_air_c", "degree_Celsius", false)?;
        let arrow_schema::DataType::FixedSizeList(child, 24) = lists.data_type() else {
            return Err("expected 24 hourly_air_c slots".into());
        };
        if child.is_nullable() || child.name() != "element" {
            return Err("expected required hourly_air_c element".into());
        }
        let values = lists
            .values()
            .as_any()
            .downcast_ref::<Float64Array>()
            .ok_or("expected Float64 hourly_air_c")?;
        if values.null_count() != 0 {
            return Err("null hourly_air_c sample".into());
        }
        for (record, x) in records.iter().zip(values.values().chunks_exact(24)) {
            let ClimateDailyRecord::NoBreakpoint(d) = record else {
                unreachable!()
            };
            let mut row = [0.; 24];
            for (slot, &air) in x.iter().enumerate() {
                row[slot] = air as f32;
                if !row[slot].is_finite() || !(d.tmin..=d.tmax).contains(&air) {
                    return Err(format!(
                        "{}-{:02}-{:02}: invalid hourly_air_c slot {slot}",
                        d.year, d.mon, d.day
                    )
                    .into());
                }
                self.digest.update(air.to_le_bytes());
            }
            if !x.contains(&d.tmin) || !x.contains(&d.tmax) {
                return Err(format!(
                    "{}-{:02}-{:02}: hourly_air_c misses daily extrema",
                    d.year, d.mon, d.day
                )
                .into());
            }
            self.rows.push(row);
        }
        Ok(())
    }
}

fn read_parquet(path: &Path) -> Result<Input> {
    let builder = ParquetRecordBatchReaderBuilder::try_new(File::open(path)?)?;
    let metadata = builder.metadata().clone();
    let keys = metadata
        .file_metadata()
        .key_value_metadata()
        .ok_or("missing footer")?;
    let key = |name: &str| -> Result<&str> {
        let mut values = keys.iter().filter(|x| x.key == name);
        let value = values
            .next()
            .and_then(|x| x.value.as_deref())
            .ok_or_else(|| format!("missing {name}"))?;
        if values.next().is_some() {
            return Err(format!("duplicate {name}").into());
        }
        Ok(value)
    };
    for (name, value) in [
        ("cligen.output_schema", SCHEMA),
        ("cligen.precipitation_representation", "parametric"),
        ("cligen.calendar", "proleptic_gregorian"),
        ("cligen.coverage", "complete_run"),
    ] {
        if key(name)? != value {
            return Err(format!("unsupported {name}, expected {value}").into());
        }
    }
    let version = key("cligen.output_schema_version")?;
    if !matches!(version, "2" | "3") {
        return Err(format!("unsupported climate Parquet version {version}").into());
    }
    let mut air = (version == "3").then(HourlyAir::default);
    if air.is_some() {
        // The merged builder schema gives footer keys precedence. Read the
        // Arrow declaration alone so a stale v2 schema cannot masquerade as v3.
        let schema_key = parquet::arrow::ARROW_SCHEMA_META_KEY;
        key(schema_key)?;
        let hint = keys
            .iter()
            .filter(|kv| kv.key == schema_key)
            .cloned()
            .collect();
        let arrow = parquet::arrow::parquet_to_arrow_schema(
            metadata.file_metadata().schema_descr(),
            Some(&hint),
        )?;
        let meta = arrow.metadata();
        if meta.get("cligen.output_schema_version").map(String::as_str) != Some(version)
            || meta.get("cligen.output_schema").map(String::as_str) != Some(SCHEMA)
        {
            return Err("inconsistent climate Arrow metadata".into());
        }
    }
    let raw = key("cligen.climate_header")?;
    let header: Header = serde_json::from_str(raw)?;
    let raw_provenance = key("cligen.provenance")?;
    let provenance: Value = serde_json::from_str(raw_provenance)?;
    let mut contract = contract(
        &header,
        raw,
        &provenance,
        key("cligen.generation_profile")?,
        key("cligen.provenance_schema_version")?,
        version,
    )?;
    if air.is_some() {
        hourly_lineage(raw_provenance, &provenance)?;
    }
    let mut climate = header.into_climate();
    let mut days = Vec::new();
    for batch in builder.build()? {
        let batch = batch?;
        let columns = if air.is_some() { 24 } else { 23 };
        if batch.num_columns() != columns {
            return Err(format!("expected {columns} climate columns").into());
        }
        let first = days.len();
        contract.append(&batch, &mut climate.daily_records, &mut days)?;
        if let Some(air) = &mut air {
            air.append(&batch, &climate.daily_records[first..])?;
        }
    }
    if contract.next != contract.end {
        return Err(format!("incomplete calendar at {}", contract.next).into());
    }
    let observed = days.iter().filter(|d| d.source_observed).count();
    if provenance["diagnostics"]["observed_days"] != observed {
        return Err("inconsistent source_observed count".into());
    }
    let hourly_air = if let Some(air) = air {
        let diagnostics = &provenance["diagnostics"];
        if diagnostics["hourly_air_sha256"] != format!("{:x}", air.digest.finalize())
            || diagnostics["masked_days"] != days.len() - observed
            || air.rows.len() != days.len()
        {
            return Err("inconsistent v3 hourly air digest or coverage".into());
        }
        Some(air.rows)
    } else {
        None
    };
    Ok(Input {
        climate,
        days: Some(days),
        hourly_air,
    })
}

// Bind once per batch. A missing or mistyped optional pair must not be
// interpreted as permission to use the daily scalar instead.
fn column<'a, A: Array + 'static>(
    batch: &'a RecordBatch,
    index: usize,
    name: &str,
    unit: &str,
    nullable: bool,
) -> Result<&'a A> {
    let field = batch.schema_ref().field(index);
    let array = batch.column(index);
    if field.name() != name
        || field.metadata().get("units").map(String::as_str) != Some(unit)
        || field.is_nullable() != nullable
        || (!nullable && array.null_count() != 0)
    {
        return Err(format!("invalid column {index}, expected {name} ({unit})").into());
    }
    array
        .as_any()
        .downcast_ref()
        .ok_or_else(|| format!("wrong type for {name}").into())
}

impl Contract<'_> {
    fn append(
        &mut self,
        b: &RecordBatch,
        records: &mut Vec<ClimateDailyRecord>,
        days: &mut Vec<Day>,
    ) -> Result<()> {
        let run = column::<StringArray>(b, 0, "run_id", "1", false)?;
        let profile = column::<StringArray>(b, 1, "generation_profile", "1", false)?;
        let station = column::<StringArray>(b, 2, "station_parameter_set_sha256", "1", false)?;
        let index = column::<Int32Array>(b, 3, "sim_day_index", "day", false)?;
        let year = column::<Int32Array>(b, 4, "year", "year", false)?;
        let month = column::<Int8Array>(b, 5, "month", "month", false)?;
        let day = column::<Int8Array>(b, 6, "day_of_month", "day", false)?;
        let weather = |i, n, u| column::<Float64Array>(b, i, n, u, false);
        let prcp = weather(7, "precip_mm", "mm")?;
        let duration = weather(8, "duration_h", "h")?;
        let peak = weather(9, "time_to_peak_fraction", "1")?;
        let ratio = weather(10, "peak_intensity_ratio", "1")?;
        let hi = weather(11, "tmax_c", "degree_Celsius")?;
        let lo = weather(12, "tmin_c", "degree_Celsius")?;
        let rad = weather(13, "solar_langley_day", "langley/day")?;
        let speed = weather(14, "wind_velocity_m_s", "m/s")?;
        let direction = weather(15, "wind_direction_deg", "degree")?;
        let dew = weather(16, "tdew_c", "degree_Celsius")?;
        let method = column::<StringArray>(b, 17, "humidity_method", "1", false)?;
        let rhmin = column::<Float64Array>(b, 18, "rhmin_pct", "%", true)?;
        let rhmax = column::<Float64Array>(b, 19, "rhmax_pct", "%", true)?;
        let vmin = column::<Float64Array>(b, 20, "vpdmin_pa", "Pa", true)?;
        let vmax = column::<Float64Array>(b, 21, "vpdmax_pa", "Pa", true)?;
        let mask = column::<BooleanArray>(b, 22, "source_observed", "1", false)?;
        for i in 0..b.num_rows() {
            let date = self.next;
            if date >= self.end
                || index.value(i) as usize != records.len() + 1
                || (
                    year.value(i),
                    i32::from(month.value(i)),
                    i32::from(day.value(i)),
                ) != (date.year(), date.month() as i32, date.day() as i32)
            {
                return Err(format!(
                    "row {} expected {date}, got {}-{}-{}",
                    records.len() + 1,
                    year.value(i),
                    month.value(i),
                    day.value(i)
                )
                .into());
            }
            if run.value(i) != self.run
                || station.value(i) != self.station
                || profile.value(i) != self.profile
            {
                return Err(format!("{date}: inconsistent run, station or profile").into());
            }
            let source_observed = mask.value(i);
            if self
                .observed
                .is_some_and(|expected| expected != source_observed)
            {
                return Err(format!("{date}: inconsistent source_observed").into());
            }
            let humidity = match (
                method.value(i),
                rhmin.is_valid(i),
                rhmax.is_valid(i),
                vmin.is_valid(i),
                vmax.is_valid(i),
            ) {
                (H4, true, true, false, false)
                    if self.method == H4
                        && 0. < rhmin.value(i)
                        && rhmin.value(i) <= rhmax.value(i)
                        && rhmax.value(i) <= 100. =>
                {
                    Humidity::RelativePct {
                        min: rhmin.value(i),
                        max: rhmax.value(i),
                    }
                }
                (VPD, false, false, true, true)
                    if self.method == VPD
                        && 0. <= vmin.value(i)
                        && vmin.value(i) <= vmax.value(i)
                        && vmax.value(i).is_finite() =>
                {
                    Humidity::DeficitPa {
                        min: vmin.value(i),
                        max: vmax.value(i),
                    }
                }
                _ => return Err(format!("{date}: invalid humidity method or pair").into()),
            };
            let d = NoBreakpointDay {
                year: year.value(i),
                mon: i32::from(month.value(i)),
                day: i32::from(day.value(i)),
                prcp: prcp.value(i),
                stmdur: duration.value(i),
                timep: peak.value(i),
                ip: ratio.value(i),
                tmax: hi.value(i),
                tmin: lo.value(i),
                rad: rad.value(i),
                vwind: speed.value(i),
                wind: direction.value(i),
                tdpt: dew.value(i),
            };
            if ![
                d.prcp, d.stmdur, d.timep, d.ip, d.tmax, d.tmin, d.rad, d.vwind, d.wind, d.tdpt,
            ]
            .into_iter()
            .all(f64::is_finite)
                || d.tmin > d.tmax
                || d.rad < 0.
                || d.vwind < 0.
                || !(0.0..=360.).contains(&d.wind)
                || d.prcp < 0.
                || d.stmdur < 0.
                || (d.prcp > 0. && d.stmdur == 0.)
                || d.timep < 0.
                || d.ip < 0.
            {
                return Err(format!("{date}: invalid daily weather").into());
            }
            records.push(ClimateDailyRecord::NoBreakpoint(d));
            days.push(Day {
                humidity,
                source_observed,
            });
            self.next = date.succ_opt().ok_or("year overflow")?;
        }
        Ok(())
    }
}

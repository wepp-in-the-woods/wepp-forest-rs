// Immutable Forest-RS GW2 contract (6dcb3050). Registry includes the count.
pub const PRODUCER: &str = "wepp-forest-rs/interval-recharge-v1";
pub const ENCODING: &str = "forest-si-scaled-i64-recharge-f64-v1";
pub const REGISTRY: &[u8] = include_bytes!("recharge_registry.bin");
pub const SCHEMA_HASH: [u8; 32] = [
    38, 3, 195, 246, 210, 227, 156, 165, 236, 223, 76, 38, 150, 77, 239, 5, 177, 41, 172, 87, 223,
    112, 108, 22, 219, 7, 134, 13, 9, 156, 95, 70,
];
pub const REGISTRY_HASH: [u8; 32] = [
    248, 247, 86, 204, 37, 165, 247, 238, 145, 132, 224, 34, 84, 2, 179, 48, 243, 183, 41, 100, 42,
    5, 195, 3, 3, 138, 61, 44, 5, 54, 233, 224,
];

use super::{
    Cursor, DirectoryEntry, EntryPayload, HbpFormatErrorCode, HbpParseError, REQUIRED_STATE_IDS,
    crc32c, expected_state_schema, format_violation, layout_parser, payload_validator,
};
use sha2::{Digest, Sha256};
use std::{io::Read, ops::Range};

/// No withdrawal or reservoir fields can be synthesized by this interface.
#[derive(Debug, PartialEq)]
pub struct Day {
    pub year: i32,
    pub julian: u16,
    pub lateral_m3: f64,
    pub tile_m3: f64,
    pub bottom_drainage_m3: f64,
    pub event: Option<Box<Event>>,
}

#[derive(Debug, PartialEq)]
pub struct Event {
    pub duration_s: f64,
    pub concentration_time_h: f64,
    pub alpha: f64,
    pub surface_m3: f64,
    pub peak_m3_s: f64,
    pub detachment_kg: f64,
    pub deposition_kg: f64,
    pub fractions: [f64; 5],
    pub concentrations: [f64; 5],
    pub water_m3: [f64; 24],
    pub sediment_kg: [f64; 24],
    pub intervals: [[f64; 6]; 144],
}

struct Year {
    stored: Range<usize>,
    raw_bytes: usize,
    digest: [u8; 32],
}
pub struct Index {
    pub hill: u32,
    pub area_m2: f64,
    pub first_year: i32,
    pub diameters: Vec<f64>,
    ofes: u16,
    years: Vec<Year>,
}

fn bad(msg: impl Into<String>) -> HbpParseError {
    format_violation(HbpFormatErrorCode::HbpE015, msg)
}

fn amount(c: &mut Cursor<'_>) -> Result<f64, &'static str> {
    let x = c.f64()?;
    if x.is_finite() && x >= 0. {
        Ok(x)
    } else {
        Err("invalid nonnegative binary64 amount")
    }
}
fn scaled(c: &mut Cursor<'_>) -> Result<f64, &'static str> {
    let x = c.i64()?;
    if x < 0 {
        return Err("negative scaled amount");
    }
    Ok(x as f64 * 1e-9)
}
fn series<const N: usize>(c: &mut Cursor<'_>) -> Result<[f64; N], &'static str> {
    if c.u32()? as usize != N {
        return Err("wrong array length");
    }
    let mut values = [0.; N];
    for x in &mut values {
        *x = amount(c)?;
    }
    Ok(values)
}

fn read_day<'a>(
    c: &mut Cursor<'a>,
    ofes: u16,
    year: i32,
    idx: u32,
    j: u16,
) -> Result<(Day, &'a [u8]), &'static str> {
    if (c.u32()?, c.i32()?, c.u16()?) != (idx, year, j) {
        return Err("payload date mismatch");
    }
    let kind = c.u8()?;
    if kind > 2 || c.u16()? != 0 || c.u16()? != 25 {
        return Err("expected HBP 3.0 kind, day minor 0 and 25 states");
    }
    let start = if kind == 2 {
        let prefix = (amount(c)?, amount(c)?, amount(c)?);
        scaled(c)?;
        Some((prefix, scaled(c)?))
    } else {
        None
    };
    let (lateral_m3, tile_m3) = if kind != 0 {
        scaled(c)?;
        let lateral = scaled(c)?;
        scaled(c)?;
        (lateral, scaled(c)?)
    } else {
        (0., 0.)
    };
    if kind == 1 && lateral_m3 + tile_m3 == 0. {
        return Err("empty SUBEVENT");
    }
    let event = if let Some(((duration_s, concentration_time_h, alpha), surface_m3)) = start {
        let peak_m3_s = amount(c)?;
        let detachment_kg = scaled(c)?;
        let deposition_kg = scaled(c)?;
        let concentrations = series(c)?;
        let fractions = series(c)?;
        let water_m3: [f64; 24] = series(c)?;
        let sediment_kg: [f64; 24] = series(c)?;
        if c.u32()? != 864 || surface_m3 == 0. {
            return Err("invalid interval count or zero runoff");
        }
        let mut intervals = [[0.; 6]; 144];
        for x in intervals.iter_mut().flatten() {
            *x = amount(c)?;
        }
        payload_validator::validate_intervals(&intervals, &water_m3, &sediment_kg, &concentrations)
            .map_err(|_| "inconsistent interval flux")?;
        let volume = water_m3.iter().sum::<f64>();
        let mass = sediment_kg.iter().sum::<f64>();
        let peak = water_m3.iter().copied().fold(0., f64::max) / 3600.;
        // The scalar water and two gross masses round to 1e-9 SI. The
        // producer uses REAL for the peak and gross mass conversions.
        let eps = f64::from(f32::EPSILON);
        if !volume.is_finite()
            || !mass.is_finite()
            || volume == 0.
            || (volume - surface_m3).abs() > 0.5e-9 + 24. * f64::EPSILON * volume
            || (peak - peak_m3_s).abs() > 32. * eps * peak
            || (mass - detachment_kg + deposition_kg).abs()
                > 1e-9 + (eps + 256. * f64::EPSILON) * (detachment_kg + deposition_kg)
        {
            return Err("inconsistent daily water, peak or mass");
        }
        Some(Box::new(Event {
            duration_s,
            concentration_time_h,
            alpha,
            surface_m3,
            peak_m3_s,
            detachment_kg,
            deposition_kg,
            concentrations,
            fractions,
            water_m3,
            sediment_kg,
            intervals,
        }))
    } else {
        None
    };
    let bottom_drainage_m3 = amount(c).map_err(|_| "invalid bottom_drainage_m3")?;
    let begin = c.pos;
    for &id in REQUIRED_STATE_IDS.iter().filter(|&&id| id != 300) {
        let (required, repr, unit, rank, _) = expected_state_schema(id).unwrap();
        let n = usize::from(ofes) * if rank == 2 { 10 } else { 1 };
        let size = 5 + usize::from(rank) * 4 + 8 * n;
        if c.u16()? != id
            || c.u32()? as usize != size
            || (c.u8()?, c.u8()?, c.u16()?, c.u8()?) != (required, repr, unit, rank)
            || c.u32()? != u32::from(ofes)
            || (rank == 2 && c.u32()? != 10)
        {
            return Err("wrong recharge snapshot order, shape or representation");
        }
        if id == 1 {
            for _ in 0..n {
                if !(1..=10).contains(&c.i64()?) {
                    return Err("invalid active layer count");
                }
            }
        } else if repr == 2 {
            for _ in 0..n {
                amount(c)?;
            }
        } else {
            c.raw(8 * n)?;
        }
    }
    Ok((
        Day {
            year,
            julian: j,
            lateral_m3,
            tile_m3,
            bottom_drainage_m3,
            event,
        },
        &c.data[begin..c.pos],
    ))
}

fn annual(
    raw: &[u8],
    year: i32,
    idx: u32,
    ofes: u16,
    entries: Option<&[DirectoryEntry]>,
) -> Result<Vec<Day>, HbpParseError> {
    let mut c = Cursor::new(raw, 0);
    let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    let mut days = Vec::with_capacity(366);
    let mut prev = &[][..];
    for j in 1..=366 {
        let start = c.pos;
        let (day, snapshot) =
            read_day(&mut c, ofes, year, idx, j).map_err(|e| bad(format!("{year}-{j:03} {e}")))?;
        if let Some(entries) = entries {
            let entry = &entries[usize::from(j) - 1];
            let EntryPayload::SchemaV2 {
                raw_payload_length,
                raw_payload_crc32c,
                ..
            } = entry.payload
            else {
                unreachable!()
            };
            if c.pos - start != raw_payload_length
                || raw[start + 10] != entry.event_kind
                || crc32c(&raw[start..c.pos]) != raw_payload_crc32c
            {
                return Err(bad(format!(
                    "{year}-{j:03} directory, length or day CRC mismatch"
                )));
            }
        }
        if j == 366 && !leap {
            if raw[start + 10] != 0 || day.bottom_drainage_m3 != 0. || prev != snapshot {
                return Err(bad(format!("{year}-366 invalid padding")));
            }
        } else {
            days.push(day);
        }
        prev = snapshot;
    }
    if c.pos != raw.len() {
        return Err(bad("trailing annual bytes"));
    }
    Ok(days)
}

fn inflate(stored: &[u8], len: usize) -> Result<Vec<u8>, HbpParseError> {
    let mut z = flate2::read::ZlibDecoder::new(stored);
    let mut raw = Vec::new();
    z.by_ref()
        .take(len as u64 + 1)
        .read_to_end(&mut raw)
        .map_err(|e| bad(e.to_string()))?;
    if z.total_in() != stored.len() as u64 || raw.len() != len {
        return Err(bad("invalid annual compression framing"));
    }
    Ok(raw)
}

impl Index {
    /// Stage privately until every block and every hill succeeds. Only
    /// one decompressed year is resident per scan.
    pub fn scan(
        data: &[u8],
        hill: u32,
        mut stage: impl FnMut(Vec<Day>),
    ) -> Result<Self, HbpParseError> {
        let layout = layout_parser::parse_profile(data, true)?;
        if layout.hillslope_id != hill {
            return Err(HbpParseError::HillslopeIdMismatch {
                expected: hill,
                found: layout.hillslope_id,
            });
        }
        layout_parser::validate_schema2_day_slices(&layout.entries, &layout.payload_blocks)?;
        let mut years = Vec::new();
        for (i, block) in layout.payload_blocks.iter().enumerate() {
            let start = block.stored_block_offset;
            let stored = start..start + block.stored_block_length;
            let bytes = &data[stored.clone()];
            if crc32c(bytes) != block.stored_block_crc32c {
                return Err(bad("annual stored CRC mismatch"));
            }
            let raw = inflate(bytes, block.raw_block_length)?;
            if crc32c(&raw) != block.raw_block_crc32c {
                return Err(bad("annual raw CRC mismatch"));
            }
            stage(annual(
                &raw,
                layout.years[i].calendar_year,
                i as u32 + 1,
                layout.nofe,
                Some(&layout.entries[i * 366..][..366]),
            )?);
            years.push(Year {
                stored,
                raw_bytes: raw.len(),
                digest: Sha256::digest(bytes).into(),
            });
        }
        Ok(Self {
            hill,
            area_m2: layout.area_m2,
            first_year: layout.begin_year,
            diameters: layout.particle_diameter_m,
            ofes: layout.nofe,
            years,
        })
    }
    pub fn year_count(&self) -> usize {
        self.years.len()
    }
    pub fn range(&self, i: usize) -> Result<Range<usize>, HbpParseError> {
        self.years
            .get(i)
            .map(|y| y.stored.clone())
            .ok_or_else(|| bad("year outside history"))
    }
    pub fn decode(&self, i: usize, stored: &[u8]) -> Result<Vec<Day>, HbpParseError> {
        let y = self
            .years
            .get(i)
            .ok_or_else(|| bad("year outside history"))?;
        if stored.len() != y.stored.len() || Sha256::digest(stored)[..] != y.digest {
            return Err(bad("annual recharge block changed after validation"));
        }
        annual(
            &inflate(stored, y.raw_bytes)?,
            self.first_year + i as i32,
            i as u32 + 1,
            self.ofes,
            None,
        )
    }
}

pub fn read(data: &[u8], hill: u32) -> Result<Vec<Day>, HbpParseError> {
    let mut out = Vec::new();
    Index::scan(data, hill, |year| out.extend(year))?;
    Ok(out)
}

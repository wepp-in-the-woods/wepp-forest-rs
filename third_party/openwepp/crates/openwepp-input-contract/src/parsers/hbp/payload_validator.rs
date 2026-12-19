// Modified by Roger Lew for WEPP-Forest, December 2026. Derived from openWEPP ce22bcd (Apache-2.0).
#![allow(clippy::wildcard_imports)]

use std::collections::HashSet;

use super::*;

pub(super) struct PayloadValidationResult {
    pub(super) latest_event_state: HbpLatestEventState,
}

struct PayloadHeader {
    sim_year_index: u32,
    calendar_year: i32,
    julian_day: u16,
    event_kind: u8,
    payload_schema_minor: u16,
    state_snapshot_count: usize,
}

struct StateEnvelope {
    state_id: u16,
    entry_end: usize,
}

struct StateSchemaFields {
    required_flag: u8,
    representation_class: u8,
    unit_class: u16,
    rank: usize,
    dims: Vec<u32>,
}

// Older Rust shards used one producer string for two different minor-1
// profiles. Their registry has 12 layer matrices, 13 OFE vectors and a
// scalar. Every snapshot has 11 header bytes and 4 per dimension.
// The rest is 16 groundwater bytes plus a 1/217-byte Forest source record
// or two counted 24-element f64 arrays. Never probe arbitrary flux bytes.
fn historic_hourly(
    tail: usize,
    ofes: u64,
    layers: u64,
    states: usize,
) -> Result<bool, &'static str> {
    if states != 26 {
        return Err("unexpected historical Rust state count");
    }
    let (ofes, layers) = (u128::from(ofes), u128::from(layers));
    let snapshots = 12 * (19 + 8 * ofes * layers) + 13 * (15 + 8 * ofes) + 19;
    match (tail as u128).checked_sub(snapshots) {
        Some(408) => Ok(true),
        Some(17 | 233) => Ok(false),
        _ => Err("invalid historical Rust EVENT length"),
    }
}

pub(super) fn validate_payload(
    data: &[u8],
    layout: &Layout,
    entry: &DirectoryEntry,
    event_layout: EventLayout,
    profile: &mut Option<EventLayout>,
) -> Result<PayloadValidationResult, HbpParseError> {
    let payload = extract_payload(data, layout, entry)?;
    let mut cursor = Cursor::new(payload, 0);

    let header = read_payload_header(&mut cursor)?;
    validate_payload_key(&header, entry)?;
    validate_payload_minor(layout.schema_major, header.payload_schema_minor)?;
    // Forest 2.3 extends only file metadata.
    let expected = if layout.schema_minor == POLLUTANT_MINOR {
        2
    } else {
        layout.schema_minor
    };
    if header.payload_schema_minor != expected {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "native Forest payload minor differs from header",
        ));
    }

    let mut selected = event_layout;
    if header.event_kind == 2 && header.payload_schema_minor >= 1 {
        selected = match layout.producer {
            Producer::Other => event_layout,
            Producer::Hourly => EventLayout::HourlySurfaces,
            Producer::Sources => EventLayout::ForestSources,
            Producer::HistoricalRust => {
                // The common EVENT prefix includes two counted particle vectors.
                let tail = payload
                    .len()
                    .checked_sub(cursor.pos + 96 + 8 + 16 * usize::from(layout.npart))
                    .ok_or_else(|| {
                        format_violation(HbpFormatErrorCode::HbpE013, "truncated Rust EVENT")
                    })?;
                if historic_hourly(
                    tail,
                    layout.nofe.into(),
                    layout.max_layers.into(),
                    header.state_snapshot_count,
                )
                .map_err(|msg| format_violation(HbpFormatErrorCode::HbpE013, msg))?
                {
                    EventLayout::HourlySurfaces
                } else {
                    EventLayout::ForestSources
                }
            }
        };
        if profile
            .replace(selected)
            .is_some_and(|prior| prior != selected)
        {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE013,
                "mixed EVENT profiles in shard",
            ));
        }
    }
    let latest_event_state = parse_latest_event_state(&mut cursor, layout, &header, selected)?;
    let state_ids_seen =
        validate_state_snapshots(payload, &mut cursor, layout, header.state_snapshot_count)?;

    validate_payload_consumed(&cursor, payload.len())?;
    validate_required_state_ids(&state_ids_seen)?;

    Ok(PayloadValidationResult { latest_event_state })
}

fn extract_payload<'a>(
    data: &'a [u8],
    layout: &'a Layout,
    entry: &DirectoryEntry,
) -> Result<&'a [u8], HbpParseError> {
    match entry.payload {
        EntryPayload::SchemaV1 {
            payload_offset,
            payload_length,
            payload_crc32c,
        } => extract_schema1_payload(data, payload_offset, payload_length, payload_crc32c),
        EntryPayload::SchemaV2 {
            payload_block_id,
            raw_payload_offset,
            raw_payload_length,
            raw_payload_crc32c,
            ..
        } => extract_schema2_payload(
            layout,
            payload_block_id,
            raw_payload_offset,
            raw_payload_length,
            raw_payload_crc32c,
        ),
    }
}

fn extract_schema1_payload(
    data: &[u8],
    payload_offset: usize,
    payload_length: usize,
    payload_crc32c: u32,
) -> Result<&[u8], HbpParseError> {
    let payload_end = payload_offset
        .checked_add(payload_length)
        .ok_or_else(|| format_violation(HbpFormatErrorCode::HbpE013, "truncated payload"))?;
    if payload_end > data.len() {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "truncated payload",
        ));
    }
    let payload = &data[payload_offset..payload_end];
    if crc32c(payload) != payload_crc32c {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE012,
            "payload crc mismatch",
        ));
    }
    Ok(payload)
}

fn extract_schema2_payload(
    layout: &Layout,
    payload_block_id: usize,
    raw_payload_offset: usize,
    raw_payload_length: usize,
    raw_payload_crc32c: u32,
) -> Result<&[u8], HbpParseError> {
    if payload_block_id >= layout.raw_payload_blocks.len() {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE011,
            "schema 2.x directory block id is out of range",
        ));
    }
    let raw_block = &layout.raw_payload_blocks[payload_block_id];
    let payload_end = raw_payload_offset
        .checked_add(raw_payload_length)
        .ok_or_else(|| {
            format_violation(
                HbpFormatErrorCode::HbpE011,
                "schema 2.x day slice exceeds raw block bounds",
            )
        })?;
    if payload_end > raw_block.len() {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE011,
            "schema 2.x day slice exceeds raw block bounds",
        ));
    }
    let payload = &raw_block[raw_payload_offset..payload_end];
    if crc32c(payload) != raw_payload_crc32c {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE012,
            "raw payload crc mismatch",
        ));
    }
    Ok(payload)
}

fn read_payload_header(cursor: &mut Cursor<'_>) -> Result<PayloadHeader, HbpParseError> {
    let sim_year_index = cursor
        .u32()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?;
    let calendar_year = cursor
        .i32()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?;
    let julian_day = cursor
        .u16()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?;
    let event_kind = cursor
        .u8()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?;
    let payload_schema_minor = cursor
        .u16()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?;
    let state_snapshot_count = cursor
        .u16()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?
        as usize;

    Ok(PayloadHeader {
        sim_year_index,
        calendar_year,
        julian_day,
        event_kind,
        payload_schema_minor,
        state_snapshot_count,
    })
}

fn validate_payload_key(
    header: &PayloadHeader,
    entry: &DirectoryEntry,
) -> Result<(), HbpParseError> {
    if (
        header.sim_year_index,
        header.calendar_year,
        header.julian_day,
        header.event_kind,
    ) != (
        entry.sim_year_index,
        entry.calendar_year,
        entry.julian_day,
        entry.event_kind,
    ) {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE010,
            "payload and directory key mismatch",
        ));
    }
    Ok(())
}

fn supported_payload_minor(schema_major: u16) -> Result<u16, HbpParseError> {
    match schema_major {
        SUPPORTED_MAJOR_V1 => Ok(SUPPORTED_MINOR_V1),
        SUPPORTED_MAJOR_V2 => Ok(SUPPORTED_MINOR_V2),
        _ => Err(format_violation(
            HbpFormatErrorCode::HbpE003,
            "unsupported schema major",
        )),
    }
}

fn validate_payload_minor(
    schema_major: u16,
    payload_schema_minor: u16,
) -> Result<(), HbpParseError> {
    let supported_payload_minor = supported_payload_minor(schema_major)?;
    if payload_schema_minor > supported_payload_minor {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "unsupported payload minor",
        ));
    }
    Ok(())
}

fn parse_latest_event_state(
    cursor: &mut Cursor<'_>,
    layout: &Layout,
    header: &PayloadHeader,
    event_layout: EventLayout,
) -> Result<HbpLatestEventState, HbpParseError> {
    match header.event_kind {
        0 => parse_no_event_payload(cursor, header),
        1 => parse_non_runoff_event_payload(cursor, header),
        2 => parse_runoff_event_payload(cursor, layout, header, event_layout),
        _ => Err(format_violation(
            HbpFormatErrorCode::HbpE010,
            "unsupported event kind",
        )),
    }
}

fn parse_no_event_payload(
    cursor: &mut Cursor<'_>,
    header: &PayloadHeader,
) -> Result<HbpLatestEventState, HbpParseError> {
    let baseflow_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "baseflow_volume_m3")?;
    let deep_seepage_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "deep_seepage_volume_m3")?;
    Ok(HbpLatestEventState::NoEvent(HbpNoEventPayload {
        sim_year_index: header.sim_year_index,
        calendar_year: header.calendar_year,
        julian_day: header.julian_day,
        source_event_kind: HbpNoEventKind::NoEvent,
        subsurface_flow_depth_m: None,
        subsurface_flow_volume_m3: None,
        tile_drainage_depth_m: None,
        tile_drainage_volume_m3: None,
        baseflow_volume_m3,
        deep_seepage_volume_m3,
    }))
}

fn parse_non_runoff_event_payload(
    cursor: &mut Cursor<'_>,
    header: &PayloadHeader,
) -> Result<HbpLatestEventState, HbpParseError> {
    let subsurface_flow_depth_m =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "subsurface_flow_depth_m")?;
    let subsurface_flow_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "subsurface_flow_volume_m3")?;
    let tile_drainage_depth_m =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "tile_drainage_depth_m")?;
    let tile_drainage_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "tile_drainage_volume_m3")?;
    let baseflow_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "baseflow_volume_m3")?;
    let deep_seepage_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "deep_seepage_volume_m3")?;
    Ok(HbpLatestEventState::NoEvent(HbpNoEventPayload {
        sim_year_index: header.sim_year_index,
        calendar_year: header.calendar_year,
        julian_day: header.julian_day,
        source_event_kind: HbpNoEventKind::Subevent,
        subsurface_flow_depth_m: Some(subsurface_flow_depth_m),
        subsurface_flow_volume_m3: Some(subsurface_flow_volume_m3),
        tile_drainage_depth_m: Some(tile_drainage_depth_m),
        tile_drainage_volume_m3: Some(tile_drainage_volume_m3),
        baseflow_volume_m3,
        deep_seepage_volume_m3,
    }))
}

fn parse_runoff_event_payload(
    cursor: &mut Cursor<'_>,
    layout: &Layout,
    header: &PayloadHeader,
    event_layout: EventLayout,
) -> Result<HbpLatestEventState, HbpParseError> {
    let duration_seconds = read_payload_f64(cursor)?;
    let time_of_concentration_hours = read_payload_f64(cursor)?;
    let _overland_flow_alpha = read_payload_f64(cursor)?;
    let _runoff_depth = read_payload_i64(cursor)?;
    let runoff_volume_m3 = scaled_i64_to_nonnegative_volume(read_payload_i64(cursor)?)?;
    let _subsurface_depth = read_payload_i64(cursor)?;
    let subsurface_flow_volume_m3 = scaled_i64_to_nonnegative_volume(read_payload_i64(cursor)?)?;
    let _tile_depth = read_payload_i64(cursor)?;
    let tile_drainage_volume_m3 =
        scaled_i64_to_nonnegative(read_payload_i64(cursor)?, "tile_drainage_volume_m3")?;
    let peak_runoff_m3_s = read_payload_f64(cursor)?;
    let total_detachment_scaled = read_payload_i64(cursor)?;
    let total_deposition_scaled = read_payload_i64(cursor)?;

    let sediment_concentration_kg_m3 = read_counted_payload_f64_values(
        cursor,
        usize::from(layout.npart),
        "event sediment count mismatch",
    )?;
    let particle_flow_fraction = read_counted_payload_f64_values(
        cursor,
        usize::from(layout.npart),
        "event particle fraction count mismatch",
    )?;

    // SC-INFILE-HBP-001 §3a (ADR-0036): payload minor >= 1 carries the
    // paired hourly surfaces BEFORE the reserved trailing i64s. Strict
    // consumption makes any writer/parser placement divergence a typed
    // failure, never a silent shift.
    let (hourly_runoff_volume_m3, hourly_sediment_mass_kg) =
        if header.payload_schema_minor >= 1 && event_layout == EventLayout::HourlySurfaces {
            let volumes = read_counted_payload_f64_values(
                cursor,
                HOURLY_SURFACE_SLOT_COUNT,
                "event hourly runoff-volume count mismatch",
            )?;
            let sediment = read_counted_payload_f64_values(
                cursor,
                HOURLY_SURFACE_SLOT_COUNT,
                "event hourly sediment-mass count mismatch",
            )?;
            validate_hourly_surface(&volumes, "hourly_runoff_volume_m3")?;
            if !volumes.iter().any(|v| *v > 0.) {
                return Err(format_violation(
                    HbpFormatErrorCode::HbpE015,
                    "hourly EVENT has no water",
                ));
            }
            validate_hourly_surface(&sediment, "hourly_sediment_mass_kg")?;
            (volumes, sediment)
        } else {
            (Vec::new(), Vec::new())
        };

    let intervals = if header.payload_schema_minor == 2 {
        let values = read_counted_payload_f64_values(cursor, 144 * 6, "interval count mismatch")?;
        validate_hourly_surface(&values, "interval amounts")?;
        let mut rows = Box::new([[0.; 6]; 144]);
        for (row, v) in rows.iter_mut().zip(values.chunks_exact(6)) {
            row.copy_from_slice(v);
        }
        validate_intervals(
            &rows,
            &hourly_runoff_volume_m3,
            &hourly_sediment_mass_kg,
            &sediment_concentration_kg_m3,
        )?;
        Some(rows)
    } else {
        None
    };
    let baseflow_volume_m3 = scaled_i64_to_nonnegative_volume(read_payload_i64(cursor)?)?;
    let deep_seepage_volume_m3 = scaled_i64_to_nonnegative_volume(read_payload_i64(cursor)?)?;
    let forest_source_components =
        if event_layout == EventLayout::ForestSources && header.payload_schema_minor == 1 {
            read_forest_sources(cursor)?
        } else {
            None
        };

    Ok(HbpLatestEventState::EventPayload(HbpLatestEventPayload {
        forest_source_components,
        runoff_volume_m3,
        subsurface_flow_volume_m3,
        tile_drainage_volume_m3,
        sim_year_index: header.sim_year_index,
        calendar_year: header.calendar_year,
        julian_day: header.julian_day,
        duration_seconds,
        time_of_concentration_hours,
        peak_runoff_m3_s,
        total_detachment_kg: scaled_i64_to_f64(total_detachment_scaled)? * SCALE_I64,
        total_deposition_kg: scaled_i64_to_f64(total_deposition_scaled)? * SCALE_I64,
        baseflow_volume_m3,
        deep_seepage_volume_m3,
        particle_diameter_m: layout.particle_diameter_m.clone(),
        sediment_concentration_kg_m3,
        particle_flow_fraction,
        hourly_runoff_volume_m3,
        hourly_sediment_mass_kg,
        intervals,
    }))
}

// Six 600 s intervals per hour. Compare class totals on the unrounded
// hourly volume exactly as for the paired surface ledger.
fn validate_intervals(
    rows: &[[f64; 6]; 144],
    water: &[f64],
    mass: &[f64],
    concentrations: &[f64],
) -> Result<(), HbpParseError> {
    let bad = || {
        format_violation(
            HbpFormatErrorCode::HbpE015,
            "inconsistent interval water or class mass",
        )
    };
    if concentrations.len() != 5
        || rows
            .iter()
            .any(|r| r[0] == 0. && r[1..].iter().any(|v| *v > 0.))
    {
        return Err(bad());
    }
    // Accumulating the original strips and regrouping by class/step can
    // change the addition order. Each day has 144 rows of six terms.
    let matches = |a: f64, b: f64| {
        a.is_finite() && b.is_finite() && (a - b).abs() <= (144. * 6.) * f64::EPSILON * a.max(b)
    };
    for (h, chunk) in rows.chunks_exact(6).enumerate() {
        if !matches(chunk.iter().map(|r| r[0]).sum(), water[h])
            || !matches(chunk.iter().flat_map(|r| &r[1..]).sum(), mass[h])
        {
            return Err(bad());
        }
    }
    let v = water.iter().sum::<f64>();
    for (k, c) in concentrations.iter().enumerate() {
        if !matches(rows.iter().map(|r| r[1 + k]).sum(), v * c) {
            return Err(bad());
        }
    }
    Ok(())
}

fn scaled_i64_to_nonnegative_volume(value: i64) -> Result<f64, HbpParseError> {
    scaled_i64_to_nonnegative(value, "groundwater/baseflow payload volumes")
}

fn read_forest_sources(cursor: &mut Cursor<'_>) -> Result<Option<Box<[f64; 27]>>, HbpParseError> {
    let flag = cursor
        .u8()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "source flag", msg))?;
    match flag {
        0 => return Ok(None),
        1 => {}
        _ => {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE013,
                "invalid source flag",
            ));
        }
    }
    let mut values = Box::new([0.; 27]);
    for value in values.iter_mut() {
        *value = read_payload_f64(cursor)?;
        if !(0.0..=f64::from(f32::MAX)).contains(value) {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE013,
                "invalid source operand",
            ));
        }
    }
    if values[2] == 0.
        || !values[3..].iter().any(|v| *v > 0.)
        || (values[0] == 0. && values[1] != 0.)
    {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "invalid source support",
        ));
    }
    Ok(Some(values))
}

fn scaled_i64_to_nonnegative(value: i64, field_name: &str) -> Result<f64, HbpParseError> {
    let volume = scaled_i64_to_f64(value)? * SCALE_I64;
    if !volume.is_finite() || volume < 0.0 {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            format!("{field_name} must be finite and non-negative"),
        ));
    }
    Ok(volume)
}

#[cfg(test)]
mod native_source_tests {
    use super::*;

    #[test]
    fn minor_one_profiles_read_their_own_event_tail() {
        let layout = Layout {
            pollutants: vec![],
            producer: Producer::Other,
            schema_major: 2,
            schema_minor: 1,
            hillslope_id: 1,
            nyear: 1,
            begin_year: 1986,
            npart: 1,
            area_m2: 1.,
            particle_diameter_m: vec![0.001],
            nofe: 1,
            max_layers: 1,
            simulation_mode: 1,
            years: vec![],
            entries: vec![],
            payload_blocks: vec![],
            raw_payload_blocks: vec![],
        };
        let header = PayloadHeader {
            sim_year_index: 1,
            calendar_year: 1986,
            julian_day: 1,
            event_kind: 2,
            payload_schema_minor: 1,
            state_snapshot_count: 0,
        };
        for profile in [EventLayout::HourlySurfaces, EventLayout::ForestSources] {
            let mut bytes = vec![0; 96];
            bytes[64..72].copy_from_slice(&60_000_000_000_i64.to_le_bytes());
            for value in [2.5_f64, 1.] {
                bytes.extend(1_u32.to_le_bytes());
                bytes.extend(value.to_le_bytes());
            }
            if profile == EventLayout::HourlySurfaces {
                for value in [3_f64, 4.] {
                    bytes.extend(24_u32.to_le_bytes());
                    for _ in 0..24 {
                        bytes.extend(value.to_le_bytes());
                    }
                }
            }
            bytes.extend(1_000_000_000_i64.to_le_bytes());
            bytes.extend(2_000_000_000_i64.to_le_bytes());
            if profile == EventLayout::ForestSources {
                bytes.push(1);
                for value in [3_f64, 1., 7.].into_iter().chain([0.25; 24]) {
                    bytes.extend(value.to_le_bytes());
                }
            }
            let mut cursor = Cursor::new(&bytes, 0);
            let HbpLatestEventState::EventPayload(event) =
                parse_runoff_event_payload(&mut cursor, &layout, &header, profile).unwrap()
            else {
                panic!("expected surface event")
            };
            assert_eq!(cursor.pos, bytes.len());
            assert!((event.tile_drainage_volume_m3 - 60.).abs() < 1e-12);
            assert_eq!(event.baseflow_volume_m3, 1.);
            assert_eq!(event.deep_seepage_volume_m3, 2.);
            if profile == EventLayout::ForestSources {
                assert_eq!(event.forest_source_components.unwrap()[2], 7.);
                assert!(event.hourly_runoff_volume_m3.is_empty());
            } else {
                assert_eq!(event.hourly_sediment_mass_kg, vec![4.; 24]);
                assert!(event.forest_source_components.is_none());
            }
        }
    }

    #[test]
    fn validates_native_source_flag_extent_and_operands() {
        assert_eq!(
            read_forest_sources(&mut Cursor::new(&[0], 0)).unwrap(),
            None
        );
        for data in [&[][..], &[2], &[1, 0]] {
            assert!(read_forest_sources(&mut Cursor::new(data, 0)).is_err());
        }
        let mut valid = [0_f64; 27];
        valid[2] = 4.;
        valid[26] = 0.001;
        let encode = |values: &[f64]| {
            let mut payload = vec![1];
            for value in values {
                payload.extend(value.to_le_bytes());
            }
            payload
        };
        let data = encode(&valid);
        assert_eq!(
            *read_forest_sources(&mut Cursor::new(&data, 0))
                .unwrap()
                .unwrap(),
            valid
        );
        for (index, value) in [
            (0, -1.),
            (1, 1.),
            (2, 0.),
            (26, 0.),
            (26, f64::NAN),
            (0, f64::INFINITY),
            (2, f64::MAX),
        ] {
            let mut invalid = valid;
            invalid[index] = value;
            assert!(read_forest_sources(&mut Cursor::new(&encode(&invalid), 0)).is_err());
        }
    }
}

/// SC-INFILE-HBP-001 §3a hourly-surface time base (24 × 1 h).
const HOURLY_SURFACE_SLOT_COUNT: usize = 24;

/// `G-HBP-011`: minor-1 hourly-surface structural closure — every element
/// finite and non-negative (`HBP-E-015`).
fn validate_hourly_surface(values: &[f64], surface: &str) -> Result<(), HbpParseError> {
    for value in values {
        if !value.is_finite() || *value < 0.0 {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE015,
                format!("{surface} elements must be finite and non-negative"),
            ));
        }
    }
    Ok(())
}

fn read_payload_i64(cursor: &mut Cursor<'_>) -> Result<i64, HbpParseError> {
    cursor
        .i64()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))
}

fn read_payload_f64(cursor: &mut Cursor<'_>) -> Result<f64, HbpParseError> {
    cursor
        .f64()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))
}

fn read_counted_payload_f64_values(
    cursor: &mut Cursor<'_>,
    expected_count: usize,
    mismatch_detail: &'static str,
) -> Result<Vec<f64>, HbpParseError> {
    let count = cursor
        .u32()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "payload", msg))?
        as usize;
    validate_payload_value_count(count, expected_count, mismatch_detail)?;
    read_payload_f64_values(cursor, count)
}

fn validate_payload_value_count(
    count: usize,
    expected_count: usize,
    mismatch_detail: &'static str,
) -> Result<(), HbpParseError> {
    if count != expected_count {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            mismatch_detail,
        ));
    }
    Ok(())
}

fn read_payload_f64_values(
    cursor: &mut Cursor<'_>,
    count: usize,
) -> Result<Vec<f64>, HbpParseError> {
    let mut values = Vec::with_capacity(count);
    for _ in 0..count {
        values.push(read_payload_f64(cursor)?);
    }
    Ok(values)
}

fn validate_state_snapshots(
    payload: &[u8],
    cursor: &mut Cursor<'_>,
    layout: &Layout,
    state_snapshot_count: usize,
) -> Result<HashSet<u16>, HbpParseError> {
    let mut state_ids_seen: HashSet<u16> = HashSet::new();
    for _ in 0..state_snapshot_count {
        validate_state_snapshot(payload, cursor, layout, &mut state_ids_seen)?;
    }
    Ok(state_ids_seen)
}

fn validate_state_snapshot(
    payload: &[u8],
    cursor: &mut Cursor<'_>,
    layout: &Layout,
    state_ids_seen: &mut HashSet<u16>,
) -> Result<(), HbpParseError> {
    let envelope = read_state_envelope(payload, cursor)?;
    validate_unique_state_id(state_ids_seen, envelope.state_id)?;

    let mut state_cursor = Cursor::new(payload, cursor.pos);
    let fields = read_state_schema_fields(&mut state_cursor)?;
    validate_state_schema(envelope.state_id, &fields, layout)?;
    read_state_values(
        &mut state_cursor,
        fields.representation_class,
        state_value_count(&fields.dims),
    )?;
    validate_state_cursor_end(&state_cursor, envelope.entry_end)?;
    validate_required_state_flag(fields.required_flag)?;

    cursor.pos = envelope.entry_end;
    Ok(())
}

fn read_state_envelope(
    payload: &[u8],
    cursor: &mut Cursor<'_>,
) -> Result<StateEnvelope, HbpParseError> {
    let state_id = read_state_u16(cursor)?;
    let entry_length = read_state_u32(cursor)? as usize;
    let entry_end = cursor
        .pos
        .checked_add(entry_length)
        .ok_or_else(|| format_violation(HbpFormatErrorCode::HbpE013, "truncated state entry"))?;
    validate_state_entry_bounds(entry_end, payload.len())?;
    Ok(StateEnvelope {
        state_id,
        entry_end,
    })
}

fn validate_state_entry_bounds(entry_end: usize, payload_len: usize) -> Result<(), HbpParseError> {
    if entry_end > payload_len {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "truncated state entry",
        ));
    }
    Ok(())
}

fn validate_unique_state_id(
    state_ids_seen: &mut HashSet<u16>,
    state_id: u16,
) -> Result<(), HbpParseError> {
    if !state_ids_seen.insert(state_id) {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "duplicate state id",
        ));
    }
    Ok(())
}

fn read_state_schema_fields(cursor: &mut Cursor<'_>) -> Result<StateSchemaFields, HbpParseError> {
    let required_flag = read_state_u8(cursor)?;
    let representation_class = read_state_u8(cursor)?;
    let unit_class = read_state_u16(cursor)?;
    let rank = read_state_u8(cursor)? as usize;
    let dims = read_state_dims(cursor, rank)?;

    Ok(StateSchemaFields {
        required_flag,
        representation_class,
        unit_class,
        rank,
        dims,
    })
}

fn read_state_dims(cursor: &mut Cursor<'_>, rank: usize) -> Result<Vec<u32>, HbpParseError> {
    let mut dims = Vec::with_capacity(rank);
    for _ in 0..rank {
        dims.push(read_state_u32(cursor)?);
    }
    Ok(dims)
}

fn validate_state_schema(
    state_id: u16,
    fields: &StateSchemaFields,
    layout: &Layout,
) -> Result<(), HbpParseError> {
    if let Some(expected) = expected_state_schema(state_id) {
        validate_expected_state_schema(fields, expected, layout)?;
    }
    Ok(())
}

fn validate_expected_state_schema(
    fields: &StateSchemaFields,
    expected: (u8, u8, u16, u8, u8),
    layout: &Layout,
) -> Result<(), HbpParseError> {
    validate_expected_required_flag(fields.required_flag, expected.0)?;
    validate_expected_representation(fields.representation_class, expected.1)?;
    validate_expected_unit_class(fields.unit_class, expected.2)?;
    validate_expected_rank(fields.rank, expected.3)?;
    validate_expected_dims(&fields.dims, expected.4, layout)
}

fn validate_expected_required_flag(actual: u8, expected: u8) -> Result<(), HbpParseError> {
    if actual != expected {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "state required flag does not match registry",
        ));
    }
    Ok(())
}

fn validate_expected_representation(actual: u8, expected: u8) -> Result<(), HbpParseError> {
    if actual != expected {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "state representation does not match registry",
        ));
    }
    Ok(())
}

fn validate_expected_unit_class(actual: u16, expected: u16) -> Result<(), HbpParseError> {
    if actual != expected {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "state unit class does not match registry",
        ));
    }
    Ok(())
}

fn validate_expected_rank(actual: usize, expected: u8) -> Result<(), HbpParseError> {
    if actual as u8 != expected {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "state rank does not match registry",
        ));
    }
    Ok(())
}

fn validate_expected_dims(
    actual: &[u32],
    expected_kind: u8,
    layout: &Layout,
) -> Result<(), HbpParseError> {
    let expected_dims = expected_dims(expected_kind, layout)?;
    if actual != expected_dims {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "state dimensions do not match registry",
        ));
    }
    Ok(())
}

fn state_value_count(dims: &[u32]) -> usize {
    let mut value_count: usize = 1;
    for dim in dims {
        value_count = value_count.saturating_mul(*dim as usize);
    }
    value_count
}

fn read_state_values(
    cursor: &mut Cursor<'_>,
    representation_class: u8,
    value_count: usize,
) -> Result<(), HbpParseError> {
    match representation_class {
        1 => read_state_i64_values(cursor, value_count),
        2 => read_state_f64_values(cursor, value_count),
        _ => Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "unsupported state representation",
        )),
    }
}

fn read_state_i64_values(cursor: &mut Cursor<'_>, count: usize) -> Result<(), HbpParseError> {
    for _ in 0..count {
        let _ = cursor
            .i64()
            .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "state entry", msg))?;
    }
    Ok(())
}

fn read_state_f64_values(cursor: &mut Cursor<'_>, count: usize) -> Result<(), HbpParseError> {
    for _ in 0..count {
        let _ = cursor
            .f64()
            .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "state entry", msg))?;
    }
    Ok(())
}

fn validate_state_cursor_end(
    state_cursor: &Cursor<'_>,
    entry_end: usize,
) -> Result<(), HbpParseError> {
    if state_cursor.pos != entry_end {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "state entry length mismatch",
        ));
    }
    Ok(())
}

fn validate_required_state_flag(required_flag: u8) -> Result<(), HbpParseError> {
    if required_flag != 1 {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "required state marked optional",
        ));
    }
    Ok(())
}

fn read_state_u8(cursor: &mut Cursor<'_>) -> Result<u8, HbpParseError> {
    cursor
        .u8()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "state entry", msg))
}

fn read_state_u16(cursor: &mut Cursor<'_>) -> Result<u16, HbpParseError> {
    cursor
        .u16()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "state entry", msg))
}

fn read_state_u32(cursor: &mut Cursor<'_>) -> Result<u32, HbpParseError> {
    cursor
        .u32()
        .map_err(|msg| map_cursor_err(HbpFormatErrorCode::HbpE013, "state entry", msg))
}

fn validate_payload_consumed(cursor: &Cursor<'_>, payload_len: usize) -> Result<(), HbpParseError> {
    if cursor.pos != payload_len {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            "payload has trailing bytes",
        ));
    }
    Ok(())
}

fn validate_required_state_ids(state_ids_seen: &HashSet<u16>) -> Result<(), HbpParseError> {
    if let Some(missing) = REQUIRED_STATE_IDS
        .iter()
        .find(|state_id| !state_ids_seen.contains(state_id))
    {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE013,
            format!("required state id missing: {missing}"),
        ));
    }
    Ok(())
}

#[cfg(test)]
mod interval_tests {
    use super::*;

    #[test]
    fn reject_corrupt_or_unbalanced_interval_payloads() {
        let count = 863_u32.to_le_bytes();
        assert!(
            read_counted_payload_f64_values(&mut Cursor::new(&count, 0), 864, "count").is_err()
        );
        for x in [f64::NAN, f64::INFINITY, -1.] {
            assert!(validate_hourly_surface(&[x], "amount").is_err());
        }
        let mut water = [0.; 24];
        let mut mass = [0.; 24];
        water[23] = 2.;
        mass[23] = 3.;
        let valid = |r: &[[f64; 6]; 144]| {
            validate_intervals(r, &water, &mass, &[0.5, 0., 0., 0., 1.]).is_ok()
        };
        let mut rows = [[0.; 6]; 144];
        rows[141] = [1., 1., 0., 0., 0., 0.];
        rows[143] = [1., 0., 0., 0., 0., 2.];
        assert!(valid(&rows));
        for (i, k) in [(141, 0), (141, 1), (143, 5)] {
            let mut bad = rows;
            bad[i][k] += 1.;
            assert!(!valid(&bad));
        }
        rows[141].swap(1, 2);
        assert!(!valid(&rows));
        rows[141].swap(1, 2);
        rows[141][0] = 0.;
        rows[142][0] = 1.;
        assert!(!valid(&rows));
    }
}

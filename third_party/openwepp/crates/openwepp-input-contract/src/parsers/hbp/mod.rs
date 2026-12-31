// Modified by Roger Lew for WEPP-Forest, December 2026. Derived from openWEPP ce22bcd (Apache-2.0).
#![allow(
    clippy::cast_lossless,
    clippy::cast_possible_truncation,
    clippy::case_sensitive_file_extension_comparisons,
    clippy::items_after_statements,
    clippy::match_same_arms,
    clippy::missing_errors_doc,
    clippy::module_name_repetitions,
    clippy::redundant_closure_for_method_calls,
    clippy::too_many_lines
)]

use std::fs;
use std::path::Path;

mod cursor;
mod error;
mod helpers;
mod internal_types;
mod layout_parser;
mod path;
mod payload_validator;
pub mod recharge;
mod replay;
pub use replay::{HbpReplay, HbpYearRange};
mod types;

use layout_parser::parse_layout;
use path::resolve_path;
use payload_validator::validate_payload;

use cursor::Cursor;
pub use error::{HbpFormatErrorCode, HbpParseError};
use helpers::{
    crc32c, decode_zlib_block, expected_dims, expected_state_schema, format_violation,
    key_in_year_table, map_cursor_err, scaled_i64_to_f64, u64_to_usize, validate_year_table,
};
use internal_types::{DirectoryEntry, EntryPayload, Layout, PayloadBlockEntry, YearEntry};
pub const POLLUTANT_MINOR: u16 = 3;
pub const POLLUTANT_PRODUCER: &str = "wepp-forest-rs/interval-pollutants-v1";
pub use types::{
    Constituent, HbpDirectoryEntry, HbpLatestEventPayload, HbpLatestEventState, HbpNoEventKind,
    HbpNoEventPayload, HbpParseOptions, HbpParseResult, HbpPathResolution, HbpPayloadBlock,
    HbpPayloadLocator, HbpSchemaProfile, HbpWarning, HbpWarningCode, HbpYearEntry, validate_panel,
};

pub(super) const MAGIC: &[u8; 8] = b"WFPHBP01";
pub(super) const FOOTER_MAGIC: &[u8; 8] = b"ENDHBP01";
pub(super) const SUPPORTED_MAJOR_V1: u16 = 1;
// SC-INFILE-HBP-001 v0.2.0 / ADR-0036: minor 1 adds the paired hourly
// EVENT surfaces (`hourly_runoff_volume_m3[24]` + `hourly_sediment_mass_kg[24]`).
pub(super) const SUPPORTED_MINOR_V1: u16 = 1;
pub(super) const SUPPORTED_MAJOR_V2: u16 = 2;
pub(super) const SUPPORTED_MINOR_V2: u16 = 2;
pub(super) const PAYLOAD_CODEC_ZLIB: u8 = 1;
pub(super) const DIM_SCALAR: u8 = 0;
pub(super) const DIM_NOFE: u8 = 1;
pub(super) const DIM_NOFE_LAYERS: u8 = 2;
pub(super) const SCALE_I64: f64 = 1e-9;

pub(super) const REQUIRED_STATE_IDS: &[u16] = &[
    1, 2, 3, 4, 5, 6, 7, 100, 101, 102, 103, 104, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209,
    210, 300, 900, 901,
];

pub(super) fn parse_hbp_from_bytes_internal(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
) -> Result<(HbpParseResult, Option<HbpLatestEventState>), HbpParseError> {
    let mut latest = None;
    let parsed = visit_hbp_days(bytes, source_path, options, |day| latest = Some(day))?;
    Ok((parsed, latest))
}

pub fn visit_hbp_days(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
    visit: impl FnMut(HbpLatestEventState),
) -> Result<HbpParseResult, HbpParseError> {
    visit_hbp_days_with_event_layout(
        bytes,
        source_path,
        options,
        EventLayout::HourlySurfaces,
        visit,
    )
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum EventLayout {
    HourlySurfaces,
    ForestSources,
}

#[derive(Clone, Copy)]
enum Producer {
    HistoricalRust,
    Hourly,
    Sources,
    Other,
}

pub fn visit_hbp_days_with_event_layout(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
    event_layout: EventLayout,
    mut visit: impl FnMut(HbpLatestEventState),
) -> Result<HbpParseResult, HbpParseError> {
    read_hbp(
        bytes,
        source_path,
        options,
        event_layout,
        Visitor::Day(&mut visit),
    )
}

/// A provisional year, including all directory slots (even common-year padding).
/// Direct schema 1 payloads have no compressed block.
pub struct HbpYear<'a> {
    pub block: Option<&'a HbpPayloadBlock>,
    pub area_m2: f64,
    pub days: Vec<HbpLatestEventState>,
}

/// Validate a shard with one raw year live at a time. The input bytes and
/// directory still span the file. Stage results privately until success:
/// a later block can invalidate the entire shard, and the final EVENT
/// profile may only be known after a dry first year.
pub fn scan_hbp_years(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
    event_layout: EventLayout,
    mut stage: impl FnMut(HbpYear<'_>),
) -> Result<HbpParseResult, HbpParseError> {
    read_hbp(
        bytes,
        source_path,
        options,
        event_layout,
        Visitor::Year(&mut stage),
    )
}

enum Visitor<'a> {
    Day(&'a mut dyn FnMut(HbpLatestEventState)),
    Year(&'a mut dyn FnMut(HbpYear<'_>)),
}

fn checked_day(
    data: &[u8],
    layout: &Layout,
    entry: &DirectoryEntry,
    event_layout: EventLayout,
    profile: &mut Option<EventLayout>,
) -> Result<HbpLatestEventState, HbpParseError> {
    let payload_validation = validate_payload(data, layout, entry, event_layout, profile)?;
    let year = entry.calendar_year;
    if layout.schema_major == 2
        && layout.schema_minor >= 2
        && entry.julian_day == 366
        && (year % 4 != 0 || year % 100 == 0 && year % 400 != 0)
        && !matches!(&payload_validation.latest_event_state, HbpLatestEventState::NoEvent(e)
                if e.source_event_kind == HbpNoEventKind::NoEvent
                    && e.baseflow_volume_m3 == 0. && e.deep_seepage_volume_m3 == 0.)
    {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE006,
            "invalid common-year padding",
        ));
    }
    Ok(payload_validation.latest_event_state)
}

fn check_directory_and_id(layout: &Layout, options: HbpParseOptions) -> Result<(), HbpParseError> {
    if layout.schema_major == SUPPORTED_MAJOR_V2 {
        layout_parser::validate_schema2_day_slices(&layout.entries, &layout.payload_blocks)?;
    }
    if let Some(expected_id) = options.expected_hillslope_id
        && layout.hillslope_id != expected_id
    {
        return Err(HbpParseError::HillslopeIdMismatch {
            expected: expected_id,
            found: layout.hillslope_id,
        });
    }

    Ok(())
}

fn validate_days(
    bytes: &[u8],
    layout: &Layout,
    payload_blocks: &[HbpPayloadBlock],
    options: HbpParseOptions,
    event_layout: EventLayout,
    visitor: Visitor<'_>,
) -> Result<Option<EventLayout>, HbpParseError> {
    let mut profile = None;
    let mut entries = layout.entries.as_slice();
    match visitor {
        Visitor::Day(visit) => {
            // Check every block before the first externally visible callback.
            let raw = layout
                .payload_blocks
                .iter()
                .map(|block| layout_parser::decode_block(bytes, block))
                .collect::<Result<Vec<_>, _>>()?;
            check_directory_and_id(layout, options)?;
            for (index, year) in layout.years.iter().enumerate() {
                let data = raw.get(index).map_or(bytes, Vec::as_slice);
                let (days, rest) = entries.split_at(usize::from(year.days_in_year));
                entries = rest;
                for entry in days {
                    visit(checked_day(
                        data,
                        layout,
                        entry,
                        event_layout,
                        &mut profile,
                    )?);
                }
            }
        }
        Visitor::Year(stage) => {
            // A later bad block outranks directory, identity and day errors.
            // On failure finish only the remaining block checks.
            let mut pending = check_directory_and_id(layout, options);
            for (index, year) in layout.years.iter().enumerate() {
                let raw = layout
                    .payload_blocks
                    .get(index)
                    .map(|block| layout_parser::decode_block(bytes, block))
                    .transpose()?;
                if pending.is_err() {
                    continue;
                }
                let data = raw.as_deref().unwrap_or(bytes);
                let (days, rest) = entries.split_at(usize::from(year.days_in_year));
                entries = rest;
                let mut records = Vec::with_capacity(days.len());
                pending = days.iter().try_for_each(|entry| {
                    records.push(checked_day(
                        data,
                        layout,
                        entry,
                        event_layout,
                        &mut profile,
                    )?);
                    Ok(())
                });
                drop(raw);
                if pending.is_ok() {
                    stage(HbpYear {
                        block: payload_blocks.get(index),
                        area_m2: layout.area_m2,
                        days: records,
                    });
                }
            }
            pending?;
        }
    }
    Ok(profile)
}

fn read_hbp(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
    event_layout: EventLayout,
    visitor: Visitor<'_>,
) -> Result<HbpParseResult, HbpParseError> {
    let (resolved_path, path_resolution, warnings) = resolve_path(source_path)?;
    let layout = parse_layout(bytes)?;
    let payload_blocks = layout
        .payload_blocks
        .iter()
        .map(|entry| HbpPayloadBlock {
            payload_block_id: entry.payload_block_id,
            sim_year_index: entry.sim_year_index,
            block_day_slot_count: entry.block_day_slot_count,
            represented_day_count: entry.represented_day_count,
            stored_block_offset_bytes: entry.stored_block_offset as u64,
            stored_block_length_bytes: entry.stored_block_length as u32,
            raw_block_length_bytes: entry.raw_block_length as u32,
            payload_codec: entry.payload_codec,
            stored_block_crc32c: entry.stored_block_crc32c,
            raw_block_crc32c: entry.raw_block_crc32c,
        })
        .collect::<Vec<_>>();

    let profile = validate_days(
        bytes,
        &layout,
        &payload_blocks,
        options,
        event_layout,
        visitor,
    )?;

    let year_entries = layout
        .years
        .iter()
        .map(|entry| HbpYearEntry {
            sim_year_index: entry.sim_year_index,
            calendar_year: entry.calendar_year,
            days_in_year: entry.days_in_year,
            first_julian_day: entry.first_julian_day,
            last_julian_day: entry.last_julian_day,
            single_storm_flag: entry.single_storm_flag,
        })
        .collect::<Vec<_>>();

    let directory_entries = layout
        .entries
        .iter()
        .map(|entry| {
            let payload = match entry.payload {
                EntryPayload::SchemaV1 {
                    payload_offset,
                    payload_length,
                    payload_crc32c,
                } => HbpPayloadLocator::Schema1 {
                    payload_offset_bytes: payload_offset as u64,
                    payload_length_bytes: payload_length as u32,
                    payload_crc32c,
                },
                EntryPayload::SchemaV2 {
                    payload_block_id,
                    day_in_block_index,
                    raw_payload_offset,
                    raw_payload_length,
                    raw_payload_crc32c,
                } => HbpPayloadLocator::Schema2 {
                    payload_block_id: payload_block_id as u32,
                    day_in_block_index,
                    raw_payload_offset_in_block_bytes: raw_payload_offset as u32,
                    raw_payload_length_bytes: raw_payload_length as u32,
                    raw_payload_crc32c,
                },
            };

            HbpDirectoryEntry {
                sim_year_index: entry.sim_year_index,
                calendar_year: entry.calendar_year,
                julian_day: entry.julian_day,
                event_kind: entry.event_kind,
                payload,
            }
        })
        .collect::<Vec<_>>();

    let schema_profile = if layout.schema_major == SUPPORTED_MAJOR_V2 {
        HbpSchemaProfile::Schema2x
    } else {
        HbpSchemaProfile::Schema1x
    };

    Ok(HbpParseResult {
        pollutants: layout.pollutants,
        hourly_surfaces: layout.schema_minor >= 1
            && (profile == Some(EventLayout::HourlySurfaces)
                || matches!(layout.producer, Producer::Hourly)),
        area_m2: layout.area_m2,
        resolved_path,
        path_resolution,
        schema_profile,
        schema_major: layout.schema_major,
        schema_minor: layout.schema_minor,
        hillslope_id: layout.hillslope_id,
        nyear: layout.nyear,
        begin_year: layout.begin_year,
        npart: layout.npart,
        particle_diameter_m: layout.particle_diameter_m.clone(),
        nofe: layout.nofe,
        max_layers: layout.max_layers,
        simulation_mode: layout.simulation_mode,
        record_count: layout.entries.len() as u32,
        block_count: layout.payload_blocks.len() as u32,
        year_entries,
        directory_entries,
        payload_blocks,
        warnings,
    })
}

pub fn parse_hbp_from_bytes(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
) -> Result<HbpParseResult, HbpParseError> {
    let (parsed, _) = parse_hbp_from_bytes_internal(bytes, source_path, options)?;
    Ok(parsed)
}

pub fn parse_hbp_from_bytes_with_latest_event_payload(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
) -> Result<(HbpParseResult, Option<HbpLatestEventPayload>), HbpParseError> {
    let (parsed, latest_event_state) =
        parse_hbp_from_bytes_with_latest_event_state(bytes, source_path, options)?;
    Ok((parsed, latest_payload_from_state(latest_event_state)))
}

fn latest_payload_from_state(
    latest_event_state: Option<HbpLatestEventState>,
) -> Option<HbpLatestEventPayload> {
    match latest_event_state {
        Some(HbpLatestEventState::EventPayload(payload)) => Some(payload),
        Some(HbpLatestEventState::NoEvent(_)) | None => None,
    }
}

pub fn parse_hbp_from_bytes_with_latest_event_state(
    bytes: &[u8],
    source_path: &Path,
    options: HbpParseOptions,
) -> Result<(HbpParseResult, Option<HbpLatestEventState>), HbpParseError> {
    parse_hbp_from_bytes_internal(bytes, source_path, options)
}

pub fn parse_hbp_from_path(
    path: impl AsRef<Path>,
    options: HbpParseOptions,
) -> Result<HbpParseResult, HbpParseError> {
    let (resolved_path, _path_resolution, _warnings) = resolve_path(path.as_ref())?;
    let bytes = fs::read(&resolved_path).map_err(|source| HbpParseError::InputOpenError {
        path: resolved_path.clone(),
        source,
    })?;
    parse_hbp_from_bytes(&bytes, path.as_ref(), options)
}

pub fn parse_hbp_from_path_with_latest_event_payload(
    path: impl AsRef<Path>,
    options: HbpParseOptions,
) -> Result<(HbpParseResult, Option<HbpLatestEventPayload>), HbpParseError> {
    let (parsed, latest_event_state) = parse_hbp_from_path_with_latest_event_state(path, options)?;
    Ok((parsed, latest_payload_from_state(latest_event_state)))
}

pub fn parse_hbp_from_path_with_latest_event_state(
    path: impl AsRef<Path>,
    options: HbpParseOptions,
) -> Result<(HbpParseResult, Option<HbpLatestEventState>), HbpParseError> {
    let (resolved_path, _path_resolution, _warnings) = resolve_path(path.as_ref())?;
    let bytes = fs::read(&resolved_path).map_err(|source| HbpParseError::InputOpenError {
        path: resolved_path.clone(),
        source,
    })?;
    parse_hbp_from_bytes_with_latest_event_state(&bytes, path.as_ref(), options)
}

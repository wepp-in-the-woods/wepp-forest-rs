// Modified by Roger Lew for WEPP-Forest, December 2026. Derived from openWEPP ce22bcd (Apache-2.0).
use flate2::read::ZlibDecoder;

use super::{
    DIM_NOFE, DIM_NOFE_LAYERS, DIM_SCALAR, DirectoryEntry, HbpFormatErrorCode, HbpParseError,
    Layout, SUPPORTED_MAJOR_V2, YearEntry,
};

pub(super) fn format_violation(
    code: HbpFormatErrorCode,
    detail: impl Into<String>,
) -> HbpParseError {
    HbpParseError::FormatViolation {
        code,
        detail: detail.into(),
    }
}

pub(super) fn map_cursor_err(
    code: HbpFormatErrorCode,
    context: &'static str,
    msg: &'static str,
) -> HbpParseError {
    format_violation(code, format!("{context}: {msg}"))
}

// Keep all HBP integrity checks. Use hardware CRC32C where supported.
pub(super) use crc32c::crc32c;

pub(super) fn expected_state_schema(state_id: u16) -> Option<(u8, u8, u16, u8, u8)> {
    match state_id {
        1 => Some((1, 1, 1, 1, DIM_NOFE)),
        2 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        3 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        4 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        5 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        6 => Some((1, 2, 3, 2, DIM_NOFE_LAYERS)),
        7 => Some((1, 2, 3, 2, DIM_NOFE_LAYERS)),
        100 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        101 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        102 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        103 => Some((1, 1, 2, 1, DIM_NOFE)),
        104 => Some((1, 1, 2, 1, DIM_NOFE)),
        200 => Some((1, 1, 2, 1, DIM_NOFE)),
        201 => Some((1, 2, 4, 1, DIM_NOFE)),
        202 => Some((1, 1, 2, 1, DIM_NOFE)),
        203 => Some((1, 1, 2, 1, DIM_NOFE)),
        204 => Some((1, 1, 2, 1, DIM_NOFE)),
        205 => Some((1, 1, 2, 1, DIM_NOFE)),
        206 => Some((1, 1, 2, 1, DIM_NOFE)),
        207 => Some((1, 1, 2, 1, DIM_NOFE)),
        208 => Some((1, 1, 2, 1, DIM_NOFE)),
        209 => Some((1, 1, 2, 1, DIM_NOFE)),
        210 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        300 => Some((1, 1, 5, 0, DIM_SCALAR)),
        900 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        901 => Some((1, 1, 2, 2, DIM_NOFE_LAYERS)),
        _ => None,
    }
}

pub(super) fn expected_dims(dims_kind: u8, layout: &Layout) -> Result<Vec<u32>, HbpParseError> {
    match dims_kind {
        DIM_SCALAR => Ok(vec![]),
        DIM_NOFE => Ok(vec![u32::from(layout.nofe)]),
        DIM_NOFE_LAYERS => Ok(vec![u32::from(layout.nofe), u32::from(layout.max_layers)]),
        _ => Err(format_violation(
            HbpFormatErrorCode::HbpE009,
            "unknown registry dimension kind",
        )),
    }
}

pub(super) fn decode_zlib_block(
    source: &[u8],
    expected_raw_length: usize,
) -> Result<Vec<u8>, HbpParseError> {
    let decoder = ZlibDecoder::new(source);
    let mut raw = Vec::new();
    use std::io::Read;
    // A single extra byte detects overrun without expanding the rest of
    // a malformed stream. Never reserve an unverified raw length up front.
    decoder
        .take(expected_raw_length as u64 + 1)
        .read_to_end(&mut raw)
        .map_err(|_| {
            format_violation(HbpFormatErrorCode::HbpE011, "schema 2.x zlib decode failed")
        })?;
    if raw.len() != expected_raw_length {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE011,
            "schema 2.x zlib decoded length mismatch",
        ));
    }
    Ok(raw)
}

pub(super) fn u64_to_usize(value: u64, field_name: &str) -> Result<usize, HbpParseError> {
    usize::try_from(value).map_err(|_| {
        format_violation(
            HbpFormatErrorCode::HbpE013,
            format!("{field_name} exceeds platform limits"),
        )
    })
}

pub(super) fn scaled_i64_to_f64(value: i64) -> Result<f64, HbpParseError> {
    value.to_string().parse::<f64>().map_err(|_| {
        format_violation(
            HbpFormatErrorCode::HbpE013,
            "failed converting scaled i64 payload value to f64",
        )
    })
}

pub(super) fn key_in_year_table(entry: &DirectoryEntry, years: &[YearEntry]) -> bool {
    // validate_year_table already established ordered, one-based indices.
    let Some(index) = entry.sim_year_index.checked_sub(1) else {
        return false;
    };
    years.get(index as usize).is_some_and(|year| {
        entry.calendar_year == year.calendar_year
            && entry.julian_day >= year.first_julian_day
            && entry.julian_day <= year.last_julian_day
    })
}

pub(super) fn validate_year_table(
    years: &[YearEntry],
    nyear: u32,
    schema_major: u16,
    simulation_mode: u8,
) -> Result<u32, HbpParseError> {
    if years.len() != nyear as usize {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE008,
            "year table count mismatch",
        ));
    }

    if matches!(schema_major, SUPPORTED_MAJOR_V2 | 3) && simulation_mode != 1 {
        return Err(format_violation(
            HbpFormatErrorCode::HbpE008,
            "schema 2.0 requires simulation_mode = 1",
        ));
    }

    let mut expected_record_count = 0u32;
    for (index, year) in years.iter().enumerate() {
        if year.sim_year_index != (index + 1) as u32 {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE008,
                "year table sim_year_index must be one-based and ordered",
            ));
        }
        if year.days_in_year < 1 {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE008,
                "year table days_in_year must be positive",
            ));
        }
        if year.first_julian_day < 1 || year.last_julian_day < year.first_julian_day {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE008,
                "year table julian-day range is invalid",
            ));
        }
        if year.days_in_year != (year.last_julian_day - year.first_julian_day + 1) {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE008,
                "year table days_in_year must match julian-day range",
            ));
        }
        if matches!(schema_major, SUPPORTED_MAJOR_V2 | 3) {
            if year.days_in_year != 366 {
                return Err(format_violation(
                    HbpFormatErrorCode::HbpE008,
                    "schema 2.0 year table days_in_year must be 366",
                ));
            }
            if year.first_julian_day != 1 || year.last_julian_day != 366 {
                return Err(format_violation(
                    HbpFormatErrorCode::HbpE008,
                    "schema 2.0 year table range must be 1..366",
                ));
            }
            if year.single_storm_flag != 0 {
                return Err(format_violation(
                    HbpFormatErrorCode::HbpE008,
                    "schema 2.0 single_storm_flag must be 0",
                ));
            }
        }
        expected_record_count = expected_record_count
            .checked_add(u32::from(year.days_in_year))
            .ok_or_else(|| {
                format_violation(HbpFormatErrorCode::HbpE008, "year table day count overflow")
            })?;
    }

    Ok(expected_record_count)
}

#[cfg(test)]
mod tests {
    use super::*;
    use flate2::{Compression, write::ZlibEncoder};
    use std::io::Write;

    #[test]
    fn decoded_block_length_must_be_exact() {
        let mut encoder = ZlibEncoder::new(Vec::new(), Compression::fast());
        let bytes = vec![0; 65536];
        encoder.write_all(&bytes).unwrap();
        let compressed = encoder.finish().unwrap();
        assert_eq!(decode_zlib_block(&compressed, bytes.len()).unwrap(), bytes);
        for expected in [1, bytes.len() - 1, bytes.len() + 1, u32::MAX as usize] {
            let error = decode_zlib_block(&compressed, expected).unwrap_err();
            assert!(matches!(error, HbpParseError::FormatViolation {
                code: HbpFormatErrorCode::HbpE011, detail
            } if detail == "schema 2.x zlib decoded length mismatch"));
        }
    }
}

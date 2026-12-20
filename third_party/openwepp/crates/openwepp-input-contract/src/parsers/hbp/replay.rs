// WEPP-Forest extension to the openWEPP HBP parser, December 2026.
use super::{
    EventLayout, HbpFormatErrorCode, HbpLatestEventState, HbpParseError, HbpParseOptions,
    HbpParseResult, HbpPayloadLocator, HbpYear, decode_zlib_block, format_violation,
    payload_validator, scan_hbp_years,
};
use sha2::{Digest, Sha256};
use std::{ops::Range, path::Path};

/// An original byte range, with the digest kept by the validated index.
pub struct HbpYearRange {
    pub stored: Range<usize>,
    pub raw_bytes: usize,
    pub slots: u16,
    pub events: u16,
    digest: [u8; 32],
}

/// Replay only bytes identical to those accepted during the complete scan.
/// Retain particle diameters and the final EVENT profile, never a day directory.
pub struct HbpReplay {
    years: Vec<HbpYearRange>,
    particles: Vec<f64>,
    profile: EventLayout,
    compressed: bool,
}

impl HbpReplay {
    /// The callback has the same provisional semantics as `scan_hbp_years`.
    /// Discard the returned full metadata after any cross-hill checks.
    pub fn index(
        bytes: &[u8],
        path: &Path,
        options: HbpParseOptions,
        event_layout: EventLayout,
        stage: impl FnMut(HbpYear<'_>),
    ) -> Result<(HbpParseResult, Self), HbpParseError> {
        let meta = scan_hbp_years(bytes, path, options, event_layout, stage)?;
        let mut years = Vec::with_capacity(meta.year_entries.len());
        let mut entries = meta.directory_entries.as_slice();
        for (i, year) in meta.year_entries.iter().enumerate() {
            let (days, rest) = entries.split_at(usize::from(year.days_in_year));
            entries = rest;
            // Both profiles have validated contiguous coverage. Direct
            // payloads can have shorter years and no compression table.
            let (stored, raw_bytes) = if let Some(block) = meta.payload_blocks.get(i) {
                let start = block.stored_block_offset_bytes as usize;
                (
                    start..start + block.stored_block_length_bytes as usize,
                    block.raw_block_length_bytes as usize,
                )
            } else {
                let HbpPayloadLocator::Schema1 {
                    payload_offset_bytes: first,
                    ..
                } = days[0].payload
                else {
                    unreachable!("direct payloads required by schema 1")
                };
                let HbpPayloadLocator::Schema1 {
                    payload_offset_bytes: last,
                    payload_length_bytes,
                    ..
                } = days[days.len() - 1].payload
                else {
                    unreachable!("direct payloads required by schema 1")
                };
                let stored = first as usize..last as usize + payload_length_bytes as usize;
                let len = stored.len();
                (stored, len)
            };
            years.push(HbpYearRange {
                digest: Sha256::digest(&bytes[stored.clone()]).into(),
                stored,
                raw_bytes,
                slots: year.days_in_year,
                events: days.iter().filter(|d| d.event_kind == 2).count() as u16,
            });
        }
        let index = Self {
            years,
            particles: meta.particle_diameter_m.clone(),
            profile: if meta.hourly_surfaces {
                EventLayout::HourlySurfaces
            } else {
                EventLayout::ForestSources
            },
            compressed: meta.schema_major == 2,
        };
        Ok((meta, index))
    }

    #[must_use]
    pub fn years(&self) -> &[HbpYearRange] {
        &self.years
    }

    /// Heap storage owned by this index, excluding the inline value.
    #[must_use]
    pub fn heap_bytes(&self) -> usize {
        self.years.capacity() * size_of::<HbpYearRange>()
            + self.particles.capacity() * size_of::<f64>()
    }

    /// Supply the original bytes for a zero-based year. No metadata or
    /// checksums from the reopened file are used as validation evidence.
    pub fn decode(
        &self,
        year: usize,
        stored: &[u8],
    ) -> Result<Vec<HbpLatestEventState>, HbpParseError> {
        let range = self.years.get(year).ok_or_else(|| {
            format_violation(
                HbpFormatErrorCode::HbpE011,
                "year outside validated HBP history",
            )
        })?;
        if stored.len() != range.stored.len() || Sha256::digest(stored)[..] != range.digest {
            return Err(format_violation(
                HbpFormatErrorCode::HbpE012,
                "annual payload changed after HBP validation",
            ));
        }
        let raw;
        let data = if self.compressed {
            raw = decode_zlib_block(stored, range.raw_bytes)?;
            &raw[..]
        } else {
            stored
        };
        payload_validator::replay_days(data, range.slots, &self.particles, self.profile)
    }
}

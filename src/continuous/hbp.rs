//! Daily 2.0, Forest SRC3 2.1, withdrawal intervals 2.2/2.3 and recharge 3.0.
use super::Daily;
use flate2::{Compression, write::ZlibEncoder};
use openwepp_input_contract::parsers::hbp::recharge;
use std::io::{self, Write};
const REGISTRY: &[(u16, u8, u16, u8, &str)] = &[
    (1, 1, 1, 1, "ofe_layer_count"),
    (2, 1, 2, 2, "soil_layer_thickness_m"),
    (3, 1, 2, 2, "soil_layer_bottom_depth_m"),
    (4, 1, 2, 2, "soil_upper_limit_storage_m"),
    (5, 1, 2, 2, "soil_field_capacity_storage_m"),
    (6, 2, 3, 2, "residual_water_content_m3_m3"),
    (7, 2, 3, 2, "field_capacity_water_content_m3_m3"),
    (100, 1, 2, 2, "available_soil_water_storage_m"),
    (101, 1, 2, 2, "frozen_soil_water_storage_m"),
    (102, 1, 2, 2, "frozen_soil_layer_thickness_m"),
    (103, 1, 2, 1, "plant_interception_carryover_m"),
    (104, 1, 2, 1, "residue_interception_storage_m"),
    (200, 1, 2, 1, "snowpack_depth_m"),
    (201, 2, 4, 1, "snowpack_density_kg_m3"),
    (202, 1, 2, 1, "frost_depth_m"),
    (203, 1, 2, 1, "thaw_depth_m"),
    (204, 1, 2, 1, "top_frost_depth_m"),
    (205, 1, 2, 1, "top_thaw_depth_m"),
    (206, 1, 2, 1, "sandwiched_frost_thickness_m"),
    (207, 1, 2, 1, "surface_thaw_ponded_water_m"),
    (208, 1, 2, 1, "bottom_profile_water_m"),
    (209, 1, 2, 1, "frost_heave_water_m"),
    (210, 1, 2, 2, "new_unfrozen_water_in_frozen_zone_m"),
    (300, 1, 5, 0, "linear_reservoir_groundwater_storage_m3"),
    (900, 1, 2, 2, "soil_liquid_water_storage_m"),
    (901, 1, 2, 2, "frozen_soil_water_equivalent_m"),
];
type Bytes = Vec<u8>;
macro_rules! put { ($buf:expr, $($x:expr),+ ) => {{ $( $buf.extend(($x).to_le_bytes()); )+ }} }
fn string(b: &mut Bytes, s: &str) {
    put!(b, s.len() as u32);
    b.extend(s.bytes());
}
fn digest(b: &mut Bytes, s: &str) {
    for i in (0..s.len()).step_by(2) {
        b.push(u8::from_str_radix(&s[i..i + 2], 16).unwrap());
    }
}
fn crc(b: &[u8]) -> u32 {
    const TABLE: [u32; 256] = {
        let mut t = [0; 256];
        let mut i = 0;
        while i < 256 {
            let mut c = i as u32;
            let mut j = 0;
            while j < 8 {
                c = (c >> 1) ^ ((0u32.wrapping_sub(c & 1)) & 0x82f63b78);
                j += 1;
            }
            t[i] = c;
            i += 1;
        }
        t
    };
    !b.iter()
        .fold(!0u32, |c, &x| TABLE[((c as u8) ^ x) as usize] ^ (c >> 8))
}
// Reproduce the pass reader's 10^-9 SI resolution for independent hill reports.
pub(super) fn pass_value(v: f32) -> f64 {
    scaled(v.into()) as f64 * QUANTUM
}
// PS02 SI depth, volume and gross sediment fields use signed
// integers with nine decimal places. Hourly arrays remain binary64.
const QUANTUM: f64 = 1e-9;
fn scaled(v: f64) -> i64 {
    assert!(v.is_finite() && v.abs() < 9.22e9);
    (v / QUANTUM).round() as i64
}

pub(super) struct Record {
    pub hourly: Option<([f64; 24], [f64; 24])>,
    pub runoff_m: f32,
    pub tile_volume: f32,
    pub flux: crate::pass_day::HillDay,
    pub det: f64,
    pub dep: f64,
    pub year: i32,
    pub day: u16,
    pub seep: f32,
    pub bottom_drainage_m3: f64,
    pub tcs: f32,
    pub fractions: [f64; 5],
    pub area: f32,
}
// WATBAL/WATBAL_HOURLY report residual water separately in the
// unfrozen and frozen parts of each layer. Both stores are depths in m.
pub(super) fn water_stores(st: f32, ice: f32, wp: f32, dz: f32, frozen: f32) -> (f32, f32) {
    (st + wp * (dz - frozen), ice + wp * frozen)
}
pub(super) fn states(days: &[Daily], groundwater: Option<f32>) -> Bytes {
    let mut b = Bytes::new();
    for &(id, repr, unit, rank, _) in REGISTRY {
        if groundwater.is_none() && id == 300 {
            continue;
        }
        let mut entry = vec![1, repr];
        put!(entry, unit, rank);
        if rank > 0 {
            put!(entry, days.len() as u32);
        }
        if rank == 2 {
            put!(entry, 10u32);
        }
        if rank == 0 {
            put!(entry, scaled(groundwater.unwrap().into()));
        }
        for d in days.iter().filter(|_| rank > 0) {
            let mut bottom = 0.;
            for i in 0..if rank == 2 { 10 } else { 1 } {
                let frost = d.frost.as_ref();
                let active = frost.is_some_and(|f| f64::from(f.depth) > 0.001);
                let (frozen, new_water) = frost
                    .and_then(|f| f.layers.get(i))
                    .copied()
                    .unwrap_or_default();
                let v = match id {
                    // HBP 3.0 requires 1..=10 entries. A rock-only OFE
                    // has one zero-thickness, zero-stock reporting slot.
                    // The solver and Parquet have no mineral layers there.
                    1 => d.layers.len().max(1) as f32,
                    200 => d.snow_depth,
                    201 if d.snow_depth > 0. => d.snow_density,
                    202 => frost.filter(|_| active).map_or(0., |f| f.depth),
                    203 => frost.map_or(0., |f| f.thaw.max(0.)),
                    204 => frost.map_or(0., |f| f.top_frost.max(0.)),
                    205 => frost.map_or(0., |f| f.top_thaw.max(0.)),
                    206 => frost.map_or(0., |f| f.total_thickness.max(0.)),
                    207 => frost.map_or(0., |f| f.ponded.max(0.)),
                    208 => frost.map_or(0., |f| f.bottom_water.max(0.)),
                    _ => {
                        if let Some(l) = d.layers.get(i) {
                            bottom += l.dz;
                            match id {
                                2 => l.dz,
                                3 => bottom,
                                4 => l.ul,
                                5 => l.fc,
                                6 => l.wp,
                                7 => l.theta_fc,
                                100 => l.st,
                                101 if active => l.ice,
                                102 if active => frozen,
                                210 => new_water,
                                900 => water_stores(l.st, l.ice, l.wp, l.dz, frozen).0,
                                901 if active => water_stores(l.st, l.ice, l.wp, l.dz, frozen).1,
                                _ => 0.,
                            }
                        } else {
                            0.
                        }
                    }
                };
                if id == 1 {
                    put!(entry, v as i64);
                } else if repr == 2 {
                    put!(entry, v as f64);
                } else {
                    put!(entry, scaled(v.into()));
                }
            }
        }
        put!(b, id, entry.len() as u32);
        b.extend(entry);
    }
    b
}
#[derive(Default)]
pub(super) struct Writer {
    recharge: bool,
    minor: u16,
    forest_sources: bool,
    directory: Bytes,
    raw: Bytes,
    blocks: Vec<(Bytes, u32, u32)>,
    // Diagnostics only. Never accumulate sub-quantum flux into a later day.
    omitted_m3: [f64; 4],
    omitted_kg: [f64; 5],
}
pub(super) fn event_kind(surface: bool, slow: bool) -> u8 {
    if surface { 2 } else { u8::from(slow) }
}

impl Record {
    // The interval writer rounds water but retains the delivered class kg.
    // A suppressed surface EVENT carries neither across the pass boundary.
    pub(super) fn delivered_sediment(&self) -> Result<f64, &'static str> {
        if scaled(self.flux.surface.into()) == 0 {
            return Ok(0.);
        }
        let rows = self
            .flux
            .intervals
            .as_ref()
            .ok_or("missing interval arrivals")?;
        Ok(rows.iter().flat_map(|r| &r[1..]).sum())
    }

    pub(super) fn kind(&self) -> u8 {
        event_kind(
            self.flux.surface > 0.,
            self.flux.lateral > 0. || self.tile_volume > 0.,
        )
    }
    // SC-INFILE-HBP-001 section 8.5 uses the equivalent rectangle for hourly events.
    pub(super) fn peak(&self) -> f64 {
        self.hourly
            .as_ref()
            .map_or(f64::from(self.flux.peak), |(water, _)| {
                water.iter().copied().fold(0., f64::max) / 3600.
            })
    }
    pub(super) fn duration(&self) -> f64 {
        if self.hourly.is_some() {
            f64::from(self.flux.surface) / self.peak()
        } else {
            f64::from(self.flux.duration)
        }
    }
    pub(super) fn alpha(&self) -> f32 {
        (self.tcs * 3600. * self.flux.peak / self.flux.surface).max(self.tcs / 24.)
    }
}
impl Writer {
    pub fn recharge() -> Self {
        Self {
            recharge: true,
            ..Self::default()
        }
    }

    pub fn new(forest_sources: bool, hourly: bool) -> Self {
        Self {
            minor: if forest_sources {
                1
            } else if hourly {
                2
            } else {
                0
            },
            forest_sources,
            ..Self::default()
        }
    }

    pub fn append(&mut self, r: &Record, state: &[u8], first: i32, slot: u16) -> io::Result<()> {
        let year = (r.year - first + 1) as u32;
        // Only the binary format rounds. Never write an EVENT with
        // zero stored volume, or charge an omitted quantity to tomorrow.
        let surface = scaled(r.flux.surface.into());
        let lateral = scaled(r.flux.lateral.into());
        let tile = scaled(r.tile_volume.into());
        let padding = slot != r.day;
        let kind = if padding {
            0
        } else {
            event_kind(surface > 0, lateral > 0 || tile > 0)
        };
        if !padding {
            for (sum, volume) in self.omitted_m3.iter_mut().zip([
                r.flux.surface,
                r.flux.lateral,
                r.tile_volume,
                r.flux.base,
            ]) {
                if volume > 0. && scaled(volume.into()) == 0 {
                    *sum += f64::from(volume);
                }
            }
            if surface == 0 && r.flux.surface > 0. {
                for (sum, kg) in self.omitted_kg.iter_mut().zip(r.flux.classes) {
                    *sum += kg;
                }
            }
        }
        // If rounding changes the REAL volume at the inlet, express
        // hourly volumes, peak and concentrations on the stored volume.
        // Preserve the original mass, support and within-day shares.
        let stored = surface as f64 * QUANTUM;
        let raw = f64::from(r.flux.surface);
        let adjust = kind == 2 && stored as f32 != r.flux.surface;
        let water = if adjust { stored } else { raw };
        let ratio = if adjust { stored / raw } else { 1. };
        let mut p = Bytes::new();
        put!(
            p,
            year,
            r.year,
            slot,
            kind,
            self.minor,
            REGISTRY.len() as u16 - u16::from(self.recharge)
        );
        if kind == 2 {
            put!(
                p,
                r.duration(),
                r.tcs as f64,
                r.alpha() as f64,
                scaled(r.runoff_m.into()),
                surface
            );
        }
        if kind >= 1 {
            put!(
                p,
                scaled((r.flux.lateral / r.area).into()),
                lateral,
                scaled((r.tile_volume / r.area).into()),
                tile
            );
        }
        if kind == 2 {
            put!(p, r.peak() * ratio, scaled(r.det), scaled(r.dep), 5u32);
            for m in r.flux.classes {
                put!(p, m / water);
            }
            put!(p, 5u32);
            for f in r.fractions {
                put!(p, f);
            }
        }
        // openWEPP ADR-0036. Both arrays precede baseflow and seepage.
        if kind == 2 && (self.minor == 2 || self.recharge) {
            let (water, sediment) = r
                .hourly
                .as_ref()
                .ok_or_else(|| io::Error::other("missing hourly event"))?;
            for (series, factor) in [(water, ratio), (sediment, 1.)] {
                put!(p, series.len() as u32);
                for x in series {
                    put!(p, *x * factor);
                }
            }
            let rows = r
                .flux
                .intervals
                .as_ref()
                .ok_or_else(|| io::Error::other("missing interval arrivals"))?;
            put!(p, (rows.len() * 6) as u32);
            for row in rows.iter() {
                put!(p, row[0] * ratio);
                for &m in &row[1..] {
                    put!(p, m);
                }
            }
        }
        // The common-year placeholder repeats the closing state only.
        if self.recharge {
            let volume = if padding { 0. } else { r.bottom_drainage_m3 };
            if !volume.is_finite() || volume < 0. {
                return Err(io::Error::other("invalid accepted bottom drainage"));
            }
            put!(p, volume);
        } else if padding {
            put!(p, 0i64, 0i64);
        } else {
            put!(p, scaled(r.flux.base.into()), scaled(r.seep.into()));
        }
        // Forest hillslope_binary_pass_writer.f90 BUILD_PAYLOAD. This
        // extension is distinct from openWEPP's hourly surface arrays.
        if kind == 2 && self.forest_sources {
            put!(p, u8::from(r.flux.sources.is_some()));
            if let Some(src) = &r.flux.sources {
                put!(
                    p,
                    src.storm_volume as f64 * ratio,
                    src.storm_peak as f64 * ratio,
                    src.return_volume as f64 * ratio
                );
                for x in src.weights {
                    put!(p, x as f64 * ratio);
                }
            }
        }
        p.extend(state);
        put!(
            self.directory,
            year,
            r.year,
            slot,
            kind,
            year - 1,
            slot - 1,
            self.raw.len() as u32,
            p.len() as u32,
            crc(&p)
        );
        self.raw.extend(p);
        if slot == 366 {
            let mut z = ZlibEncoder::new(Bytes::new(), Compression::fast());
            z.write_all(&self.raw)?;
            self.blocks
                .push((z.finish()?, self.raw.len() as u32, crc(&self.raw)));
            self.raw.clear();
        }
        Ok(())
    }
    pub fn finish(
        self,
        out: &mut impl Write,
        id: u32,
        path: &str,
        cli: &str,
        first: i32,
        nofe: u16,
        area: f32,
        diam: [f64; 5],
        panel: &[crate::runfile::Constituent],
    ) -> io::Result<()> {
        let [surface, lateral, tile, base] = self.omitted_m3;
        if self.omitted_m3.iter().any(|&v| v > 0.) {
            eprintln!(
                "hill={id} below PS02 precision surface_m3={surface} lateral_m3={lateral} tile_m3={tile} base_m3={base} omitted_kg={:?}",
                self.omitted_kg
            );
        }
        let years = self.blocks.len() as u32;
        let mut b = b"WFPHBP01".to_vec();
        use openwepp_input_contract::parsers::hbp::{POLLUTANT_MINOR, POLLUTANT_PRODUCER};
        let minor = if panel.is_empty() {
            self.minor
        } else {
            POLLUTANT_MINOR
        };
        if self.recharge {
            put!(b, 3u16, 0u16, 1u8, 0u32);
            b.extend(recharge::SCHEMA_HASH);
            b.push(1);
            for s in [
                recharge::PRODUCER,
                path,
                "1970-01-01T00:00:00Z",
                recharge::ENCODING,
            ] {
                string(&mut b, s);
            }
            b.extend(recharge::REGISTRY_HASH);
        } else {
            put!(b, 2u16, minor, 1u8, 0u32);
            digest(
                &mut b,
                "f09eb5f380f007a03f7f04017b31ddfe2c3801866f85da7165f913ebb86a602a",
            );
            b.push(1);
            for s in [
                match (minor, self.forest_sources) {
                    (POLLUTANT_MINOR, _) => POLLUTANT_PRODUCER,
                    (1, true) => "wepp-forest-rs/sources-v1",
                    (2, false) => "wepp-forest-rs/interval-v1",
                    _ => "wepp-forest-rs",
                },
                path,
                "1970-01-01T00:00:00Z",
                "ps02-si-scaled-i64-v1",
            ] {
                string(&mut b, s);
            }
            digest(
                &mut b,
                "4ffee8e680e75f88ad0324fc12bd492f3e1823bc7f65fd455c2fa359e52f892c",
            );
        }
        put!(b, 0u32);
        let n = b.len();
        b[13..17].copy_from_slice(&(n as u32).to_le_bytes());
        let c = crc(&b);
        b[n - 4..].copy_from_slice(&c.to_le_bytes());
        put!(b, id, years, first, 5u16, nofe, 10u16);
        string(&mut b, "wepp-gregorian-v1");
        put!(b, 1u16, 1u8);
        string(&mut b, cli);
        put!(b, scaled(area.into()), 5u32);
        for x in diam {
            put!(b, x);
        }
        if panel.is_empty() {
            b.extend([0; 32]);
        } else {
            put!(b, panel.len() as u32);
            for c in panel {
                string(&mut b, &c.id);
                string(&mut b, &c.name);
                put!(
                    b,
                    c.surface_mg_l,
                    c.lateral_mg_l,
                    c.baseflow_mg_l,
                    c.sediment_mg_kg
                );
            }
        }
        put!(b, years);
        for y in 0..years {
            put!(b, y + 1, first + y as i32, 366u16, 1u16, 366u16, 0u8);
        }
        if self.recharge {
            b.extend(recharge::REGISTRY);
        } else {
            put!(b, REGISTRY.len() as u32);
            for &(id, repr, unit, rank, name) in REGISTRY {
                put!(b, id, 1u8, repr, unit, rank, rank);
                string(&mut b, name);
            }
        }
        let start = b.len();
        put!(b, years * 366);
        b.extend(self.directory);
        let dc = crc(&b[start..]);
        let mut offset = (b.len() + 4 + 37 * self.blocks.len()) as u64;
        let start = b.len();
        put!(b, years);
        for (i, (z, len, c)) in self.blocks.iter().enumerate() {
            put!(
                b,
                i as u32,
                i as u32 + 1,
                366u16,
                366u16,
                offset,
                z.len() as u32,
                *len,
                1u8,
                crc(z),
                *c
            );
            offset += z.len() as u64;
        }
        let tc = crc(&b[start..]);
        for (z, _, _) in self.blocks {
            b.extend(z);
        }
        put!(b, dc, tc);
        let pos = b.len();
        put!(b, 0u32, years * 366, years);
        b.extend(b"ENDHBP01");
        let c = crc(&b);
        b[pos..pos + 4].copy_from_slice(&c.to_le_bytes());
        out.write_all(&b)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Independent of GRNA and SLOSS. Keep the physical hours fixed and
    // vary only the daily cut. Use the same PS02 writer and parser as run.
    fn readback(
        pulses: &[(f32, f32, f32, usize, usize)],
        hourly: bool,
        forest: bool,
    ) -> Vec<openwepp_input_contract::parsers::hbp::HbpLatestEventState> {
        readback_with(pulses, hourly, forest, |_| {})
    }

    fn readback_with(
        pulses: &[(f32, f32, f32, usize, usize)],
        hourly: bool,
        forest: bool,
        edit: impl Fn(&mut Record),
    ) -> Vec<openwepp_input_contract::parsers::hbp::HbpLatestEventState> {
        use openwepp_input_contract::parsers::hbp;
        let mut writer = Writer::new(forest, hourly);
        append_year(&mut writer, 2000, pulses, hourly, forest, edit);
        let buf = finish_fixture(writer);
        let mut days = Vec::new();
        let layout = if forest {
            hbp::EventLayout::ForestSources
        } else {
            hbp::EventLayout::HourlySurfaces
        };
        hbp::visit_hbp_days_with_event_layout(
            &buf,
            std::path::Path::new("H1.hbp"),
            hbp::HbpParseOptions {
                expected_hillslope_id: Some(1),
            },
            layout,
            |d| days.push(d),
        )
        .unwrap();
        days
    }

    fn append_year(
        writer: &mut Writer,
        year: i32,
        pulses: &[(f32, f32, f32, usize, usize)],
        hourly: bool,
        forest: bool,
        edit: impl Fn(&mut Record),
    ) {
        // One OFE, ten layer slots. The synthetic pass has no stock changes.
        let mut state = Vec::new();
        for &(id, repr, unit, rank, _) in REGISTRY {
            let mut field = vec![1, repr];
            put!(field, unit, rank);
            if rank > 0 {
                put!(field, 1u32);
            }
            if rank == 2 {
                put!(field, 10u32);
            }
            field.resize(field.len() + if rank == 2 { 80 } else { 8 }, 0);
            put!(state, id, field.len() as u32);
            state.extend(field);
        }
        for day in 1..=366 {
            let (volume, lateral, tile, start, count) =
                pulses.get(day - 1).copied().unwrap_or((0., 0., 0., 0, 1));
            let transfer = super::super::Transfer {
                surface_volume: volume / 10.,
                lateral_volume: lateral,
                tile_volume: tile.into(),
                ..Default::default()
            };
            let depth = volume / 1000.;
            let (surface, lateral, kg) = transfer.outlet(10., 2. * f64::from(volume) / 10.);
            let mut water = [0.; 24];
            let mut mass = [0.; 24];
            water[start..start + count].fill(f64::from(surface) / count as f64);
            mass[start..start + count].fill(kg / count as f64);
            let mut record = Record {
                bottom_drainage_m3: 0.,
                hourly: (hourly && !forest && surface > 0.).then_some((water, mass)),
                flux: crate::pass_day::HillDay {
                    intervals: (hourly && !forest && surface > 0.).then(|| {
                        Box::new(std::array::from_fn(|i| {
                            let mut r = [mass[i / 6] / 30.; 6];
                            r[0] = water[i / 6] / 6.;
                            r
                        }))
                    }),
                    surface,
                    lateral,
                    base: if day <= pulses.len() { 0.003 } else { 0. },
                    classes: [kg / 5.; 5],
                    peak: surface / (3600. * count as f32),
                    duration: 3600. * count as f32,
                    ..Default::default()
                },
                year,
                day: day as u16,
                runoff_m: depth,
                tile_volume: tile,
                area: 1000.,
                tcs: 1.,
                seep: 0.,
                det: kg,
                dep: 0.,
                fractions: [0.2; 5],
            };
            if surface > 0. {
                edit(&mut record);
            }
            writer.append(&record, &state, 2000, day as u16).unwrap();
        }
    }

    fn finish_fixture(writer: Writer) -> Vec<u8> {
        let mut buf = Vec::new();
        writer
            .finish(
                &mut buf,
                1,
                "H1.hbp",
                "storm.cli",
                2000,
                1,
                1000.,
                [0.001; 5],
                &[],
            )
            .unwrap();
        buf
    }

    #[test]
    fn staged_years_preserve_dry_to_wet_profile_and_padding() {
        use openwepp_input_contract::parsers::hbp::*;
        for (hourly, forest) in [(false, false), (true, false), (false, true)] {
            let mut writer = Writer::new(forest, hourly);
            append_year(&mut writer, 2000, &[], hourly, forest, |_| {});
            append_year(
                &mut writer,
                2001,
                &[(1., 0.01, 0., 23, 1)],
                hourly,
                forest,
                |_| {},
            );
            let bytes = finish_fixture(writer);
            let path = std::path::Path::new("H1.hbp");
            let layout = if forest {
                EventLayout::ForestSources
            } else {
                EventLayout::HourlySurfaces
            };
            let mut eager = Vec::new();
            let expected = visit_hbp_days_with_event_layout(
                &bytes,
                path,
                HbpParseOptions::strict(),
                layout,
                |d| eager.push(d),
            )
            .unwrap();
            let mut staged = Vec::new();
            let (actual, index) =
                HbpReplay::index(&bytes, path, HbpParseOptions::strict(), layout, |year| {
                    assert_eq!(year.area_m2, expected.area_m2);
                    assert_eq!(
                        year.block,
                        Some(&expected.payload_blocks[staged.len() / 366])
                    );
                    assert_eq!(year.days.len(), 366);
                    staged.extend(year.days);
                })
                .unwrap();
            assert_eq!(actual, expected);
            assert_eq!(staged, eager);
            for (j, range) in index.years().iter().enumerate() {
                let stored = &bytes[range.stored.clone()];
                assert_eq!(range.events, j as u16);
                assert_eq!(
                    index.decode(j, stored).unwrap(),
                    eager[366 * j..366 * (j + 1)]
                );
                let mut changed = stored.to_vec();
                changed[0] ^= 1;
                for invalid in [&changed[..], &stored[1..]] {
                    let error = index.decode(j, invalid).unwrap_err();
                    assert_eq!(error.contract_error_id(), "HBP-E-012");
                }
            }
            assert!(index.decode(2, &[]).is_err());
        }
    }

    // Encode the same daily records as a direct schema 1.0 file. Keep
    // the real registry and metadata, replacing only the frame and CRCs.
    fn direct_fixture(volume: f32) -> Vec<u8> {
        use std::io::Read;
        let mut writer = Writer::new(false, false);
        append_year(
            &mut writer,
            2000,
            &[(volume, 0., 0., 0, 1)],
            false,
            false,
            |_| {},
        );
        let mut raw = Vec::new();
        flate2::read::ZlibDecoder::new(&writer.blocks[0].0[..])
            .read_to_end(&mut raw)
            .unwrap();
        let directory = writer.directory.clone();
        let mut bytes = finish_fixture(writer);
        let start = bytes
            .windows(directory.len())
            .position(|w| w == directory)
            .unwrap()
            - 4;
        bytes.truncate(start);
        bytes[8..10].copy_from_slice(&1u16.to_le_bytes());
        let end = u32::from_le_bytes(bytes[13..17].try_into().unwrap()) as usize;
        bytes[end - 4..end].fill(0);
        let checksum = crc(&bytes[..end]);
        bytes[end - 4..end].copy_from_slice(&checksum.to_le_bytes());
        put!(bytes, 366u32);
        let payload_start = (bytes.len() + 27 * 366) as u64;
        for row in directory.chunks_exact(29) {
            let offset = u32::from_le_bytes(row[17..21].try_into().unwrap());
            bytes.extend_from_slice(&row[..11]);
            put!(bytes, payload_start + u64::from(offset));
            bytes.extend_from_slice(&row[21..]);
        }
        let directory_crc = crc(&bytes[start..]);
        bytes.extend(raw);
        put!(bytes, directory_crc, 0u32, 366u32);
        bytes.extend(b"ENDHBP01");
        let checksum = crc(&bytes);
        let pos = bytes.len() - 16;
        bytes[pos..pos + 4].copy_from_slice(&checksum.to_le_bytes());
        bytes
    }

    #[test]
    fn direct_replay_rejects_another_valid_same_length_generation() {
        use openwepp_input_contract::parsers::hbp::*;
        let path = std::path::Path::new("H1.hbp");
        let bytes = direct_fixture(1.);
        let replacement = direct_fixture(2.);
        assert_eq!(bytes.len(), replacement.len());
        parse_hbp_from_bytes(&replacement, path, HbpParseOptions::strict()).unwrap();
        let mut days = Vec::new();
        let (_, index) = HbpReplay::index(
            &bytes,
            path,
            HbpParseOptions::strict(),
            EventLayout::HourlySurfaces,
            |year| days.extend(year.days),
        )
        .unwrap();
        let range = index.years()[0].stored.clone();
        assert_eq!(index.decode(0, &bytes[range.clone()]).unwrap(), days);
        assert_eq!(
            index
                .decode(0, &replacement[range])
                .unwrap_err()
                .contract_error_id(),
            "HBP-E-012"
        );
    }

    #[test]
    fn interval_replay_preserves_the_pollutant_panel_and_event_records() {
        use openwepp_input_contract::parsers::hbp::*;
        let mut writer = Writer::new(false, true);
        append_year(
            &mut writer,
            2000,
            &[(1., 0.1, 0., 23, 1)],
            true,
            false,
            |_| {},
        );
        let panel = [Constituent {
            id: "p".into(),
            name: "P".into(),
            surface_mg_l: 1.,
            lateral_mg_l: 2.,
            baseflow_mg_l: 3.,
            sediment_mg_kg: 4.,
        }];
        let mut bytes = Vec::new();
        writer
            .finish(
                &mut bytes,
                1,
                "H1.hbp",
                "storm.cli",
                2000,
                1,
                1000.,
                [0.001; 5],
                &panel,
            )
            .unwrap();
        let mut days = Vec::new();
        let (meta, index) = HbpReplay::index(
            &bytes,
            std::path::Path::new("H1.hbp"),
            HbpParseOptions::strict(),
            EventLayout::HourlySurfaces,
            |year| days.extend(year.days),
        )
        .unwrap();
        assert_eq!(meta.pollutants, panel);
        assert_eq!(
            index
                .decode(0, &bytes[index.years()[0].stored.clone()])
                .unwrap(),
            days
        );
    }

    #[test]
    fn invalid_year_ranges_never_reach_either_visitor() {
        use openwepp_input_contract::parsers::hbp::*;
        let path = std::path::Path::new("H1.hbp");
        // The writer seals the modified directory with valid CRCs.
        for (field, value, detail) in [
            (11, 1, "block id is out of range"),
            (17, 1, "without gaps"),
            (29 + 17, 0, "overlap in raw block"),
            (21, u32::MAX, "exceeds raw block bounds"),
        ] {
            let mut writer = Writer::new(false, true);
            append_year(&mut writer, 2000, &[], true, false, |_| {});
            writer.directory[field..field + 4].copy_from_slice(&value.to_le_bytes());
            let bytes = finish_fixture(writer);
            let options = HbpParseOptions::strict();
            let error =
                visit_hbp_days(&bytes, path, options, |_| panic!("invalid day")).unwrap_err();
            let staged = scan_hbp_years(&bytes, path, options, EventLayout::HourlySurfaces, |_| {
                panic!("invalid year")
            })
            .unwrap_err();
            assert_eq!(error.to_string(), staged.to_string());
            assert_eq!(error.contract_error_id(), "HBP-E-011");
            assert!(error.to_string().contains(detail), "{error}");
        }
    }

    #[test]
    fn later_block_errors_precede_bad_days_and_wrong_id() {
        use openwepp_input_contract::parsers::hbp::*;
        let path = std::path::Path::new("H1.hbp");
        for corrupt_first_day in [false, true] {
            let mut writer = Writer::new(false, true);
            for year in [2000, 2001] {
                append_year(&mut writer, year, &[], true, false, |_| {});
            }
            if corrupt_first_day {
                // Last four bytes of the first directory record are the day CRC.
                writer.directory[28] ^= 1;
            }
            writer.blocks[1].2 ^= 1; // wrong raw CRC, valid table and file CRCs
            let bytes = finish_fixture(writer);
            for id in [1, 2] {
                let options = HbpParseOptions {
                    expected_hillslope_id: Some(id),
                };
                let eager =
                    visit_hbp_days(&bytes, path, options, |_| panic!("premature day")).unwrap_err();
                let mut staged = 0;
                let error =
                    scan_hbp_years(&bytes, path, options, EventLayout::HourlySurfaces, |_| {
                        staged += 1
                    })
                    .unwrap_err();
                assert_eq!(staged, usize::from(id == 1 && !corrupt_first_day));
                assert_eq!(error.to_string(), eager.to_string());
                assert!(matches!(error, HbpParseError::FormatViolation {
                        code: HbpFormatErrorCode::HbpE012, detail
                    } if detail == "schema 2.x raw block crc mismatch"));
            }
        }
    }

    #[test]
    fn split_water_and_all_classes_reach_the_receiving_hours() {
        use openwepp_input_contract::parsers::hbp::HbpLatestEventState as Event;
        let pulses = [
            (1.5, 0., 0., 23, 1),
            (0.75, 0., 0., 23, 1),
            (0.75, 0., 0., 0, 1),
            (0., 0.012, 0., 0, 1),
            (1.5, 0.012, 0., 22, 2),
            (0.75, 0.006, 0.002, 23, 1),
            (0.75, 0.006, 0., 0, 1),
            (0., 0.006, 0., 0, 1),
            (0., 0.006, 0.002, 0, 1),
            (0., 0., 0.002, 0, 1),
            (0., 0., 0., 0, 1),
            (
                0.001_f32.next_down() * 1000.,
                0.01_f32.next_down(),
                0.,
                23,
                1,
            ),
            (1., 0.01, 0., 23, 1),
            (0.001_f32.next_up() * 1000., 0.01_f32.next_up(), 0., 23, 1),
            (0., 0.01_f32.next_down(), 0., 0, 1),
            (0., 0.01, 0., 0, 1),
            (0., 0.01_f32.next_up(), 0., 0, 1),
        ];
        for (hourly, forest) in [(true, false), (false, false), (true, true)] {
            let days = readback(&pulses, hourly, forest);
            for (i, &(volume, lat, tile, start, count)) in pulses.iter().enumerate() {
                let (_, hill) = crate::pass_day::HillDay::decode(&days[i]).unwrap();
                let (l, t) = match &days[i] {
                    Event::EventPayload(e) => {
                        assert!(volume > 0.);
                        assert!(
                            e.peak_runoff_m3_s > 0. && e.time_of_concentration_hours.is_finite()
                        );
                        assert!(
                            (e.duration_seconds - 3600. * count as f64).abs()
                                <= 2. * f64::EPSILON * e.duration_seconds
                        );
                        if hourly && !forest {
                            for h in 0..24 {
                                let expected = if (start..start + count).contains(&h) {
                                    f64::from(volume) / count as f64
                                } else {
                                    0.
                                };
                                assert!(
                                    (e.hourly_runoff_volume_m3[h] - expected).abs()
                                        <= f64::from(f32::EPSILON) * expected
                                );
                                assert_eq!(e.hourly_sediment_mass_kg[h], 2. * expected);
                            }
                        }
                        (e.subsurface_flow_volume_m3, e.tile_drainage_volume_m3)
                    }
                    Event::NoEvent(e) => {
                        assert_eq!(volume, 0., "missing day {}", i + 1);
                        assert_eq!(e.subsurface_flow_volume_m3.is_some(), lat + tile > 0.);
                        (
                            e.subsurface_flow_volume_m3.unwrap_or_default(),
                            e.tile_drainage_volume_m3.unwrap_or_default(),
                        )
                    }
                };
                assert!((l - f64::from(lat)).abs() <= 0.5e-9);
                assert!((t - f64::from(tile)).abs() <= 0.5e-9);
                assert_eq!(hill.slow(), (l as f32 + t as f32) + 0.003);
                assert_eq!(hill.surface, volume);
                for kg in hill.classes {
                    assert!((kg - 0.4 * f64::from(volume)).abs() <= 1e-9);
                }
            }
            assert_eq!(
                crate::pass_day::HillDay::decode(&days[pulses.len()])
                    .unwrap()
                    .1
                    .slow(),
                0.
            );
        }
    }

    #[test]
    fn pollutant_supply_uses_retained_kg_without_scaling_by_rounded_water() {
        let below = (QUANTUM / 2.) as f32;
        for (volume, retained) in [(below, false), (below.next_up(), true), (0.6e-9, true)] {
            readback_with(&[(volume, 0., 0., 0, 1)], true, false, |r| {
                let expected = if retained {
                    r.flux.classes.iter().sum::<f64>()
                } else {
                    0.
                };
                // Five classes in each of six wet intervals.
                let error = (r.delivered_sediment().unwrap() - expected).abs();
                assert!(error <= 5. * 6. * f64::EPSILON * expected);
            });
        }
    }

    #[test]
    fn ps02_rounds_each_delivery_on_its_own_date() {
        let half = QUANTUM / 2.;
        assert_eq!(
            [half.next_down(), half, half.next_up()].map(scaled),
            [0, 1, 1]
        );
        let below = half as f32;
        let above = below.next_up();
        assert!(f64::from(below) < half && f64::from(above) > half);
        let days = readback(
            &[
                (below, below, above, 23, 1),
                (above, above, below, 0, 1),
                (0., 0., 0., 0, 1),
            ],
            true,
            false,
        );
        let decode = |i: usize| crate::pass_day::HillDay::decode(&days[i]).unwrap().1;
        let first = decode(0);
        assert_eq!(
            (first.surface, first.lateral, first.classes),
            (0., QUANTUM as f32, [0.; 5])
        );
        let next = decode(1);
        assert_eq!(
            (next.surface, next.lateral),
            (QUANTUM as f32, QUANTUM as f32)
        );
        assert_eq!(next.hourly.unwrap()[0], QUANTUM as f32);
        for kg in next.classes {
            assert!((kg - 0.4 * f64::from(above)).abs() <= 2. * f64::EPSILON * kg);
        }
        let dry = decode(2);
        assert_eq!((dry.surface, dry.lateral, dry.classes), (0., 0., [0.; 5]));
    }

    #[test]
    fn contributing_length_and_width_do_not_gate_volume() {
        // Cedar P835, 1997 day 32. Only OFE 3 contributes. WSHPAS
        // compares its local 2.958767 mm against 1 mm. The whole-plane
        // equivalent is under 1 mm, but both give the same 196.22722 m³.
        let local = 0.002958767_f32;
        let transfer = super::super::Transfer {
            surface_volume: local * 68.07,
            ..Default::default()
        };
        let (v, _, mass) = transfer.outlet(974.3, 0.25);
        assert!((v - 196.22722).abs() < 0.0001);
        assert!((v - local / 3. * (3. * 68.07 * 974.3)).abs() <= 2. * f32::EPSILON * v);
        assert_eq!(mass, 0.25 * 974.3);
        let (narrow, _, kg) = transfer.outlet(12., 0.25);
        assert_eq!(narrow, transfer.surface_volume * 12.);
        assert_eq!(kg, 3.);
    }

    #[test]
    fn first_frozen_day_partitions_residual_water() {
        // Native HBP fields 100, 101, 102, 900, 901 for both OFEs in
        // dm-anisotropy-validation P1, year 1/day 1. Depths in m.
        let (liquid, frozen) = water_stores(0.003491875, 0.001183637, 0.106, 0.1, 0.02);
        assert!((liquid - 0.011971874).abs() < 2e-9);
        assert!((frozen - 0.003303637).abs() < 1e-9);
    }
    #[test]
    fn interval_and_source_profiles_round_trip_distinct_clocks() {
        use crate::pass_day::{ForestSources, HillDay};
        let pulses = [(36., 0., 0., 0, 1), (36., 0., 0., 23, 1)];
        for src in [false, true] {
            let dates = readback_with(&pulses, true, src, |record| {
                let h = if record.day == 1 { 0 } else { 23 };
                if src {
                    let mut s = ForestSources {
                        return_volume: 36.,
                        ..Default::default()
                    };
                    s.weights[h] = 1.;
                    record.flux.sources = Some(Box::new(s));
                } else {
                    let rows = record.flux.intervals.as_mut().unwrap();
                    rows.fill([0.; 6]);
                    // Coincident hourly totals hide a dry gap and sorting.
                    rows[6 * h + 1] = [18., 24., 0., 0., 0., 0.];
                    rows[6 * h + 4] = [18., 0., 0., 0., 0., 48.];
                    record.flux.classes = [24., 0., 0., 0., 48.];
                    record.fractions = record.flux.classes.map(|x| x / 72.);
                }
            });
            for (d, h) in [(0, 0), (1, 23)] {
                let (_, hill) = HillDay::decode(&dates[d]).unwrap();
                if src {
                    assert_eq!(hill.sources.unwrap().weights[h], 1.);
                    assert!(hill.intervals.is_none());
                } else {
                    let r = hill.intervals.unwrap();
                    assert_eq!(r[6 * h + 1], [18., 24., 0., 0., 0., 0.]);
                    assert_eq!(r[6 * h + 4], [18., 0., 0., 0., 0., 48.]);
                    assert_eq!(r.iter().flatten().sum::<f64>(), 108.);
                }
            }
        }
    }
}

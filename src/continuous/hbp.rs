//! Schema 2.0, openWEPP 2.1 hourly, Forest SRC3 and Forest Rust 2.3
//! (pollutant header, 2.1 hourly day payload).
use super::Daily;
use flate2::{Compression, write::ZlibEncoder};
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
    scaled(v.into()) as f64 * 1e-9
}
fn scaled(v: f64) -> i64 {
    assert!(v.is_finite() && v.abs() < 9.22e9);
    (v / 1e-9).round() as i64
}
// WSHPAS tests a 1 mm depth over the effective flow length. WATBAL's
// whole-hillslope Q can be smaller when only downstream OFEs contribute.
// Forest does not document the basis for the 1 mm reporting threshold.
pub(super) fn surface_event(runoff_m: f32) -> bool {
    const PASS_MIN_RUNOFF_M: f32 = 0.001;
    runoff_m >= PASS_MIN_RUNOFF_M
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
    pub tcs: f32,
    pub fractions: [f64; 5],
    pub area: f32,
}
// WATBAL/WATBAL_HOURLY report residual water separately in the
// unfrozen and frozen parts of each layer. Both stores are depths in m.
pub(super) fn water_stores(st: f32, ice: f32, wp: f32, dz: f32, frozen: f32) -> (f32, f32) {
    (st + wp * (dz - frozen), ice + wp * frozen)
}
pub(super) fn states(days: &[Daily], groundwater: f32) -> Bytes {
    let mut b = Bytes::new();
    for &(id, repr, unit, rank, _) in REGISTRY {
        let mut entry = vec![1, repr];
        put!(entry, unit, rank);
        if rank > 0 {
            put!(entry, days.len() as u32);
        }
        if rank == 2 {
            put!(entry, 10u32);
        }
        if rank == 0 {
            put!(entry, scaled(groundwater.into()));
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
                    1 => d.layers.len() as f32,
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
    minor: u16,
    forest_sources: bool,
    directory: Bytes,
    raw: Bytes,
    blocks: Vec<(Bytes, u32, u32)>,
}
impl Record {
    pub(super) fn kind(&self) -> u8 {
        if self.flux.surface > 0. {
            2
        } else if self.flux.lateral > 0. || self.tile_volume > 0. {
            1
        } else {
            0
        }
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
    pub fn new(forest_sources: bool, hourly: bool) -> Self {
        Self {
            minor: u16::from(forest_sources || hourly),
            forest_sources,
            ..Self::default()
        }
    }

    pub fn append(&mut self, r: &Record, state: &[u8], first: i32, slot: u16) -> io::Result<()> {
        let year = (r.year - first + 1) as u32;
        let kind = if slot != r.day { 0 } else { r.kind() };
        let mut p = Bytes::new();
        put!(
            p,
            year,
            r.year,
            slot,
            kind,
            self.minor,
            REGISTRY.len() as u16
        );
        if kind == 2 {
            put!(
                p,
                r.duration(),
                r.tcs as f64,
                r.alpha() as f64,
                scaled(r.runoff_m.into()),
                scaled(r.flux.surface.into())
            );
        }
        if kind >= 1 {
            put!(
                p,
                scaled((r.flux.lateral / r.area).into()),
                scaled(r.flux.lateral.into()),
                scaled((r.tile_volume / r.area).into()),
                scaled(r.tile_volume.into())
            );
        }
        if kind == 2 {
            put!(p, r.peak(), scaled(r.det), scaled(r.dep), 5u32);
            for m in r.flux.classes {
                put!(p, m / f64::from(r.flux.surface));
            }
            put!(p, 5u32);
            for f in r.fractions {
                put!(p, f);
            }
        }
        // openWEPP ADR-0036. Both arrays precede baseflow and seepage.
        if kind == 2 && self.minor == 1 && !self.forest_sources {
            let (water, sediment) = r
                .hourly
                .as_ref()
                .ok_or_else(|| io::Error::other("missing hourly event"))?;
            for series in [water, sediment] {
                put!(p, series.len() as u32);
                for x in series {
                    put!(p, *x);
                }
            }
        }
        put!(p, scaled(r.flux.base.into()), scaled(r.seep.into()));
        // Forest hillslope_binary_pass_writer.f90 BUILD_PAYLOAD. This
        // extension is distinct from openWEPP's hourly surface arrays.
        if kind == 2 && self.forest_sources {
            put!(p, u8::from(r.flux.sources.is_some()));
            if let Some(src) = &r.flux.sources {
                put!(
                    p,
                    src.storm_volume as f64,
                    src.storm_peak as f64,
                    src.return_volume as f64
                );
                for x in src.weights {
                    put!(p, x as f64);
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
        let years = self.blocks.len() as u32;
        let mut b = b"WFPHBP01".to_vec();
        use openwepp_input_contract::parsers::hbp::{POLLUTANT_MINOR, POLLUTANT_PRODUCER};
        let minor = if panel.is_empty() {
            self.minor
        } else {
            POLLUTANT_MINOR
        };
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
                (1, false) => "wepp-forest-rs/hourly-v1",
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
        put!(b, REGISTRY.len() as u32);
        for &(id, repr, unit, rank, name) in REGISTRY {
            put!(b, id, 1u8, repr, unit, rank, rank);
            string(&mut b, name);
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

    #[test]
    fn pass_uses_the_contributing_length_for_the_one_mm_event_test() {
        let limit = 0.001_f32;
        assert!(!surface_event(limit.next_down()));
        assert!(surface_event(limit));
        assert!(surface_event(limit.next_up()));

        // Cedar P835, 1997 day 32. Only the third of three equal OFEs
        // contributes. Independently recover volume from both depths.
        let local = 0.002958767_f32;
        let area = 68.07 * 974.3;
        let mean = local / 3.;
        assert!(!surface_event(mean));
        assert!(surface_event(local));
        assert!((local * area - 196.22722).abs() < 0.0001);
        assert!((local * area - mean * (3. * area)).abs() <= f32::EPSILON * local * area);
    }

    #[test]
    fn first_frozen_day_partitions_residual_water() {
        // Native HBP fields 100, 101, 102, 900, 901 for both OFEs in
        // dm-anisotropy-validation P1, year 1/day 1. Depths in m.
        let (liquid, frozen) = water_stores(0.003491875, 0.001183637, 0.106, 0.1, 0.02);
        assert!((liquid - 0.011971874).abs() < 2e-9);
        assert!((frozen - 0.003303637).abs() < 1e-9);
    }
}

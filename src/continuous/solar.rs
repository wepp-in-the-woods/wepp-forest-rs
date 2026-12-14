//! Solar geometry, radiation, air temperature and CLIGEN storm start adapted from
//! openWEPP ce22bcd, runtime_inputs/06_simimpl28_hourly_forcing.rs (Apache-2.0).
//! Follow Forest src/portable_math.c and src/deterministic_trig.for for
//! ASPECT, PSOLR, SUNMAP, RADCUR and HRTMP, rounding each result to REAL.
use super::portable::{acos, asin, atan, cos, pow, sin, tan};
const SUNMAP_SOLCON: f32 = 1.94;
const RADCUR_SOLCON: f32 = 0.082;
#[allow(clippy::approx_constant)] // SUNMAP/RADCUR literal
const PI: f32 = 3.141593;
const RANDOM_THOUSANDTH_SCALE: f32 = 0.001;
// UNIT-CONVERSION-ALLOW: cm_m_scale SIMIMPL28 legacy random-seed scaling, not dimensional conversion.
const RANDOM_HUNDREDTH_SCALE: f32 = 0.01;
#[derive(Debug, Clone, Copy)]
pub struct AspectGeometry {
    pub radlat: f32,
    pub eqlat: f32,
    pub delong: f32,
}

#[derive(Debug, Clone, Copy)]
pub struct SunmapResult {
    pub halfdy: f32,
    pub dsunmp: f32,
    pub estrad_mj_m2: f32,
    pub rpoth_mj_m2: f32,
    pub radpot_ly: f32,
    pub cloud_fraction: f32,
}
pub fn geometry(deglat: f32, avgslp: f32, azm: f32) -> AspectGeometry {
    let radinc = atan(avgslp);
    let rdaz = azm * PI / 180.0;
    let radlat = deglat * PI / 180.0;
    let eqlat = asin(cos(radinc) * sin(radlat) + (sin(radinc) * cos(radlat) * cos(rdaz)));

    let mut d1 = cos(radinc) * cos(radlat) - sin(radinc) * sin(radlat) * cos(rdaz);
    if d1 < 1e-10 {
        d1 = 1e-10;
    }
    let mut delong = atan((sin(radinc) * sin(rdaz)) / d1);
    if d1 < 0.0 {
        delong += PI;
    }

    AspectGeometry {
        radlat,
        eqlat,
        delong,
    }
}
fn psolr(sol_d: f32, v: f32, w: f32, x: f32, y: f32) -> f32 {
    (sin(sol_d) * sin(w) * (x - y) * 12.0 / PI)
        + (cos(sol_d) * cos(w) * (sin(x + v) - sin(y + v)) * 12.0 / PI)
}

#[allow(clippy::too_many_arguments)]
fn sunmap_slope_radiation_langleys(
    r1: f32,
    declination: f32,
    geometry: AspectGeometry,
    t3: f32,
    t2_effective: f32,
    mut t6: f32,
    mut t7: f32,
    t1: f32,
    t0: f32,
) -> f32 {
    t6 += 2.0 * PI;
    if t6 < t1 {
        let t8 = t6;
        let t9 = t1;
        return r1
            * (psolr(
                declination,
                geometry.delong,
                geometry.eqlat,
                t3,
                t2_effective,
            ) + psolr(declination, geometry.delong, geometry.eqlat, t9, t8));
    }

    t7 -= 2.0 * PI;
    if t7 > t0 {
        let t8 = t0;
        let t9 = t7;
        return r1
            * (psolr(
                declination,
                geometry.delong,
                geometry.eqlat,
                t3,
                t2_effective,
            ) + psolr(declination, geometry.delong, geometry.eqlat, t9, t8));
    }

    r1 * psolr(
        declination,
        geometry.delong,
        geometry.eqlat,
        t3,
        t2_effective,
    )
}

#[allow(clippy::too_many_lines, clippy::many_single_char_names)]
pub fn sunmap(radly: f32, sdate: i32, geometry: AspectGeometry) -> SunmapResult {
    let sdate_f = sdate as f32;
    let d = 0.00698 - 0.4067 * cos((sdate_f + 10.0) * 0.0172);
    let e = 1.0 - 0.0167 * cos((sdate_f - 3.0) * 0.0172);
    let r1 = (60.0 * SUNMAP_SOLCON) / (e * e);

    let mut x = -((sin(geometry.eqlat) / cos(geometry.eqlat)) * (sin(d) / cos(d)));
    x = x.clamp(-1.0, 1.0);
    let t = acos(x);
    let t7 = t - geometry.delong;
    let t6 = -t - geometry.delong;

    x = -(tan(geometry.radlat) * tan(d));
    x = x.clamp(-1.0, 1.0);
    let t = acos(x);
    let t1 = t;
    let t0 = -t;

    let t3 = t7.min(t1);
    let mut t2 = t6;
    if t6 <= t0 {
        t2 = t0;
    }

    let mut t2_effective = t2;
    if t3 < t2_effective {
        t2_effective = t3;
    }
    let r4_ly = sunmap_slope_radiation_langleys(r1, d, geometry, t3, t2_effective, t6, t7, t1, t0);
    let r4 = (r4_ly) * 0.04184;

    let t4 = t2_effective * 12.0 / PI;
    let halfdy = t4.abs();

    let r3 = r1
        * ((sin(d) * sin(geometry.radlat) * (t1 - t0) * 12.0 / PI)
            + (cos(d) * cos(geometry.radlat) * (sin(t1) - sin(t0)) * 12.0 / PI));
    let sindlt = 0.39785
        * sin((PI / 180.)
            * (278.97 + 0.9856 * sdate_f + 1.9165 * sin((PI / 180.) * (356.6 + 0.9856 * sdate_f))));
    let cosdlt = (1.0 - sindlt.powi(2)).sqrt();
    let cosfi = sindlt * sin(geometry.radlat) + cosdlt * cos(geometry.radlat);
    let fortao = radly - 0.3 * r3;
    let mut tao = if fortao > 0.0 {
        pow(fortao / (r3 * 0.7), cosfi)
    } else {
        0.4
    };
    tao = tao.clamp(0.4, 0.75);

    let ms = 1.0 / cosfi;
    let mut cloud_fraction =
        (0.3 + 0.7 * pow(0.75, ms) - radly / r3) / (0.7 * (pow(0.75, ms) - pow(0.4, ms)));
    cloud_fraction = cloud_fraction.clamp(0.0, 1.0);

    let rpoth_mj_m2 = (r3) * 0.04184;
    let sb = rpoth_mj_m2 * pow(tao, ms);
    let sd = 0.3 * (rpoth_mj_m2 - sb);
    let f = (r4 * pow(tao, ms) + sd) / (sb + sd);
    let estrad_mj_m2 = (f * radly) * 0.04184;
    SunmapResult {
        halfdy,
        dsunmp: d,
        estrad_mj_m2,
        rpoth_mj_m2,
        radpot_ly: r3,
        cloud_fraction,
    }
}
pub fn radcur(day: f32, hour_f: f32, radlat: f32, decl: f32) -> f32 {
    let dfact = ((2.0 * PI) * (day - 81.0)) / 365.0;
    let slrtm = (0.1645 * sin(2.0 * dfact)) - (0.1255 * cos(dfact)) - (0.025 * sin(dfact));
    let hasun = ((hour_f + slrtm) - 12.0) * (PI / 12.0);
    let haset = hasun - (PI / 24.0);
    let harise = hasun + (PI / 24.0);
    let rdsun = 1.0 + 0.033 * cos((2.0 * PI * day) / 365.0);

    let mut ratio = ((12.0 * 60.0) / PI)
        * RADCUR_SOLCON
        * rdsun
        * (cos(radlat) * cos(decl) * (sin(harise) - sin(haset))
            + (harise - haset) * sin(radlat) * sin(decl));
    if ratio < 0.0 {
        ratio = 0.0;
    }
    ratio
}
pub fn hrtmp(hour: usize, halfdy: f32, tmax: f32, tmin: f32) -> f32 {
    #[allow(clippy::approx_constant)] // HRTMP uses a different rounded literal.
    const TEMP_PI: f32 = 3.14159;
    let sunris = 12.0 - halfdy;
    let tave = f32::midpoint(tmax, tmin);
    let amp = (tmax - tmin) / 2.0;
    let hour_f = hour as f32;
    if hour_f < sunris || 14.0 < hour_f {
        let adjhr = if hour_f < sunris {
            (hour_f - 0.5) + 10.0
        } else {
            (hour_f - 0.5) - 14.0
        };
        tave + amp * cos((TEMP_PI * adjhr) / (10.0 + sunris))
    } else {
        tave - amp * cos(TEMP_PI * (hour_f - 0.5 - sunris) / (14.0 - sunris))
    }
}
pub fn winter_random_start_hour(sdate: i32) -> f32 {
    let mut i = sdate;
    let mut k1 = i;
    let mut k2 = i;
    let mut k3 = i;
    let mut k4 = i;
    k4 = 3 * k4 + k2;
    k3 = 3 * k3 + k1;
    k2 *= 3;
    k1 *= 3;
    i = k1 / 1000;
    k1 -= i * 1000;
    k2 += i;
    i = k2 / 100;
    k2 -= 100 * i;
    k3 += i;
    i = k3 / 1000;
    k3 -= i * 1000;
    k4 += i;
    i = k4 / 100;
    k4 -= 100 * i;
    let randn_seed = (((k1 as f32) * RANDOM_THOUSANDTH_SCALE + (k2 as f32))
        * RANDOM_HUNDREDTH_SCALE
        + (k3 as f32))
        * RANDOM_THOUSANDTH_SCALE
        + (k4 as f32);
    let randn = (randn_seed * RANDOM_HUNDREDTH_SCALE) * 24.0;
    let mut wnttim = randn.floor();
    if wnttim < 1.0 {
        wnttim = 1.0;
    }
    wnttim
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mckenzie_bridge_slope_radiation_reaches_melt() {
        // Forest 77f6f327f ASPECT, SUNMAP, RADCUR and HR_TMP. Inventory 1412,
        // OFE 1, 2020/003. The equivalent latitude affects slope radiation.
        // Evaluate with a runtime latitude, as when reading the climate file.
        let geo = geometry(std::hint::black_box(44.17), 0.1, 180.);
        assert_eq!(geo.eqlat, 0.671243370);
        assert_eq!(geo.delong, -4.14053645e-8);
        let sky = sunmap(151., 3, geo);
        assert_eq!(sky.estrad_mj_m2, 7.51289988);
        assert_eq!(sky.rpoth_mj_m2, 11.5950384);
        let ratio = radcur(3., 8., geo.radlat, sky.dsunmp);
        assert_eq!(ratio, 0.277614862);
        assert_eq!(sky.estrad_mj_m2 * ratio / sky.rpoth_mj_m2, 0.179878026);
    }

    #[test]
    fn p2_day_144_preserves_sunmap_radiation_for_evappm() {
        let lat = 0.8168142;
        let sky = sunmap(
            200.,
            144,
            AspectGeometry {
                radlat: lat,
                eqlat: lat,
                delong: 0.,
            },
        );
        assert_eq!(sky.radpot_ly, 955.89575);
        assert_eq!(sky.radpot_ly / 23.9, 39.99564);
    }
}

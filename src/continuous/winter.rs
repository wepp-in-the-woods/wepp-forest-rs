//! Forest b96bfced WINTER, HR_TMP, STMTIM, SNOWD and MELT. The decks
//! with ksflag=1 advance the channel frost column before SNOWD each hour.
use super::{
    Depth,
    snow_radiation::Radiation,
    snowpack::{Atmosphere, Column, Geometry, Hour, W_PER_M_H},
    solar::*,
};
use crate::runfile::{PrecipitationPhase, Snow as SnowParams, SnowpackModel};
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;

// Forest STMTIM, strict lower bound on source water depth in metres.
pub(super) const TRACE_LIMIT: f32 = 0.0001;
const MAX_SNOW_DENSITY: Depth = crate::runfile::MAX_FRESH_KG_M3 as Depth;
const CLIGEN_WIND_HEIGHT_M: f32 = 10.;

pub(super) struct WinterRelease {
    pub hourly: [Depth; 24],
    pub released_rain: bool,
    /// CONTIN and WSHDRV may restore the original rainfall hyetograph.
    pub bare_rain: bool,
}

#[derive(Default)]
pub struct Snow {
    pub depth: Depth,
    pub density: Depth,
    // For the hourly pack, depth and density are views for frost and reporting.
    // Only the column stores water and cold content.
    column: Option<Column>,
    age: u32,
    active: bool,
    pending: Option<Tail>,
    pub(super) previous_temp: f32,
}

/// A generated interval starts in a one-based slot and lasts at most
/// 24 hours. The only unfinished part can therefore start at 00:00.
#[derive(Clone, Copy, Debug)]
struct Tail {
    year: i32,
    julian: i32,
    start_slot: usize,
    duration: usize,
    depth_mm: Depth,
    remaining_hours: usize,
    accepted: bool,
}

impl Tail {
    fn fraction(self, hours: usize) -> Depth {
        self.depth_mm * (hours as Depth / self.duration as Depth)
    }

    fn add(self, input: &mut Input, start: usize, hours: usize) {
        let mm = self.fraction(hours);
        input.precip_mm += mm;
        if self.accepted {
            let rate = self.depth_mm * 0.001 / self.duration as Depth;
            for arrival in &mut input.hourly[start..start + hours] {
                *arrival += rate;
            }
        } else {
            input.omitted_m += mm * 0.001;
        }
    }
}

#[derive(Default)]
pub(super) struct Input {
    pub air: Option<[f32; 24]>,
    pub humidity: Option<super::phase::Humidity>,
    pub precip_mm: Depth,
    pub omitted_m: Depth,
    hourly: [Depth; 24],
    restore: bool,
}

/// Candidate heat forcing. Preserve Forest wind shelter and rain heat,
/// with daily scalar dew point independent of the precipitation phase rule.
struct Heat {
    radiation: Radiation,
    cover: f64,
    dew_c: f64,
    wind_air: f64,
    wind_dew: f64,
}

impl Heat {
    fn day(
        day: &Day,
        j: i32,
        latitude: f32,
        sky: SunmapResult,
        cover: f32,
    ) -> Result<Self, String> {
        // Match SUNMAP's conversion of langleys to MJ/m².
        let radiation = Radiation::day(j, latitude, day.rad * 0.04184, sky).ok_or_else(|| {
            format!(
                "single_layer_hourly needs solar potential and usable slope energy in year {} day {j} at latitude {} degrees",
                day.year,
                latitude.to_degrees()
            )
        })?;
        let cover = f64::from(cover);
        let wind_mph = day.vwind * 3600. / 1609.;
        // Forest MELT uses inches per day per degree Fahrenheit. Convert
        // the wind coefficients to W/m²/K before combining with radiation.
        let units = 0.0254 * 1.8 / 24. * W_PER_M_H;
        let calm = 0.045 * units;
        let (wind_air, wind_dew) = if wind_mph > 0. {
            let adjust = 1.57 * f64::from(CLIGEN_WIND_HEIGHT_M).powf(-1. / 6.);
            let sheltered = 0.8 * cover;
            let exposed = 0.0084 * wind_mph * adjust * (1. - sheltered) * units;
            (0.22 * exposed + sheltered * calm, 0.78 * exposed)
        } else {
            (calm, 0.)
        };
        Ok(Self {
            radiation,
            cover,
            dew_c: day.tdpt,
            wind_air,
            wind_dew,
        })
    }

    fn hour(&self, index: usize, air_c: f64, snow_m: Depth, rain_m: Depth, albedo: f64) -> Hour {
        let (sw, lw) = self
            .radiation
            .incident(index, air_c, self.dew_c, self.cover);
        let rain_c = if self.dew_c > 0. { self.dew_c } else { air_c };
        Hour {
            air_c,
            snow_m,
            rain_m,
            rain_heat_m: 0.0254 * 0.007 * (rain_m as f64 * 39.37) * 1.8 * rain_c,
            atmosphere: Atmosphere::from_fluxes(
                sw,
                albedo,
                lw,
                self.wind_air * air_c + self.wind_dew * self.dew_c,
                self.wind_air + self.wind_dew,
            ),
        }
    }
}

impl Snow {
    pub fn initial(depth: Depth, params: &SnowParams) -> Self {
        Self {
            depth,
            density: 100., // Forest INIDAT, independent of subsequent snowfall.
            column: (params.snowpack_model == SnowpackModel::SingleLayerHourly)
                .then(|| Column::initial(depth)),
            ..Self::default()
        }
    }

    pub fn pending_m(&self) -> f64 {
        self.pending
            .map_or(0., |x| f64::from(x.fraction(x.remaining_hours)) * 0.001)
    }

    pub fn pending(&self) -> bool {
        self.pending.is_some()
    }

    pub fn report(&self, receiver: &str) {
        if let Some(tail) = self.pending {
            eprintln!(
                "{receiver} pending_winter_m={} source_year={} source_julian={} start_slot={} duration_h={} remaining_h={} accepted={}",
                tail.fraction(tail.remaining_hours) * 0.001,
                tail.year,
                tail.julian,
                tail.start_slot,
                tail.duration,
                tail.remaining_hours,
                tail.accepted
            );
        }
    }

    /// STMTIM uses REAL hours, nearest integer with a one-hour minimum.
    /// Only a full day has a prescribed start. Never back up a late start.
    pub fn receive(
        &mut self,
        day: &Day,
        j: i32,
        timed: Option<&super::precipitation::TimedRain>,
    ) -> Input {
        let mut input = Input::default();
        let opening = self.pending.take();
        if let Some(tail) = opening {
            tail.add(&mut input, 0, tail.remaining_hours);
        }
        if let Some(rain) = timed {
            input.precip_mm += (day.prcp * 1000.) as Depth;
            input.omitted_m += rain.omitted_m as Depth;
            for (slot, depth) in input.hourly.iter_mut().zip(rain.hourly_m) {
                *slot += depth as Depth;
            }
        } else if day.prcp > 0. {
            let duration = (day.stmdur as f32 * 0.00027778).round().clamp(1., 24.) as usize;
            let start_slot = if duration == 24 {
                1
            } else {
                winter_random_start_hour(j) as usize
            };
            let start = start_slot - 1;
            let hours = duration.min(24 - start);
            let source = Tail {
                year: day.year,
                julian: j,
                start_slot,
                duration,
                depth_mm: (day.prcp * 1000.) as Depth,
                remaining_hours: duration - hours,
                accepted: day.prcp as f32 > TRACE_LIMIT,
            };
            source.add(&mut input, start, hours);
            if source.remaining_hours > 0 {
                self.pending = Some(source);
            } else {
                input.restore = opening.is_none() && source.accepted;
            }
        }
        input
    }

    pub fn swe(&self) -> Depth {
        match self.column {
            Some(c) => c.swe_m(),
            None => self.depth * self.density / 1000.,
        }
    }
    pub(super) fn step(
        &mut self,
        day: &Day,
        j: i32,
        sky: SunmapResult,
        latitude: f32,
        cover: f32,
        params: &SnowParams,
        input: Input,
        trace: bool,
        first_day: bool,
        mut frost_hour: impl FnMut(f32, f32, f32, Depth, Depth),
    ) -> Result<WinterRelease, String> {
        let heat = self
            .column
            .as_ref()
            .map(|_| Heat::day(day, j, latitude, sky, cover))
            .transpose()?;
        let fresh_density = params.newsnw.min(f64::from(MAX_SNOW_DENSITY)) as Depth;
        let wind_adjustment = 1.57 * CLIGEN_WIND_HEIGHT_M.powf(-1. / 6.);
        let mut bare_rain = self.depth <= 0. && day.tmin >= 0. && input.restore;
        let mut released_rain = false;
        let mut out = [0.; 24];
        if trace {
            eprintln!(
                "winter_arrivals_m={:?} winter_omitted_m={} opening_swe_m={}",
                input.hourly,
                input.omitted_m,
                self.swe()
            );
        }
        self.age += 1;
        let (lo, hi) = (day.tmin as f32, day.tmax as f32);
        if !self.active {
            self.previous_temp = lo;
        }
        self.active = true;
        let avg = (lo + hi) / 2.;
        let mut smooth = false;
        for (index, release) in out.iter_mut().enumerate() {
            let hour = index + 1;
            let h = hour as f32;
            let mut temp = match &input.air {
                Some(profile) => profile[index],
                None => hrtmp(hour, sky.halfdy, hi, lo),
            };
            let surface_air = temp;
            let radiation = if hi - lo <= 1. {
                if input.air.is_none() {
                    temp = avg;
                }
                day.rad as f32 * 0.04184 / 24.
            } else {
                sky.estrad_mj_m2 * radcur(j as f32, h, latitude, sky.dsunmp) / sky.rpoth_mj_m2
            };
            if input.air.is_none() && hi - lo > 1. && !first_day {
                let prev = self.previous_temp;
                if hour == 1 {
                    smooth = (temp - prev).abs() >= 4.;
                }
                if smooth && hour <= 4 && (temp - prev).abs() >= 4. {
                    temp = (temp + prev) / 2.;
                }
            }
            self.previous_temp = temp;
            frost_hour(temp, surface_air, radiation, self.depth, self.density);
            let water = input.hourly[index];
            let (frozen, mut rain) = match params.precipitation_phase {
                PrecipitationPhase::LegacyRst => {
                    if temp <= params.rst as f32 {
                        (water, 0.)
                    } else {
                        (0., water)
                    }
                }
                PrecipitationPhase::HarderPomeroyHourly if water > 0. => {
                    let air = f64::from(temp);
                    let dew = match input.humidity {
                        None => day.tdpt,
                        Some(pair) => pair.dew_point(air, day.tmin, day.tmax).ok_or_else(|| format!(
                            "invalid hourly vapor pressure on {}-{:02}-{:02} hour {hour}, air {air} C, Tmin {} C, Tmax {} C, {pair:?}",
                            day.year, day.mon, day.day, day.tmin, day.tmax
                        ))?,
                    };
                    let fraction = super::phase::snow_fraction(air, dew, params.hp_phase_temperature_offset_c)
                        .ok_or_else(|| format!(
                            "harder_pomeroy_hourly failed in year {} day {j} hour {hour}, air {temp} C, dew point {} C",
                            day.year, dew
                        ))?;
                    // Split water equivalent before converting the frozen part
                    // to physical depth. Mixed hours also supply liquid to SNOWD.
                    let frozen = water * fraction as Depth;
                    (frozen, water - frozen)
                }
                PrecipitationPhase::HarderPomeroyHourly => (0., 0.),
            };
            if trace {
                eprintln!(
                    "winter_hour={hour} air_c={temp} raw_c={surface_air} radiation_mj_m2={radiation} wind_m_s={} arrival_m={water} snow={} swe_m={}",
                    day.vwind,
                    match params.precipitation_phase {
                        PrecipitationPhase::LegacyRst => temp <= params.rst as f32,
                        PrecipitationPhase::HarderPomeroyHourly => frozen > 0.,
                    },
                    self.swe()
                );
            }
            if let (Some(column), Some(heat)) = (&mut self.column, &heat) {
                // Even snowfall exhausted on arrival owns its hourly timing.
                bare_rain &= frozen == 0.;
                let forcing = heat.hour(index, f64::from(temp), frozen, rain, params.albedo);
                let r = column.step(
                    forcing,
                    Geometry {
                        fresh_kg_m3: fresh_density,
                        compaction_rate_multiplier: params.compaction_rate_multiplier,
                    },
                );
                self.depth = column.depth_m();
                self.density = column.density_kg_m3() as Depth;
                *release = r.water_m;
                released_rain |= r.rain_m > 0.;
                if trace {
                    eprintln!(
                        "single_layer_hour={hour} snowfall_m={frozen} rain_m={rain} temperature_c={} cold_content_m={} melt_m={} refreeze_m={} release_m={} closing_swe_m={}",
                        column.temperature_c(),
                        column.cold_content_m(),
                        r.melt_m,
                        r.refreeze_m,
                        r.water_m,
                        column.swe_m()
                    );
                }
                continue;
            }
            let snow = if frozen > 0. {
                frozen * (1000. / fresh_density)
            } else {
                0.
            };
            if snow > 0. {
                // WINTER totals snowfall before SNOWD. Even if all of it
                // melts today, its timing belongs to the hourly release.
                bare_rain = false;
                self.age = 1;
            }
            if self.depth <= 0. {
                self.depth = snow;
                self.density = if snow > 0. { fresh_density } else { 0. };
            } else {
                let old_depth = self.depth;
                let old_density = self.density;
                if avg < 0. {
                    let settle = if old_density > params.ssd as Depth {
                        1.
                    } else {
                        1. + (-2. * self.age as f32).exp() * 0.0416667
                    };
                    self.density = (old_density * settle as Depth).min(MAX_SNOW_DENSITY);
                    self.depth = self.depth * old_density / self.density;
                }
                if avg >= 0. || snow > 0. {
                    let mixed_depth = self.depth + snow;
                    self.density = (self.density * self.depth + fresh_density * snow) / mixed_depth;
                    self.depth = mixed_depth;
                }
                if avg >= 0. {
                    let tf = temp * 1.8;
                    let dew = day.tdpt as f32 * 1.8;
                    let wind = day.vwind as f32 * 3600. / 1609.;
                    let a = 0.0607 * radiation * (1. - cover) * params.solar_ratio();
                    let b =
                        0.025 / 24. * tf - 0.84 * (1. - sky.cloud_fraction) * (1. - cover) / 24.;
                    let c = if wind > 0. {
                        0.0084 / 24.
                            * wind
                            * (1. - 0.8 * cover)
                            * (0.22 * tf + 0.78 * dew)
                            * wind_adjustment
                            + 0.8 * cover * 0.045 / 24. * tf
                    } else {
                        0.045 / 24. * tf
                    };
                    let d = 0.007 * (rain * 39.37) * (if dew > 0. { dew } else { tf }) as Depth;
                    let energy = 0.0254 * ((a + b + c) as Depth + d);
                    let full = energy * 1000. / old_density >= old_depth;
                    let melt = if full {
                        old_depth * (old_density / 1000.)
                    } else {
                        energy.max(0.)
                    };
                    if trace {
                        eprintln!(
                            "melt_hour={hour} radiation_in={a} air_in={b} wind_in={c} rain_heat_in={d} melt_m={melt}"
                        );
                    }
                    let remaining = self.depth - melt * 1000. / self.density;
                    // SNOWD r06owned: no snowfall or drift changed the source pack.
                    if (full && snow == 0.) || remaining <= 0. {
                        *release = self.depth * self.density * 0.001;
                        self.depth = 0.;
                        self.density = 0.;
                    } else if self.density >= 350. {
                        *release = (melt * 1000. / self.density * self.density) * 0.001;
                        self.depth = remaining;
                    } else {
                        self.density *= self.depth / remaining;
                        self.depth = remaining;
                        if self.density > 350. {
                            *release = ((self.density - 350.) * remaining) * 0.001;
                            self.density = 350.;
                        } else {
                            let held = rain.min((350. - self.density) * remaining / 1000.);
                            self.density += 1000. * held / remaining;
                            rain -= held;
                        }
                    }
                }
            }
            // SNOWD (src/snowd.for) bounds the closing pack after mixing and melt.
            // Even two components at the limit can round above it when combined.
            self.density = self.density.min(MAX_SNOW_DENSITY);
            released_rain |= rain > 0.;
            *release += rain;
        }
        Ok(WinterRelease {
            hourly: out,
            released_rain,
            bare_rain,
        })
    }
    pub fn end_winter(&mut self) {
        self.active = false;
    }
}

#[cfg(test)]
fn snowfall_day() -> Day {
    Day {
        day: 1,
        mon: 1,
        year: 1,
        prcp: 0.003,
        stmdur: 10800.,
        tmin: -5.,
        tmax: -5.,
        tdpt: -5.,
        timep: 0.,
        ip: 1.,
        ninten: 0,
        avrint: 0.,
        mxint: 0.,
        stmget_peak_m_s: 0.,
        timem: vec![],
        intsty: vec![],
        rad: 0.,
        vwind: 0.,
        wind: 0.,
    }
}

#[cfg(test)]
#[test]
fn fractional_winter_arrivals_conserve_both_phases_across_midnight() {
    let geo = geometry(39.17, 0., 0.);
    let params: SnowParams = toml::from_str(
        "precipitation_phase='harder_pomeroy_hourly'\nrain_snow_threshold_c=-1.5\nfresh_snow_density_kg_m3=120"
    ).unwrap();
    assert_eq!((params.rst, params.newsnw), (-1.5, 120.));
    let mut pack = Snow::initial(0., &params);
    // Four 1 mm arrivals at the same air temperature. Only the receiving
    // day's dew point changes. Negative daily means turn off melt.
    for (j, dew, fraction) in [
        (24, -1., 0.952_430_603_386_930_6),
        (25, -8., 0.999_726_258_297_004),
    ] {
        let day = Day {
            tmin: -1.,
            tmax: -1.,
            tdpt: dew,
            prcp: if j == 24 { 0.004 } else { 0. },
            stmdur: 4. * 3600.,
            ..snowfall_day()
        };
        let input = pack.receive(&day, j, None);
        let before = pack.swe();
        let release = pack
            .step(
                &day,
                j,
                sunmap(0., j, geo),
                geo.radlat,
                0.,
                &params,
                input,
                false,
                j == 24,
                |_, _, _, _, _| {},
            )
            .unwrap();
        assert!(!release.bare_rain);
        let water: Depth = 0.002;
        let liquid: Depth = release.hourly.iter().sum();
        let stored = pack.swe() - before;
        // Bound accumulated REAL roundoff across the 24 settlement updates.
        let bound = 24. * Depth::EPSILON * (water + before);
        // The cold hourly pack can retain more than just the snow fraction.
        assert!(stored + bound >= fraction * water, "{stored}");
        assert_eq!(release.released_rain, liquid > 0.);
        assert!((liquid + stored - water).abs() < bound);
        assert_eq!(pack.pending(), j == 24);
    }
}

control_tests! {
mod tests {
    use super::*;
    use openwepp_input_contract::parsers::snow::parse_snow_from_str;

    fn snow_params(text: &str) -> SnowParams {
        SnowParams {
            precipitation_phase: PrecipitationPhase::LegacyRst,
            snowpack_model: SnowpackModel::LegacyForest,
            ..parse_snow_from_str(text, Default::default()).unwrap().into()
        }
    }

    #[test]
    fn albedo_scales_only_absorbed_shortwave() {
        let geo = geometry(39.17, 0., 0.);
        let day = Day {
            tmin: 5.,
            tmax: 5.,
            rad: 300.,
            tdpt: 5.,
            vwind: 0.,
            prcp: 0.,
            ..snowfall_day()
        };
        let sky = sunmap(day.rad as f32, 100, geo);
        let melt = |albedo: f64, cover| {
            let table: SnowParams = toml::from_str(&format!(
                "precipitation_phase='legacy_rst'\nrst=0.0\nnewsnw=100.0\nssd=250.0\nalbedo={albedo:.2}"
            ))
            .unwrap();
            let params = crate::runfile::snow(Some(&table)).unwrap();
            let mut pack = Snow {
                depth: 1.,
                density: MAX_SNOW_DENSITY,
                ..Default::default()
            };
            let input = pack.receive(&day, 100, None);
            let out = pack.step(
                &day,
                100,
                sky,
                geo.radlat,
                cover,
                &params,
                input,
                false,
                true,
                |_, _, _, _, _| {},
            ).unwrap();
            out.hourly.iter().sum::<f32>()
        };
        // A ripe pack and positive melt all day avoid retention and energy clipping.
        let other = melt(1., 0.);
        assert!(other > 0.);
        let solar = 0.0254 * 0.0607 * day.rad as f32 * 0.04184;
        for (alpha, factor) in [(0., 2.), (0.5, 1.), (0.7, 0.6), (1., 0.)] {
            assert!((melt(alpha, 0.) - other - factor * solar).abs() < 1e-6);
            assert_eq!(melt(alpha, 1.), melt(1., 1.));
        }
        assert_eq!(crate::runfile::snow(None).unwrap().solar_ratio(), 1.);
    }

    #[test]
    fn winter_source_limit_and_generated_clock() {
        for depth in [TRACE_LIMIT.next_down(), TRACE_LIMIT, TRACE_LIMIT.next_up()] {
            let mut pack = Snow::default();
            let mut day = Day {
                prcp: depth.into(),
                stmdur: 4. * 3600.,
                ..snowfall_day()
            };
            for j in [24, 25] {
                let input = pack.receive(&day, j, None);
                assert_eq!(pack.pending(), j == 24);
                assert_eq!(input.omitted_m > 0., depth <= TRACE_LIMIT);
                let delivered: f32 = input.hourly.iter().sum();
                assert_eq!(delivered > 0., depth > TRACE_LIMIT);
                assert!(
                    (delivered + input.omitted_m - depth / 2.).abs() <= 3. * f32::EPSILON * depth
                );
                day.prcp = 0.;
            }
        }
        for hours in [1, 2, 3, 24] {
            let mut pack = Snow::default();
            let day = Day {
                prcp: hours as f64 / 1000.,
                stmdur: hours as f64 * 3600.,
                ..snowfall_day()
            };
            let input = pack.receive(&day, 24, None);
            let start = if hours == 24 { 0 } else { 22 };
            for (i, r) in input.hourly.into_iter().enumerate() {
                assert_eq!(r > 0., (start..start + hours).contains(&i));
            }
            assert_eq!(pack.pending(), hours == 3);
            assert_eq!(input.restore, hours != 3);
        }
    }

    #[test]
    fn two_receivers_match_continuous_hourly_mass_and_heat() {
        // An independent absolute clock. A four-hour storm starts at
        // t=22, a second at t=24. No daily reset in this integral.
        let geo = geometry(39.17, 0., 0.);
        let simulate = |reverse: bool, report: bool| {
            let mut packs = [
                Snow::default(),
                Snow {
                    depth: 0.5,
                    density: 400.,
                    ..Default::default()
                },
            ];
            let mut stocks = [0., 0.2_f64];
            let mut last = [-12_f32; 2];
            let mut history = [Vec::new(), Vec::new()];
            for offset in 0..3 {
                let j = 24 + offset;
                let day = match offset {
                    0 => Day {
                        tmin: -12.,
                        tmax: -12.,
                        prcp: 0.004,
                        stmdur: 14400.,
                        ..snowfall_day()
                    },
                    1 => Day {
                        tmin: 4.,
                        tmax: 12.,
                        rad: 280.,
                        tdpt: 2.,
                        vwind: 3.,
                        prcp: 0.002,
                        stmdur: 7200.,
                        ..snowfall_day()
                    },
                    _ => Day {
                        tmin: -2.,
                        tmax: -2.,
                        prcp: 0.,
                        ..snowfall_day()
                    },
                };
                let sky = sunmap(day.rad as f32, j, geo);
                for i in if reverse { [1, 0] } else { [0, 1] } {
                    let rst = if i == 0 { 0. } else { -10. };
                    let params = snow_params(&format!("{rst}\n400\n250\n"));
                    let pack = &mut packs[i];
                    let input = pack.receive(&day, j, None);
                    let arrivals = input.hourly;
                    let mut calls = vec![];
                    let out = pack.step(
                        &day,
                        j,
                        sky,
                        geo.radlat,
                        0.,
                        &params,
                        input,
                        report,
                        offset == 0,
                        |air, raw, rad, s, rho| calls.push((air, raw, rad, s * rho / 1000.)),
                    ).unwrap();
                    if report {
                        pack.report("test");
                    }
                    assert_eq!(calls.len(), 24);
                    for (h, (air, raw, rad, opening)) in calls.into_iter().enumerate() {
                        let t = offset as usize * 24 + h;
                        let arrival = 0.001
                            * (usize::from((22..26).contains(&t))
                                + usize::from((24..26).contains(&t)))
                                as f64;
                        assert!(
                            (arrival - f64::from(arrivals[h])).abs()
                                <= arrival * f64::from(f32::EPSILON)
                        );
                        // Frost receives the opening stock before snowfall.
                        let scale = if i == 1 { 0.206 } else { 0.006 };
                        let bound = scale * 8. * (t + 1) as f64 * f64::from(f32::EPSILON);
                        assert!((f64::from(opening) - stocks[i]).abs() <= bound);
                        let temp = if (24..28).contains(&t) && (raw - last[i]).abs() >= 4. {
                            (raw + last[i]) / 2.
                        } else {
                            raw
                        };
                        assert_eq!(air, temp);
                        last[i] = air;
                        let rain = if air > rst { arrival } else { 0. };
                        if t == 24 {
                            assert!(air < 0. && raw > 0.);
                            assert_eq!(rain > 0., i == 1);
                        }
                        if i == 1 && offset == 1 {
                            // Saturated, deep pack: no retention or exhaustion.
                            // Sum MELT in binary64 with separate rain heat.
                            let tf = f64::from(air) * 1.8;
                            let solar = 0.0607 * f64::from(rad);
                            let air_term =
                                (0.025 * tf - 0.84 * (1. - f64::from(sky.cloud_fraction))) / 24.;
                            let wind = 0.0084 / 24. * day.vwind * 3600. / 1609.
                                * (0.22 * tf + 0.78 * 3.6)
                                * 1.57
                                / 10_f64.powf(1. / 6.);
                            let heat = 0.007 * 39.37 * rain * 3.6;
                            let predicted =
                                rain + 0.0254 * (solar + air_term + wind + heat).max(0.);
                            let tolerance = 32.
                                * f64::from(f32::EPSILON)
                                * (rain
                                    + 0.0254 * (solar.abs() + air_term.abs() + wind.abs() + heat));
                            assert!((f64::from(out.hourly[h]) - predicted).abs() <= tolerance);
                        }
                        stocks[i] += arrival - f64::from(out.hourly[h]);
                        history[i].push((air, rad, opening, out.hourly[h]));
                    }
                    assert!(
                        (f64::from(pack.swe()) - stocks[i]).abs()
                            <= 8.
                                * 72.
                                * f64::from(f32::EPSILON)
                                * if i == 1 { 0.206 } else { 0.006 }
                    );
                }
            }
            history
        };
        assert_eq!(simulate(false, false), simulate(true, true));
    }

    #[test]
    fn winter_tail_arrives_in_first_receiving_hour() {
        let geo = geometry(39.17, 0., 0.);
        let params = snow_params("-1\n100\n250\n");
        let mut pack = Snow::default();
        for j in [24, 25] {
            let temp = if j == 24 { -2. } else { -0.5 };
            let day = Day {
                tmin: temp,
                tmax: temp,
                prcp: if j == 24 { 0.003 } else { 0. },
                ..snowfall_day()
            };
            let input = pack.receive(&day, j, None);
            let out = pack.step(
                &day,
                j,
                sunmap(0., j, geo),
                geo.radlat,
                0.,
                &params,
                input,
                false,
                j == 24,
                |_, _, _, _, _| {},
            ).unwrap();
            assert!((pack.swe() - 0.002).abs() < 96. * f32::EPSILON * 0.003);
            assert_eq!(out.hourly[0], if j == 25 { 0.001 } else { 0. });
            assert_eq!(&out.hourly[1..], &[0.; 23]);
        }
    }

    #[test]
    fn bare_rain_requires_every_wet_hour_to_be_above_rst() {
        let geo = geometry(39.17, 0., 0.);
        let sky = sunmap(0., 1, geo);
        let mut params = snow_params("0\n100\n250\n");
        // HR_TMP uses the 0.5 C mean for this narrow temperature range.
        let day = Day {
            tmin: -0.,
            tmax: 1.,
            ..snowfall_day()
        };
        for rst in [0.5_f32.next_down(), 0.5, 0.5_f32.next_up()] {
            params.rst = rst.into();
            let mut pack = Snow::default();
            let input = pack.receive(&day, 1, None);
            let release = pack.step(
                &day,
                1,
                sky,
                geo.radlat,
                0.,
                &params,
                input,
                false,
                true,
                |_, _, _, _, _| {},
            ).unwrap();
            assert_eq!(release.bare_rain, rst < 0.5);
            let liquid = release.hourly.iter().sum::<f32>();
            let p = day.prcp as f32;
            assert!((liquid + pack.swe() - p).abs() <= 24. * f32::EPSILON * p);
            assert_eq!(pack.swe() > 0., rst >= 0.5);
        }
    }

    #[test]
    fn melting_all_new_snow_still_uses_hourly_timing() {
        let geo = geometry(39.17, 0., 0.);
        let params = snow_params("32\n522\n250\n");
        let day = Day {
            tmin: 0.,
            tmax: 10.,
            tdpt: 5.,
            rad: 500.,
            prcp: 0.001,
            stmdur: 3600.,
            ..snowfall_day()
        };
        let mut pack = Snow::default();
        let input = pack.receive(&day, 1, None);
        let release = pack.step(
            &day,
            1,
            sunmap(500., 1, geo),
            geo.radlat,
            0.,
            &params,
            input,
            false,
            true,
            |_, _, _, _, _| {},
        ).unwrap();
        assert_eq!(pack.swe(), 0.);
        assert!(!release.bare_rain);
        let p = day.prcp as f32;
        assert!((release.hourly.iter().sum::<f32>() - p).abs() <= 24. * f32::EPSILON * p);
    }

    #[test]
    fn hourly_melt_uses_cligen_wind_height() {
        let geo = geometry(39.48, 0., 0.);
        let sky = sunmap(0., 1, geo);
        let params = snow_params("0\n100\n250\n");
        // Saturated snow releases the full hourly melt. At 5 C with no solar
        // input or rain, only the temperature and wind terms contribute.
        for (wind, expected_mm) in [(5.6, 1.3104137), (0., 0.66675)] {
            let day = Day {
                prcp: 0.,
                tmin: 5.,
                tmax: 5.,
                tdpt: 5.,
                vwind: wind,
                ..snowfall_day()
            };
            let mut pack = Snow {
                depth: 1.,
                density: 400.,
                ..Default::default()
            };

            let input = pack.receive(&day, 1, None);
            let releases = pack.step(
                &day,
                1,
                sky,
                geo.radlat,
                0.,
                &params,
                input,
                false,
                true,
                |_, _, _, _, _| {},
            ).unwrap();
            for release in releases.hourly {
                let mm = release * 1000.;
                assert!(
                    (mm - expected_mm).abs() < 0.00001,
                    "wind={wind}, melt={mm} mm"
                );
            }
        }
    }

    #[test]
    fn mccall_mixed_pack_respects_the_density_limit_before_the_next_hour() {
        // P61 year 1 day 4. Hour 3 adds fresh snow to a pack at the
        // density limit. MELT sees no positive energy during these hours.
        let day = Day {
            day: 4,
            prcp: 0.0031,
            stmdur: 7.79 * 3600.,
            tmin: 0.5,
            tmax: 1.9,
            tdpt: -7.2,
            rad: 150.,
            vwind: 2.8,
            ..snowfall_day()
        };
        let params = snow_params("32\n6243\n15610\n");
        let geo = geometry(44.90, 0.510184109, 155.2655);
        let mut pack = Snow {
            depth: 0.0153256673,
            active: true,
            density: MAX_SNOW_DENSITY,
            ..Default::default()
        };
        pack.previous_temp = -6.47312164;
        let mut states = Vec::new();
        let input = pack.receive(&day, 4, None);
        let release = pack.step(
            &day,
            4,
            sunmap(150., 4, geo),
            geo.radlat,
            0.399999976,
            &params,
            input,
            false,
            false,
            |_, _, _, depth, density| states.push((depth, density)),
        ).unwrap();
        assert_eq!(states[2], (0.0153256673, MAX_SNOW_DENSITY));
        assert_eq!(release.hourly[..3], [0.; 3]);
        assert_eq!(states[3], (0.0160680041, MAX_SNOW_DENSITY));
        assert!(states.iter().all(|&(_, rho)| rho <= MAX_SNOW_DENSITY));
    }

    #[test]
    fn snowfall_density_changes_depth_and_conserves_water() {
        let day = snowfall_day();
        let geo = geometry(39.17, 0., 0.);
        let sky = sunmap(0., 1, geo);
        for density in [50., 100., 200., 522., 6243.] {
            let params = snow_params(&format!("0\n{density}\n15610\n"));
            let mut pack = Snow::default();

            let mut first_layer = None;
            for j in 1..=2 {
                let input = pack.receive(&day, j, None);
                let release = pack.step(
                    &day,
                    j,
                    sky,
                    geo.radlat,
                    0.,
                    &params,
                    input,
                    false,
                    j == 1,
                    |_, _, _, depth, rho| {
                        if depth > 0. && first_layer.is_none() {
                            first_layer = Some((depth, rho));
                        }
                    },
                ).unwrap();
                assert_eq!(release.hourly.iter().sum::<f32>(), 0.);
                assert!((pack.swe() - j as f32 * 0.003).abs() < 1e-8);
            }
            let (depth, rho) = first_layer.unwrap();
            assert_eq!(rho, (density as f32).min(522.));
            assert!((depth - 1. / rho).abs() < 1e-8);
        }
    }
}
}

#[cfg(test)]
#[test]
fn humidity_uses_the_receiving_day_and_only_wet_hp_hours() {
    use super::phase::Humidity;
    let geo = geometry(39.17, 0., 0.);
    let hp: SnowParams = toml::from_str("precipitation_phase='harder_pomeroy_hourly'").unwrap();
    let rst: SnowParams = toml::from_str("precipitation_phase='legacy_rst'").unwrap();
    // An impossible deficit is harmless on a dry day or under RST.
    let invalid = Humidity::DeficitPa {
        min: 611.,
        max: 611.,
    };
    let receive = |pack: &mut Snow, j, params: &SnowParams, humidity, depth| {
        let day = Day {
            tmin: -0.5,
            tmax: 0.5,
            tdpt: -10.,
            day: j,
            stmdur: 14400.,
            prcp: depth,
            ..snowfall_day()
        };
        let mut input = pack.receive(&day, j, None);
        input.humidity = Some(humidity);
        pack.step(
            &day,
            j,
            sunmap(0., j, geo),
            geo.radlat,
            0.,
            params,
            input,
            false,
            j == 24,
            |_, _, _, _, _| {},
        )
    };
    assert!(receive(&mut Snow::initial(0., &hp), 24, &hp, invalid, 0.).is_ok());
    assert!(receive(&mut Snow::default(), 24, &rst, invalid, 0.004).is_ok());
    let mut pack = Snow::initial(0., &hp);
    let rh = Humidity::RelativePct { min: 30., max: 90. };
    receive(&mut pack, 24, &hp, rh, 0.004).unwrap();
    assert!(pack.pending());
    // At the one-degree boundary the phase temperature is the daily
    // mean (0 C), giving exactly zero pressure with a 611 Pa deficit.
    let error = receive(&mut pack, 25, &hp, invalid, 0.).err().unwrap();
    assert!(error.contains("1-01-25 hour 1"), "{error}");
}

#[cfg(test)]
#[path = "winter_hourly_tests.rs"]
mod hourly_tests;

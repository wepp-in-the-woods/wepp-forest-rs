//! Forest b96bfced WINTER, HR_TMP, STMTIM, SNOWD and MELT. The decks
//! with ksflag=1 advance the channel frost column before SNOWD each hour.
use super::solar::*;
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;
use openwepp_input_contract::parsers::snow::SnowParseOutput;

pub(super) const TRACE_LIMIT: f32 = 0.0001;
const MAX_SNOW_DENSITY: f32 = 522.;
const CLIGEN_WIND_HEIGHT_M: f32 = 10.;

pub(super) struct WinterRelease {
    pub hourly: [f32; 24],
    /// CONTIN and WSHDRV may restore the original rainfall hyetograph.
    pub bare_rain: bool,
}

#[derive(Default)]
pub struct Snow {
    pub depth: f32,
    pub density: f32,
    age: u32,
    active: bool,
}
impl Snow {
    pub fn swe(&self) -> f32 {
        self.depth * self.density / 1000.
    }
    pub(super) fn step(
        &mut self,
        day: &Day,
        j: i32,
        sky: SunmapResult,
        latitude: f32,
        cover: f32,
        params: &SnowParseOutput,
        previous_temp: &mut f32,
        first_day: bool,
        mut frost_hour: impl FnMut(f32, f32, f32, f32, f32),
    ) -> WinterRelease {
        let fresh_density = params.newsnw.min(f64::from(MAX_SNOW_DENSITY)) as f32;
        let wind_adjustment = 1.57 * CLIGEN_WIND_HEIGHT_M.powf(-1. / 6.);
        let mut bare_rain = self.depth <= 0. && day.tmin >= 0. && day.prcp > 0.;
        let mut out = [0.; 24];
        let dur = (day.stmdur as f32 * 0.00027778).round().clamp(1., 24.);
        let start = if dur == 24. {
            1.
        } else {
            winter_random_start_hour(j).min(24. - dur)
        };
        self.age += 1;
        let (lo, hi) = (day.tmin as f32, day.tmax as f32);
        if !self.active {
            *previous_temp = lo;
        }
        self.active = true;
        let avg = (lo + hi) / 2.;
        let mut smooth = false;
        for (index, release) in out.iter_mut().enumerate() {
            let hour = index + 1;
            let h = hour as f32;
            let mut temp = hrtmp(hour, sky.halfdy, hi, lo);
            let surface_air = temp;
            let radiation = if hi - lo <= 1. {
                temp = avg;
                day.rad as f32 * 0.04184 / 24.
            } else {
                sky.estrad_mj_m2 * radcur(j as f32, h, latitude, sky.dsunmp) / sky.rpoth_mj_m2
            };
            if hi - lo > 1. && !first_day {
                let prev = *previous_temp;
                if hour == 1 {
                    smooth = (temp - prev).abs() >= 4.;
                }
                if smooth && hour <= 4 && (temp - prev).abs() >= 4. {
                    temp = (temp + prev) / 2.;
                }
            }
            *previous_temp = temp;
            frost_hour(temp, surface_air, radiation, self.depth, self.density);
            let precip_m = (day.prcp * 1000.) as f32 * 0.001;
            let water = if precip_m > TRACE_LIMIT && h >= start && h < start + dur {
                precip_m / dur
            } else {
                0.
            };
            let snow = if temp <= params.rst as f32 {
                water * (1000. / fresh_density)
            } else {
                0.
            };
            let mut rain = if snow > 0. { 0. } else { water };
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
                    let settle = if old_density > params.ssd as f32 {
                        1.
                    } else {
                        1. + (-2. * self.age as f32).exp() * 0.0416667
                    };
                    self.density = (old_density * settle).min(MAX_SNOW_DENSITY);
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
                    let a = 0.0607 * radiation * (1. - cover);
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
                    let d = 0.007 * (rain * 39.37) * if dew > 0. { dew } else { tf };
                    let energy = 0.0254 * (a + b + c + d);
                    let full = energy * 1000. / old_density >= old_depth;
                    let melt = if full {
                        old_depth * (old_density / 1000.)
                    } else {
                        energy.max(0.)
                    };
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
            *release += rain;
        }
        WinterRelease {
            hourly: out,
            bare_rain,
        }
    }
    pub fn end_winter(&mut self) {
        self.active = false;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use openwepp_input_contract::parsers::snow::parse_snow_from_str;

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

    #[test]
    fn bare_rain_requires_every_wet_hour_to_be_above_rst() {
        let geo = geometry(39.17, 0., 0.);
        let sky = sunmap(0., 1, geo);
        let mut params = parse_snow_from_str("0\n100\n250\n", Default::default()).unwrap();
        // HR_TMP uses the 0.5 C mean for this narrow temperature range.
        let day = Day {
            tmin: -0.,
            tmax: 1.,
            ..snowfall_day()
        };
        for rst in [0.5_f32.next_down(), 0.5, 0.5_f32.next_up()] {
            params.rst = rst.into();
            let mut pack = Snow::default();
            let release = pack.step(
                &day,
                1,
                sky,
                geo.radlat,
                0.,
                &params,
                &mut 0.,
                true,
                |_, _, _, _, _| {},
            );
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
        let params = parse_snow_from_str("32\n522\n250\n", Default::default()).unwrap();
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
        let release = pack.step(
            &day,
            1,
            sunmap(500., 1, geo),
            geo.radlat,
            0.,
            &params,
            &mut 0.,
            true,
            |_, _, _, _, _| {},
        );
        assert_eq!(pack.swe(), 0.);
        assert!(!release.bare_rain);
        let p = day.prcp as f32;
        assert!((release.hourly.iter().sum::<f32>() - p).abs() <= 24. * f32::EPSILON * p);
    }

    #[test]
    fn hourly_melt_uses_cligen_wind_height() {
        let geo = geometry(39.48, 0., 0.);
        let sky = sunmap(0., 1, geo);
        let params = parse_snow_from_str("0\n100\n250\n", Default::default()).unwrap();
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
            let mut previous = 5.;
            let releases = pack.step(
                &day,
                1,
                sky,
                geo.radlat,
                0.,
                &params,
                &mut previous,
                true,
                |_, _, _, _, _| {},
            );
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
        let params = parse_snow_from_str("32\n6243\n15610\n", Default::default()).unwrap();
        let geo = geometry(44.90, 0.510184109, 155.2655);
        let mut pack = Snow {
            depth: 0.0153256673,
            active: true,
            density: MAX_SNOW_DENSITY,
            ..Default::default()
        };
        let mut previous = -6.47312164;
        let mut states = Vec::new();
        let release = pack.step(
            &day,
            4,
            sunmap(150., 4, geo),
            geo.radlat,
            0.399999976,
            &params,
            &mut previous,
            false,
            |_, _, _, depth, density| states.push((depth, density)),
        );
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
            let params =
                parse_snow_from_str(&format!("0\n{density}\n15610\n"), Default::default()).unwrap();
            let mut pack = Snow::default();
            let mut previous = -5.;
            let mut first_layer = None;
            for j in 1..=2 {
                let release = pack.step(
                    &day,
                    j,
                    sky,
                    geo.radlat,
                    0.,
                    &params,
                    &mut previous,
                    j == 1,
                    |_, _, _, depth, rho| {
                        if depth > 0. && first_layer.is_none() {
                            first_layer = Some((depth, rho));
                        }
                    },
                );
                assert_eq!(release.hourly.iter().sum::<f32>(), 0.);
                assert!((pack.swe() - j as f32 * 0.003).abs() < 1e-8);
            }
            let (depth, rho) = first_layer.unwrap();
            assert_eq!(rho, (density as f32).min(522.));
            assert!((depth - 1. / rho).abs() < 1e-8);
        }
    }
}

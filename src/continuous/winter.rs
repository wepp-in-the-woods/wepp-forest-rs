//! Forest b96bfced WINTER, HR_TMP, STMTIM, SNOWD and MELT. The decks
//! with ksflag=1 advance the channel frost column before SNOWD each hour.
use super::solar::*;
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;
use openwepp_input_contract::parsers::snow::SnowParseOutput;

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
    pub fn step(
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
    ) -> [f32; 24] {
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
            let water = if precip_m > 0.0001 && h >= start && h < start + dur {
                precip_m / dur
            } else {
                0.
            };
            let snow = if temp <= params.rst as f32 {
                water * 10.
            } else {
                0.
            };
            let mut rain = if snow > 0. { 0. } else { water };
            if snow > 0. {
                self.age = 1;
            }
            if self.depth <= 0. {
                self.depth = snow;
                self.density = if snow > 0. { params.newsnw as f32 } else { 0. };
            } else {
                let old_depth = self.depth;
                let old_density = self.density;
                if avg < 0. {
                    let settle = if old_density > params.ssd as f32 {
                        1.
                    } else {
                        1. + (-2. * self.age as f32).exp() * 0.0416667
                    };
                    self.density = (old_density * settle).min(522.);
                    self.depth = self.depth * old_density / self.density;
                }
                if avg >= 0. || snow > 0. {
                    let mixed_depth = self.depth + snow;
                    self.density =
                        (self.density * self.depth + params.newsnw as f32 * snow) / mixed_depth;
                    self.depth = mixed_depth;
                }
                if avg >= 0. {
                    let tf = temp * 1.8;
                    let dew = day.tdpt as f32 * 1.8;
                    let wind = day.vwind as f32 * 3600. / 1609.;
                    let a = 0.0607 * radiation * (1. - cover);
                    let b =
                        0.025 / 24. * tf - 0.84 * (1. - sky.cloud_fraction) * (1. - cover) / 24.;
                    // In MELT, -1/6 is integer division, so windh**(-1/6)=1.
                    let c = if wind > 0. {
                        0.0084 / 24. * wind * (1. - 0.8 * cover) * (0.22 * tf + 0.78 * dew) * 1.57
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
            *release += rain;
        }
        out
    }
    pub fn end_winter(&mut self) {
        self.active = false;
    }
}

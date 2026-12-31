//! Forest b96bfced SCON and EVAP.
//! The stage-one deficit, stage-two deficit and drying time persist across days.
use super::{
    DISTRIBUTED, Depth,
    plant::Plant,
    portable::{exp, log},
    soil::Layer,
    solar::SunmapResult,
};
use openwepp_climate_runtime_adapter::SharedNoBreakpointForcing as Day;

pub(super) struct DailyEt {
    albedo: f32,
    limit: Depth,
    stage_one: Depth,
    stage_two: Depth,
    drying_time: Depth,
}

impl DailyEt {
    pub(super) fn new(surface: &Layer, albedo: f32) -> Self {
        let transfer =
            4.165 + 2.456 * surface.sand - 1.703 * surface.clay - 4. * surface.sand.powi(2);
        Self {
            albedo,
            limit: 0.009 * (transfer.max(3.) - 3.).powf(0.42) as Depth,
            stage_one: 0.,
            stage_two: 0.,
            drying_time: 0.,
        }
    }

    fn soil_demand(&mut self, fin: &mut Depth, demand: Depth) -> Depth {
        let infiltration = *fin;
        let recharge = if self.stage_one < self.limit {
            self.stage_two = 0.;
            infiltration
        } else if infiltration >= self.stage_two {
            let recharge = infiltration - self.stage_two;
            *fin = recharge;
            self.stage_one = self.limit;
            self.drying_time = 0.;
            self.stage_two = 0.;
            recharge
        } else {
            self.drying_time += 1.;
            let drying = 0.0035 * self.drying_time.sqrt() - self.stage_two;
            let soil = if infiltration > 0. {
                let wetting = 0.8 * infiltration;
                if drying > wetting {
                    drying + infiltration
                } else {
                    wetting
                }
            } else {
                drying
            }
            .min(demand);
            self.stage_two += soil - infiltration;
            self.drying_time = (self.stage_two / 0.0035).powi(2);
            return soil;
        };
        self.stage_one = (self.stage_one - recharge).max(0.) + demand;
        let excess = self.stage_one - self.limit;
        if excess > 0. {
            self.stage_two = 0.6 * excess;
            self.drying_time = (self.stage_two / 0.0035).powi(2);
            demand - 0.4 * excess
        } else {
            demand
        }
    }

    /// Returns potential transpiration, soil evaporation and residue evaporation (m).
    pub(super) fn evaporate(
        &mut self,
        plant: &Plant,
        day: &Day,
        elevation: f32,
        sky: &SunmapResult,
        infiltration: &mut Depth,
        intercepted: Depth,
        layers: &mut [Layer],
        wind_supplied: bool,
    ) -> (Depth, Depth, Depth) {
        let bare = exp(-0.5 * (plant.standing + plant.residue + 0.1));
        let albedo = if plant.lai > 0. {
            0.23 * (1. - bare) + self.albedo * bare
        } else {
            self.albedo
        };
        let t = (day.tmax as f32 + day.tmin as f32) / 2.;
        let eo = if wind_supplied {
            penman(
                t,
                day.tdpt as f32,
                day.rad as f32,
                day.vwind as f32,
                elevation,
                // SUNMAP stores RADPOT before converting RPOTH to MJ/m².
                sky.radpot_ly,
                albedo,
            )
        } else {
            let tk = t + 273.;
            let delta = (21.255 - 5304. / tk).exp() * 5304. / tk.powi(2);
            0.00128 * (day.rad as f32 * (1. - albedo) / 58.3) * (delta / (delta + 0.68))
        };
        let soil = self.soil_demand(infiltration, ((eo * bare) as Depth - intercepted).max(0.));
        let ep = if plant.lai > 3. {
            eo
        } else {
            plant.lai * eo / 3.
        };
        let ep = ep as Depth;
        let eo = eo as Depth;
        let mut es = (soil as Depth + intercepted).max(0.);
        if eo < es + ep {
            es = eo - ep;
        }
        if layers.is_empty() {
            return (ep, 0., intercepted);
        }
        let mut remaining = es - intercepted;
        if remaining < 0. {
            layers[0].st -= remaining;
            return (ep, 0., intercepted + remaining);
        }
        es = remaining;
        let mut top = 0.;
        for layer in layers {
            let bottom = top + layer.dz as Depth;
            let available = if bottom > 0.10 {
                layer.st * (0.10 - top) / (bottom - top)
            } else {
                layer.st
            };
            // At subnormal storage the overlap product can round up before
            // division. D6 retains those traces, so bound the actual debit.
            let available = if DISTRIBUTED {
                available.min(layer.st)
            } else {
                available
            };
            let draw = available.max(0.).min(remaining);
            layer.st -= draw;
            if !DISTRIBUTED && layer.st < super::TRACE_STOCK_M as Depth {
                layer.st = 0.;
            }
            remaining -= draw;
            if remaining == 0. || bottom >= 0.10 {
                break;
            }
            top = bottom;
        }
        (ep, es - remaining, intercepted)
    }
}

fn penman(
    t: f32,
    dew: f32,
    radiation: f32,
    wind: f32,
    elevation: f32,
    potential: f32,
    albedo: f32,
) -> f32 {
    let tk = t + 273.;
    // Forest portable_math.c rounds each Penman intrinsic back to REAL.
    let saturation = 0.1 * exp(54.879 - 5.029 * log(tk) - 6790.5 / tk);
    let humidity = exp(17.27 * dew / (237.3 + dew)) / exp(17.27 * t / (237.3 + t));
    let vapor = saturation * humidity.min(1.);
    let slope = saturation * (6790.5 / tk - 5.029) / tk;
    let gamma = 0.00066 * (101.3 - 0.01055 * elevation);
    let ra = radiation / 23.9;
    // EVAP computes TK**4 in REAL. Keep the same two rounded products
    // on targets where powi can call a different math runtime.
    let tk2 = tk * tk;
    let longwave = (0.34 - 0.14 * vapor.sqrt()) * 4.9e-9 * (tk2 * tk2);
    let net = (ra * (1. - albedo) - longwave * (0.9 * ra / (potential / 23.9) + 0.1)).max(0.);
    (slope * net / (2.501 - 0.0022 * t) + gamma * (2.7 + 1.63 * wind) * (saturation - vapor))
        * 0.001
        / (slope + gamma)
}

control_tests! {
mod tests {
    use super::*;

    #[test]
    fn hoytville_penman_preserves_native_radiation_and_vapor_pressure() {
        use crate::continuous::solar::{geometry, sunmap};

        // EVAP on archive 1605. Hold albedo at the observed 0.23 and
        // use LAI > 3 to read potential ET directly from the plant flux.
        for (year, day, high, low, dew, rad, wind, expected) in [
            (2014, 1, 1.06, -4.82, -1.72, 37.285, 2.63, 6.28820362e-6),
            (
                2016,
                13,
                -8.83,
                -14.54,
                -14.54,
                185.229,
                4.25,
                6.56633521e-4,
            ),
        ] {
            let forcing = Day {
                year,
                mon: 2,
                day,
                tmax: high,
                tmin: low,
                tdpt: dew,
                rad,
                vwind: wind,
                prcp: 0.,
                stmdur: 0.,
                timep: 0.,
                ip: 0.,
                ninten: 0,
                avrint: 0.,
                mxint: 0.,
                stmget_peak_m_s: 0.,
                timem: vec![],
                intsty: vec![],
                wind: 0.,
            };
            let sky = sunmap(rad as f32, 31 + day as i32, geometry(41.36, 0.005, 270.));
            let mut plant = Plant::unplanted(0.);
            plant.lai = 4.;
            let mut state = DailyEt {
                albedo: 0.23,
                limit: 0.01,
                stage_one: 0.,
                stage_two: 0.,
                drying_time: 0.,
            };
            let (ep, _, _) =
                state.evaporate(&plant, &forcing, 206., &sky, &mut 0., 0., &mut [], true);
            assert_eq!(ep, expected, "{year}");
        }
    }

    #[test]
    fn p326_january_first_potential_et() {
        // EVAP entry and return in release/wepp_261207_hill on 2020/001.
        let bare = (-0.5_f32 * (0.379434019 + 0.1)).exp();
        let eo = penman(
            4.70000029,
            3.,
            82.,
            8.8,
            420.,
            274.493683,
            0.23 * (1. - bare) + 0.09 * bare,
        );
        assert!((eo - 0.000971482485).abs() < 1e-8);
        let ep = 2.32028675 * eo / 3.;
        assert!((ep - 0.00075137266).abs() < 1e-8);
    }

    #[test]
    fn p962_bare_field_january_first() {
        // 2008/001 EVAP on the original P962 deck, before crop emergence.
        let eo = penman((1.1 - 10.6) / 2., -7.6, 104., 3.2, 801., 237.420441, 0.16);
        assert!((eo - 0.000489178405).abs() < 1e-8);
        let soil = eo * (-0.5_f32 * (1.00111842 + 0.1)).exp();
        assert!((soil - 0.000282073597).abs() < 1e-8);
    }

    #[test]
    fn p326_stage_two_after_partial_wetting() {
        // 2020/053 EVAP entry and return in the pinned hillslope release.
        let mut state = DailyEt {
            albedo: 0.09,
            limit: 0.00960199162,
            stage_one: 0.0100609101,
            stage_two: 0.000275351107,
            drying_time: 0.0061892434,
        };
        let mut fin = 0.000134699862;
        let soil = state.soil_demand(&mut fin, 0.000334237004);
        assert!((soil - 0.000334237004).abs() < 1e-9);
        assert!((state.stage_two - 0.000474888249).abs() < 1e-9);
        assert!((state.drying_time - 0.0184097029).abs() < 1e-7);
    }

    #[test]
    fn stage_transition_and_wetting() {
        let mut state = DailyEt {
            albedo: 0.09,
            limit: 0.01,
            stage_one: 0.009,
            stage_two: 0.,
            drying_time: 0.,
        };
        assert!((state.soil_demand(&mut 0., 0.003) - 0.0022).abs() < 1e-8);
        assert!((state.stage_two - 0.0012).abs() < 1e-8);
        let mut wetting = 0.0062;
        assert!((state.soil_demand(&mut wetting, 0.001) - 0.001).abs() < 1e-8);
        assert!((state.stage_one - 0.006).abs() < 1e-8);
        assert_eq!(state.stage_two, 0.);
        assert!((wetting - 0.005).abs() < 1e-8);
    }
}
}

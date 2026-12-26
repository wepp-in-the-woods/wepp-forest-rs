// Blackwood study only. State masses and heat equivalents in m water,
// time in hours, temperature in °C relative to freezing. See ../melt/energy.py.
const CP_OVER_L: f64 = 2.1 / 333.4; // kJ/(kg K) / kJ/kg
const WATER_KG_M3: f64 = 1000.;
const SECONDS_H: f64 = 3600.;

#[derive(Clone, Copy, Debug)]
struct Forcing {
    air: f64,
    dry: f64,
    slope: f64,
    rain_heat: f64,
}

#[derive(Clone, Copy, Debug, Default)]
struct Phase {
    ice: f64,
    liquid: f64,
    temp: f64,
    melt: f64,
    freeze: f64,
    excess: f64,
    unused: f64,
    cold_h: f64,
}

// Negative of the derivative of the dry MELT terms with respect to
// pack temperature when both air and dew are differences from the pack.
fn slope(wind_mph: f64, cover: f64, wind_adjust: f64) -> f64 {
    let wind = if wind_mph > 0. {
        0.0084 * wind_mph * (1. - 0.8 * cover) * wind_adjust + 0.8 * cover * 0.045
    } else {
        0.045
    };
    0.0254 * 1.8 / 24. * (0.025 + wind)
}

impl Phase {
    fn transfer(&mut self, heat: f64) {
        let melt = self.ice.min(heat.max(0.));
        let freeze = self.liquid.min((-heat).max(0.));
        self.ice = (self.ice - melt) + freeze;
        self.liquid = (self.liquid - freeze) + melt;
        self.melt += melt;
        self.freeze += freeze;
    }

    // Equilibrate incoming mass, then integrate signed atmospheric supply
    // across the cold and mixed-phase intervals. No substeps or daily gate.
    fn hour(ice: f64, liquid: f64, snow: f64, temp: f64, met: Forcing) -> Self {
        let mut state = Self {
            ice: ice + snow,
            liquid,
            ..Self::default()
        };
        if state.ice == 0. {
            // Bare rain bypasses the snow exchange entirely.
            state.excess = met.rain_heat;
            return state;
        }
        let mixing = CP_OVER_L * (ice * temp + snow * met.air.min(0.)) + met.rain_heat;
        state.transfer(mixing);
        state.excess = (mixing - state.melt).max(0.);
        let cold = (-(mixing + state.freeze)).max(0.);
        if state.ice == 0. {
            state.unused = met.dry;
            return state;
        }
        let q = met.dry;
        let k = met.slope;
        if q < 0. {
            // At freezing, energy removal freezes liquid before cooling ice.
            let frozen = state.liquid.min(-q);
            state.transfer(-frozen);
            state.cold_h = (1. - frozen / -q).max(0.);
        } else if cold > 0. {
            let tau = CP_OVER_L * state.ice / k;
            state.cold_h = if q == 0. {
                1.
            } else {
                (tau * (cold / (tau * q)).ln_1p()).min(1.)
            };
        }
        if state.cold_h > 0. && (q <= 0. || state.cold_h == 1.) {
            let capacity = CP_OVER_L * state.ice;
            let initial = -cold / capacity;
            state.temp =
                (initial + (q / k - initial) * -(-state.cold_h * k / capacity).exp_m1()).min(0.);
        }
        if q > 0. {
            let available = q * (1. - state.cold_h);
            state.unused = (available - state.ice).max(0.);
            state.transfer(available);
        }
        state
    }
}

impl Inventory {
    fn update(
        self,
        stage: Phase,
        snow: Depth,
        depth_new: Depth,
        rain: Depth,
        settle: Depth,
        pores: Depth,
    ) -> Exchange {
        let ice = stage.ice as Depth;
        let volume = self.depth / settle + depth_new;
        // Melt shortens the mixed pack. Refrozen water fills pore volume
        // before adding volume. Bound by the specific volume of pure ice.
        let original = self.ice + snow;
        let depth = if ice > 0. {
            (volume * (ice / original).min(1.)).max(ice * (1000. / 917.))
        } else {
            0.
        };
        let room = (depth - ice * (1000. / 917.)).max(0.) * pores;
        let capacity = room.min((depth * (MAX_SNOW_DENSITY / 1000.) - ice).max(0.));
        let available = stage.liquid as Depth;
        let liquid = available.min(capacity);
        let released = available - liquid;
        Exchange {
            pack: Inventory { ice, liquid, depth },
            released,
            rain_out: rain.min(released),
            melted: stage.melt as Depth,
            capacity,
            cap_extra: available.min(room) - liquid,
        }
    }
}

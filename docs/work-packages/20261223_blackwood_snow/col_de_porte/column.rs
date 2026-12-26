// Standalone snow-only replay. Keep the experimental phase and conduction
// solvers at 8081b598 and ab50e77d, and SUNMAP from the Forest tree.
#![allow(dead_code)]
use std::io::{self, Read, Write};
#[path = "../../../../src/continuous/portable.rs"]
mod portable;
#[path = "../../../../src/continuous/solar.rs"]
mod solar;
#[cfg(standard)]
type Depth = f32;
#[cfg(not(standard))]
type Depth = f64;
const MAX_SNOW_DENSITY: Depth = 522.;
const FRESH_VOLUME: Depth = 1000. / 100.; // same 100 kg/m3 as the Blackwood trials
include!("../storage/store.rs");
include!("../enthalpy/phase.rs");
include!("../load/creep.rs");
include!("../conduction/flux.rs");

#[derive(Default, Clone, Copy)]
struct State {
    pack: Inventory,
    temp: f64,
}

// Forest WINTER MELT in src/continuous/winter.rs. Hourly station forcing,
// open level meadow, so cover is zero. Daily SUNMAP cloud fraction is
// common to all treatments. The archive supplies the rain/snow split.
fn forcing(
    air: f32,
    dew: f32,
    wind_ms: f32,
    shortwave: f32,
    cloud: f32,
    albedo: f64,
    rain: Depth,
) -> Forcing {
    let tf = air * 1.8;
    let td = dew * 1.8;
    let wind = wind_ms * 3600. / 1609.;
    let adjust = 1.57 * 10_f32.powf(-1. / 6.);
    let a = 0.0607 * shortwave * ((1. - albedo) / (1. - 0.50)) as f32;
    let b = 0.025 / 24. * tf - 0.84 * (1. - cloud) / 24.;
    let c = if wind > 0. {
        0.0084 / 24. * wind * (0.22 * tf + 0.78 * td) * adjust
    } else {
        0.045 / 24. * tf
    };
    let d = 0.007 * (rain * 39.37) * (if td > 0. { td } else { tf }) as Depth;
    Forcing {
        air: air.into(),
        dry: 0.0254 * (a + b + c) as f64,
        slope: slope(wind.into(), 0., adjust.into()),
        rain_heat: 0.0254 * d as f64,
    }
}

// Integral of signed atmospheric exchange in the whole-pack experiment.
// First consume available cold content or liquid. Then integrate the
// linear heat response over the remaining cold part of the hour.
fn bulk_heat(initial: State, snow: f64, rain: f64, f: Forcing, p: Phase) -> f64 {
    let mass = initial.pack.ice as f64 + snow;
    if mass == 0. {
        return 0.;
    }
    let mix =
        CP_OVER_L * (initial.pack.ice as f64 * initial.temp + snow * f.air.min(0.)) + f.rain_heat;
    if mix >= mass {
        return 0.;
    }
    let cold = (-mix - rain).max(0.);
    let q = f.dry;
    let sensible = if p.cold_h == 0. {
        0.
    } else {
        let cap = CP_OVER_L * (mass + rain); // all incoming liquid frozen during cold interval
        (cold + q * cap / f.slope) * -(-f.slope * p.cold_h / cap).exp_m1()
    };
    sensible + q * (1. - p.cold_h) - p.unused
}
impl State {
    fn step(&mut self, snow: Depth, rain: Depth, f: Forcing, arm: usize) -> [f64; 11] {
        let settle = loading(self.pack, self.temp);
        let (phase, energy, returned) = if arm == 0 {
            let phase = Phase::hour(self.pack.ice as f64, rain as f64, snow as f64, self.temp, f);
            (
                phase,
                bulk_heat(*self, snow as f64, rain as f64, f, phase),
                0.,
            )
        } else {
            let flux = surface(self.pack, self.temp, settle, snow, rain, f);
            let flux = if arm == 2 { flux.equilibrate() } else { flux };
            (flux.phase, flux.contact, flux.returned)
        };
        let x = self
            .pack
            .update(phase, snow, snow * FRESH_VOLUME, rain, settle, 0.);
        self.pack = x.pack;
        self.temp = phase.temp;
        [
            self.pack.ice as f64,
            self.pack.depth as f64,
            phase.temp,
            x.released as f64,
            phase.melt,
            phase.freeze,
            returned,
            energy,
            phase.excess,
            phase.unused,
            phase.cold_h,
        ]
    }
}
fn main() -> io::Result<()> {
    let mut buf = Vec::new();
    io::stdin().read_to_end(&mut buf)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut packs = [State::default(); 3];
    let mut gate: Depth = 0.;
    let geo = solar::geometry(45.30, 0., 0.);
    let mut cloud = 0.;
    let mut emit = |v: &[f64]| -> io::Result<()> {
        for a in v {
            out.write_all(&a.to_le_bytes())?;
        }
        Ok(())
    };
    assert_eq!(buf.len() % (11 * 8), 0);
    for (i, row) in buf.chunks_exact(11 * 8).enumerate() {
        let a: [f64; 11] =
            std::array::from_fn(|j| f64::from_le_bytes(row[8 * j..8 * j + 8].try_into().unwrap()));
        let [
            first,
            j,
            day_sw,
            mid,
            air,
            dew,
            wind,
            sw,
            albedo,
            rain,
            snow,
        ] = a;
        if first != 0. {
            packs = [State::default(); 3];
            gate = 0.;
        }
        if i % 24 == 0 {
            cloud = solar::sunmap((day_sw / 0.04184) as f32, j as i32, geo).cloud_fraction;
        }
        let (rain, snow) = (rain as Depth, snow as Depth);
        let f = forcing(
            air as f32,
            dew as f32,
            wind as f32,
            sw as f32,
            cloud,
            albedo,
            rain,
        );
        let melt = if mid >= 0. {
            gate.min((f.dry + f.rain_heat).max(0.) as Depth)
        } else {
            0.
        };
        gate = (gate - melt) + snow;
        emit(&[
            cloud.into(),
            f.dry,
            f.slope,
            f.rain_heat,
            gate as f64,
            (rain + melt) as f64,
            melt as f64,
        ])?;
        for (arm, p) in packs.iter_mut().enumerate() {
            emit(&p.step(snow, rain, f, arm))?;
        }
    }
    out.flush()
}

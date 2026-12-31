// Standalone experiment entry point. simulate.py compiles this after the
// definitions in ../col_de_porte/column.rs, using the same State::step.
// Positive flux warms snow. Forcing uses m of melt equivalent per hour.
const K0: f64 = 273.15;
const SIGMA: f64 = 5.670374419e-8;
const W_PER_M_H: f64 = 333_400_000. / 3600.; // latent heat per m of water / seconds
const D_EMIT: f64 = 4. * SIGMA * K0 * K0 * K0 / W_PER_M_H;

fn treatment(
    mut f: Forcing,
    sw_change: f64,
    lw_change: f64,
    use_sw: bool,
    use_lw: bool,
) -> Forcing {
    if use_sw {
        f.dry += sw_change / W_PER_M_H;
    }
    if use_lw {
        f.dry += lw_change / W_PER_M_H;
        f.slope += D_EMIT - 0.0254 * 1.8 / 24. * 0.025;
    }
    f
}

// Verification only. Approximate the fourth-power ODE by successively
// shorter temperature chords. Within each chord solve the linear law
// analytically, including the time of first reaching the melting point.
fn fourth(t: f64, f: Forcing) -> f64 {
    let curvature = t * t * (6. * K0 * K0 + t * (4. * K0 + t));
    f.dry - f.slope * t - SIGMA * curvature / W_PER_M_H
}

fn integrate(mut t: f64, mut hours: f64, cap: f64, f: Forcing, step: f64) -> (f64, f64) {
    loop {
        let q = fourth(t, f);
        if q == 0. {
            return (t, 0.);
        }
        let next = if q > 0. { (t + step).min(0.) } else { t - step };
        let end = fourth(next, f);
        let slope = (q - end) / (next - t);
        let tau = cap / slope;
        assert!(slope > 0. && t > -K0);
        if q * end > 0. {
            let transit = tau * ((q - end) / end).ln_1p();
            if transit < hours {
                hours -= transit;
                if next == 0. {
                    return (0., hours);
                }
                t = next;
                continue;
            }
        }
        return ((t + (q / slope) * -(-hours / tau).exp_m1()).min(0.), 0.);
    }
}

fn verification(s: &mut State, snow: Depth, rain: Depth, f: Forcing, step: f64) -> [f64; 11] {
    let ice = s.pack.ice as f64;
    let mut p = Phase::hour(ice, rain as f64, snow as f64, s.temp, f);
    if p.cold_h == 0. {
        return s.step(snow, rain, f, 0);
    }
    // When subfreezing, all liquid has frozen. With positive dry input the
    // entire hour is available for warming followed by melt. Under cooling
    // preserve the exact fraction spent freezing liquid at 0 °C first.
    let mass = ice + snow as f64 + rain as f64;
    let cap = CP_OVER_L * mass;
    let mix = CP_OVER_L * (ice * s.temp + snow as f64 * f.air.min(0.)) + f.rain_heat;
    let t0 = (mix + rain as f64).min(0.) / cap;
    let hours = if f.dry > 0. { 1. } else { p.cold_h };
    let (temp, ripe) = integrate(t0, hours, cap, f, step);
    if f.dry > 0. {
        let available = f.dry * ripe;
        p = Phase {
            ice: mass,
            freeze: rain as f64,
            cold_h: 1. - ripe,
            unused: (available - mass).max(0.),
            ..Phase::default()
        };
        p.transfer(available);
    }
    p.temp = temp;
    let energy = cap * (temp - t0) + f.dry * (1. - p.cold_h) - p.unused;
    let x = s.pack.update(
        p,
        snow,
        snow * FRESH_VOLUME,
        rain,
        loading(s.pack, s.temp),
        0.,
    );
    s.pack = x.pack;
    s.temp = temp;
    [
        s.pack.ice as f64,
        s.pack.depth as f64,
        temp,
        x.released as f64,
        p.melt,
        p.freeze,
        0.,
        energy,
        p.excess,
        p.unused,
        p.cold_h,
    ]
}

fn main() -> io::Result<()> {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    // Keep the four trial histories independent. The final four entries
    // check convergence in the two longwave cases only.
    let mut states = [State::default(); 8];
    assert_eq!(input.len() % (10 * 8), 0);
    for row in input.chunks_exact(10 * 8) {
        let [first, air, dew, wind, sw, cloud, rain, snow, ds, dl] =
            std::array::from_fn(|j| f64::from_le_bytes(row[8 * j..8 * j + 8].try_into().unwrap()));
        if first != 0. {
            states.fill(State::default());
        }
        let (rain, snow) = (rain as Depth, snow as Depth);
        let base = forcing(
            air as f32,
            dew as f32,
            wind as f32,
            sw as f32,
            cloud as f32,
            0.50,
            rain,
        );
        let solar_only = treatment(base, ds, dl, true, false);
        let longwave_only = treatment(base, ds, dl, false, true);
        let both = treatment(base, ds, dl, true, true);
        let cases = [
            (base, None),
            (longwave_only, None),
            (solar_only, None),
            (both, None),
            (longwave_only, Some(0.25)),
            (both, Some(0.25)),
            (longwave_only, Some(0.0625)),
            (both, Some(0.0625)),
        ];
        for (s, (f, step)) in states.iter_mut().zip(cases) {
            let result = match step {
                None => s.step(snow, rain, f, 0),
                Some(_) if cfg!(standard) => break,
                Some(dx) => verification(s, snow, rain, f, dx),
            };
            for v in [f.dry, f.slope, f.rain_heat].into_iter().chain(result) {
                out.write_all(&v.to_le_bytes())?;
            }
        }
    }
    out.flush()
}

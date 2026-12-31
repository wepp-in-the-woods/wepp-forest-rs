// Manual only. Compile without any production-model changes.
type Depth = f64;
const MAX_SNOW_DENSITY: Depth = 522.;
include!("../storage/store.rs");
include!("phase.rs");

fn weather(q: f64, rain_heat: f64) -> Forcing {
    Forcing {
        air: -6.,
        dry: q,
        slope: slope(4., 0.9, 1.),
        rain_heat,
    }
}
fn close(a: f64, b: f64) {
    assert!(
        (a - b).abs() <= 64. * f64::EPSILON * (1. + a.abs() + b.abs()),
        "{a} != {b}"
    );
}

#[test]
fn reaches_freezing_partway_through_an_hour() {
    for mass in [0.001, 0.3, 2.] {
        let k = weather(0., 0.).slope;
        let cap = CP_OVER_L * mass;
        let limit = 3. * k / (k / cap).exp_m1();
        for q in [
            limit.next_down(),
            limit,
            limit.next_up(),
            limit * 0.5,
            limit * 2.,
        ] {
            let p = Phase::hour(mass, 0., 0., -3., weather(q, 0.));
            let root = (cap / k) * (1. + 3. * k / q).ln();
            close(p.melt, (q * (1. - root)).clamp(0., mass));
            close(p.temp, (q / k + (-3. - q / k) * (-k / cap).exp()).min(0.));
            assert!(p.temp <= 0. && (p.melt == 0. || p.temp == 0.));
        }
    }
}

#[test]
fn wet_mass_and_mixing_energy() {
    let cold = CP_OVER_L * (0.2 * 3. + 0.1 * 6.);
    for rain in [0., cold.next_down(), cold, cold.next_up(), 0.04] {
        let p = Phase::hour(0.2, rain, 0.1, -3., weather(0., 0.));
        close(p.freeze, rain.min(cold));
        close(p.ice + p.liquid, 0.3 + rain);
        assert!(p.temp <= 0. && (p.temp == 0. || p.liquid == 0.));
    }
    let p = Phase::hour(0.2, 0.02, 0.1, -3., weather(0., cold + 0.001));
    close(p.melt, 0.001);
    close(p.liquid, 0.021);
}

#[test]
fn cooling_after_refreeze() {
    let supply = 0.002_f64;
    for l in [
        0.,
        0.001,
        supply.next_down(),
        supply,
        supply.next_up(),
        0.01,
    ] {
        let w = weather(-supply, 0.);
        let p = Phase::hour(0.1, l, 0., 0., w);
        close(p.freeze, supply.min(l));
        let c = (0.1 + l) * CP_OVER_L;
        close(
            p.temp,
            -supply / w.slope * (1. - (-w.slope / c * (1. - l / supply).max(0.)).exp()),
        );
        assert!(p.temp <= 0. && (p.temp == 0. || p.liquid == 0.));
    }
}

#[test]
fn bare_and_depletion() {
    let water = 0.001_f64;
    let b = Phase::hour(0., 0.01, 0., 0., weather(-0.01, 0.001));
    close(b.liquid, 0.01);
    close(b.excess, 0.001);
    for q in [water.next_down(), water, water.next_up(), 2. * water] {
        let p = Phase::hour(water, 0., 0., 0., weather(q, 0.));
        close(p.melt, q.min(water));
        close(p.unused, (q - water).max(0.));
        let mix = Phase::hour(water, 0.1, 0., 0., weather(-0.01, q));
        close(mix.excess, (q - water).max(0.));
        if q >= water {
            assert_eq!(mix.ice, 0.);
            close(mix.unused, -0.01);
        }
    }
}

#[test]
fn drainage_and_new_snow() {
    let met = Forcing {
        air: 1.,
        ..weather(0.001, 0.)
    };
    let phase = Phase::hour(0., 0., 0.01, 0., met);
    for pores in [0., 0.01] {
        let x = Inventory::default().update(phase, 0.01, 0.1, 0., 1., pores);
        close(x.pack.depth, 0.09);
        close(x.pack.ice, 0.009);
        close(x.pack.liquid, pores * (0.09 - 0.009 / 0.917));
        close(x.pack.liquid + x.released, 0.001);
    }
    let p = Phase::hour(0.1, 0.001, 0., -5., weather(0., 0.));
    let pack = Inventory {
        ice: 0.1,
        liquid: 0.,
        depth: 0.25,
    };
    let x = pack.update(p, 0., 0., 0.001, 1., 0.01);
    close(x.pack.depth, 0.25);
    close(x.pack.ice, 0.101);
    close(x.released, 0.);
}

// Diagnostic ice temperature only. Forest still supplies all melt.
// Essery (2015) Tables 1-2. One bulk centre, insulated base, air boundary.
const ICE_J_KG_K: f64 = 2100.;
const K_W_M_K: f64 = 0.24;
const WATER_KG_M3: f64 = 1000.;
const SECONDS_H: f64 = 3600.;

#[derive(Clone, Copy)]
struct Thermal {
    end_c: f64,
    warm_h: f64,
}

fn exposure(start_c: f64, air_c: f64, ice: f64, depth: f64, hours: f64) -> Thermal {
    if ice == 0. {
        return Thermal {
            end_c: 0.,
            warm_h: 0.,
        };
    }
    let tau_h = ICE_J_KG_K * WATER_KG_M3 * ice * depth / (2. * K_W_M_K * SECONDS_H);
    let crossing = if air_c > 0. {
        tau_h * (-start_c / air_c).ln_1p()
    } else {
        f64::INFINITY
    };
    let end_c = if crossing <= hours {
        0.
    } else if air_c < start_c {
        start_c + (air_c - start_c) * -(-hours / tau_h).exp_m1()
    } else {
        air_c + (start_c - air_c) * (-hours / tau_h).exp()
    };
    Thermal {
        end_c: end_c.min(0.),
        warm_h: (hours - crossing).max(0.),
    }
}

impl Thermal {
    fn ratio(self, density: Depth) -> Depth {
        let r = settlement_ratio(density, 300., (1. - self.warm_h) as Depth);
        r * settlement_ratio(r * density, 500., self.warm_h as Depth)
    }
    fn mix(self, old: f64, fresh: f64, air_c: f64) -> f64 {
        if old + fresh == 0. {
            return 0.;
        }
        (old * self.end_c + fresh * air_c.min(0.)) / (old + fresh)
    }
}

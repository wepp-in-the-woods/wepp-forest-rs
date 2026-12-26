// Two fractions of the authoritative bulk stocks in equally cold,
// immediately drained parcels. No independent parcel water accumulator.
#[derive(Clone, Copy, Default, Debug)]
struct Partition {
    mass: f64,   // share of ice in the base
    volume: f64, // share of total depth in the base
}

struct Settlement {
    ratio: Depth,
    next: Partition,
}

impl Partition {
    fn settle(
        self,
        pack: Inventory,
        ice_c: f64,
        snowfall: Depth,
        snow_depth: Depth,
        burial: bool,
    ) -> Settlement {
        if pack.ice == 0. {
            // Incoming snow is entirely surface snow.
            return Settlement {
                ratio: 1.,
                next: Self::default(),
            };
        }
        let mass = WATER_KG_M3 * pack.ice as f64;
        let depth = pack.depth as f64;
        let lower = mass * self.mass;
        let upper = mass * (1. - self.mass);
        let db = depth * self.volume;
        let ds = depth * (1. - self.volume);
        let ratio = |m: f64, h: f64, above: f64| {
            if m == 0. {
                return 1.;
            }
            creep_ratio(m / h, G_M_S2 * (above + m / 2.), ice_c, 0., SECONDS_H)
        };
        let bottom = db / ratio(lower, db, upper);
        let r = ratio(upper, ds, 0.);
        let top = ds / r;
        let incoming = WATER_KG_M3 * snowfall as f64;
        // Experimental closure. Retain exp(-vertical log strain) of
        // the surface. Burial also displaces pre-existing surface snow
        // in proportion to the incoming share of surface SWE.
        let displacement = if burial && incoming > 0. {
            incoming / (upper + incoming)
        } else {
            0.
        };
        let fraction = (r - 1. + displacement) / r;
        // Move compacted volume with its mass. The subsequent proportional
        // shortening by melt leaves both fractions invariant.
        Settlement {
            ratio: (depth / (bottom + top)) as Depth,
            next: Self {
                mass: (lower + fraction * upper) / (mass + incoming),
                volume: (bottom + fraction * top) / (bottom + top + snow_depth as f64),
            },
        }
    }
}

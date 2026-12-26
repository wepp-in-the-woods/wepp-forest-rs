// Isolated Blackwood experiment. Depth and water-equivalent stocks in m.
// Ice density 917 kg/m³ and pore fraction from openWEPP 9a640496,
// hydrology/03_kernel_support_00_support_helpers.rs. See architecture.md.
#[derive(Clone, Copy, Default, Debug)]
struct Inventory {
    ice: Depth,
    liquid: Depth,
    depth: Depth,
}

#[derive(Clone, Copy, Debug)]
struct Exchange {
    pack: Inventory,
    released: Depth,
    rain_out: Depth,
    melted: Depth,
    capacity: Depth,
    cap_extra: Depth,
}

impl Inventory {
    fn advance(
        self,
        fresh_ice: Depth,
        fresh_depth: Depth,
        rain: Depth,
        potential: Depth,
        settlement: Depth,
        pore_fraction: Depth,
    ) -> Exchange {
        // Preserve MELT's opening-stock limit. New snowfall first becomes
        // available to melt on the next hour. Mix volumes before shortening.
        let melted = self.ice.min(potential.max(0.));
        let ice = (self.ice - melted) + fresh_ice;
        let depth = if ice > 0. {
            let volume = self.depth / settlement + fresh_depth;
            volume * (ice / (self.ice + fresh_ice))
        } else {
            0.
        };
        let pores = (depth - ice * (1000. / 917.)).max(0.);
        let pore_capacity = pores * pore_fraction;
        let bulk_limit = (depth * (MAX_SNOW_DENSITY / 1000.) - ice).max(0.);
        let capacity = pore_capacity.min(bulk_limit);
        let stored = self.liquid + melted;
        let available = stored + rain;
        let liquid = available.min(capacity);
        let released = available - liquid;
        // Attribute available space to existing liquid and melt before rain.
        let rain_out = rain.min(released);
        Exchange {
            pack: Inventory { ice, liquid, depth },
            released,
            rain_out,
            melted,
            capacity,
            cap_extra: available.min(pore_capacity) - liquid,
        }
    }
}

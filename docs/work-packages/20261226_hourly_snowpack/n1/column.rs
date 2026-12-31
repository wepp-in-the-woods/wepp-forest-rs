// Manual Col de Porte replay only. Each record advances one hour.
use std::io::{self, Read, Write};
#[cfg(standard)]
type Depth = f32;
#[cfg(not(standard))]
type Depth = f64;
#[path = "../../../../src/continuous/snowpack.rs"]
mod snowpack;
use snowpack::{Atmosphere, Column, Geometry, Hour};

fn main() -> io::Result<()> {
    let mut input = Vec::new();
    io::stdin().read_to_end(&mut input)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    let geometry = Geometry {
        fresh_kg_m3: 100.,
        compaction_rate_multiplier: 1.,
    };
    let mut pack = Column::initial(0.);
    let fluxes = std::env::args().nth(1).as_deref() == Some("fluxes");
    let stride = if fluxes { 10 } else { 7 };
    assert_eq!(input.len() % (stride * 8), 0);
    for record in input.chunks_exact(stride * 8) {
        let field = |i: usize| f64::from_le_bytes(record[i * 8..(i + 1) * 8].try_into().unwrap());
        if field(0) != 0. {
            pack = Column::initial(0.);
        }
        let atmosphere = if fluxes {
            Atmosphere::from_fluxes(field(5), field(6), field(7), field(8), field(9))
        } else {
            Atmosphere {
                at_freezing: field(5),
                loss_per_k: field(6),
            }
        };
        let r = pack.step(
            Hour {
                air_c: field(1),
                snow_m: field(2) as Depth,
                rain_m: field(3) as Depth,
                rain_heat_m: field(4),
                atmosphere,
            },
            geometry,
        );
        for v in [
            atmosphere.at_freezing,
            atmosphere.loss_per_k,
            pack.swe_m() as f64,
            pack.depth_m() as f64,
            pack.temperature_c(),
            r.water_m as f64,
            r.melt_m,
            r.refreeze_m,
            r.atmospheric_heat_m,
            r.exported_heat_m,
            r.unused_potential_m,
            r.cold_hours,
            r.rain_m as f64,
            pack.cold_content_m(),
        ] {
            out.write_all(&v.to_le_bytes())?;
        }
    }
    out.flush()
}

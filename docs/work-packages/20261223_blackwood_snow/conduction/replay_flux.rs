// Manual scratch diagnostic. Feed every treatment the same archived rows.
#![allow(dead_code)]
#[cfg(test)]
include!("checks.rs");
use std::fs::File;
use std::io::{BufReader, BufWriter, Read, Write};
use std::path::Path;
#[cfg(standard)]
type Depth = f32;
#[cfg(not(standard))]
type Depth = f64;
const MAX_SNOW_DENSITY: Depth = 522.;
const FRESH_VOLUME: Depth = 1000. / 100.; // S12 density, kg/m³
include!("../storage/store.rs");
include!("../enthalpy/phase.rs");
include!("../load/creep.rs");
include!("flux.rs");

#[derive(Clone, Copy, Default)]
struct Pack {
    stock: Inventory,
    temp: f64,
}

impl Pack {
    fn store(&mut self, snow: Depth, rain: Depth, settle: Depth, p: Phase) -> Exchange {
        let x = self
            .stock
            .update(p, snow, snow * FRESH_VOLUME, rain, settle, 0.);
        self.stock = x.pack;
        self.temp = p.temp;
        x
    }
    fn experiment(
        &mut self,
        snow: Depth,
        rain: Depth,
        met: Forcing,
        return_water: bool,
    ) -> [f64; 16] {
        let settle = loading(self.stock, self.temp);
        let mut f = surface(self.stock, self.temp, settle, snow, rain, met);
        if return_water {
            f = f.equilibrate();
        }
        let p = f.phase;
        let x = self.store(snow, rain, settle, p);
        [
            x.pack.ice as f64,
            x.pack.depth as f64,
            p.temp,
            x.released as f64,
            p.melt,
            p.freeze,
            p.excess,
            p.unused,
            f.contact,
            f.returned,
            f.g,
            f.ripe,
            f.skin,
            f.inner,
            p.cold_h,
            settle as f64,
        ]
    }
}

fn row<const N: usize>(r: &mut impl Read) -> [f64; N] {
    let mut b = [[0u8; 8]; N];
    r.read_exact(b.as_flattened_mut()).unwrap();
    b.map(f64::from_le_bytes)
}

fn main() {
    let dir = std::env::args().nth(1).unwrap();
    let dir = Path::new(&dir);
    let mut h = BufReader::new(File::open(dir.join("hours.bin")).unwrap());
    let mut t = BufReader::new(File::open(dir.join("temperature.bin")).unwrap());
    let mut out = BufWriter::new(File::create(dir.join("trial.bin")).unwrap());
    let n = h.get_ref().metadata().unwrap().len() / (8 * 16);
    let mut live = [Pack::default(); 2];
    let mut bulk = Pack::default();
    let gate = std::fs::read(dir.join("gate.bin")).unwrap();
    assert_eq!(gate.len() as u64 * 24, n);
    let mut old = BufWriter::new(File::create(dir.join("reference.bin")).unwrap());
    let mut stock: Depth = 0.;
    for step in 0..n {
        let a = row::<16>(&mut h);
        let b = row::<12>(&mut t);
        let (snow, rain) = (b[10] as Depth, a[3] as Depth);
        let met = Forcing {
            air: b[0],
            dry: b[3],
            slope: b[4],
            rain_heat: b[5],
        };
        assert_eq!(
            [bulk.stock.ice as f64, bulk.stock.depth as f64, bulk.temp],
            [a[4], a[6], b[1]]
        );
        // Archived positive-only melt rule, fixed clock. Sum the logged
        // terms in f64 then cast the potential to the stock precision.
        let demand = if gate[(step / 24) as usize] != 0 {
            (met.dry + met.rain_heat).max(0.) as Depth
        } else {
            0.
        };
        let melt = stock.min(demand);
        stock = (stock - melt) + snow;
        old.write_all(
            [stock as f64, melt as f64]
                .map(f64::to_le_bytes)
                .as_flattened(),
        )
        .unwrap();
        // The reset pair discards its update after this hour.
        let opening = bulk;
        let p = Phase::hour(a[4], a[3], b[10], b[1], met);
        let x = bulk.store(snow, rain, loading(opening.stock, b[1]), p);
        assert_eq!(
            [
                x.pack.ice as f64,
                x.pack.depth as f64,
                p.temp,
                x.released as f64,
                x.melted as f64,
                p.freeze
            ],
            [a[8], a[10], b[2], a[13], a[7], b[6]]
        );
        for j in 0..2 {
            let mut reset = opening;
            for pack in [&mut reset, &mut live[j]] {
                let values = pack.experiment(snow, rain, met, j == 1);
                out.write_all(values.map(f64::to_le_bytes).as_flattened())
                    .unwrap();
            }
        }
    }
    old.flush().unwrap();
    out.flush().unwrap();
}

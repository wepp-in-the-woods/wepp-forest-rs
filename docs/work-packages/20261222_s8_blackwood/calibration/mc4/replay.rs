use std::error::Error;
use std::fs::{File, read};
use std::io::{BufWriter, Write};
const DT: f32 = SECONDS as f32;
const SCALE: usize = 600 / SECONDS;
const N: usize = 144 * SCALE;
type Rates = [f32; N + 1];
#[derive(Default)]
struct Stats {
    samples: u64,
    capped: u64,
    negative: u64,
    short: u64,
    cells: u64,
}
struct Bytes {
    data: Vec<u8>,
    pos: usize,
}
impl Bytes {
    fn next<const L: usize>(&mut self) -> [u8; L] {
        self.pos += L;
        self.data[self.pos - L..self.pos].try_into().unwrap()
    }
    fn u(&mut self) -> usize {
        u32::from_le_bytes(self.next()) as usize
    }
    fn l(&mut self) -> u64 {
        u64::from_le_bytes(self.next())
    }
    fn f(&mut self) -> f32 {
        f32::from_le_bytes(self.next())
    }
    fn d(&mut self) -> f64 {
        f64::from_le_bytes(self.next())
    }
}
struct Channel {
    g: Geometry,
    r: Reach,
    parents: Vec<usize>,
    hills: [usize; 3],
    bytes: Bytes,
}
impl Channel {
    fn load(folder: &str, event: &str, index: usize, rough: f32) -> Self {
        let mut b = Bytes {
            data: read(format!("{folder}/{event}-{index}")).unwrap(),
            pos: 0,
        };
        let mut g = Geometry {
            width: b.f(),
            length: b.f(),
            slope: b.f(),
            rough: b.f(),
            focal: b.f(),
            critical_outlet: false,
        };
        if rough > 0. {
            g.rough = rough;
        }
        let parents = (0..b.u()).map(|_| b.u()).collect::<Vec<_>>();
        assert!(parents.iter().all(|&p| p < index));
        let hills = std::array::from_fn(|_| b.u());
        let mut r = Reach {
            prev_side: b.f(),
            prev_top: b.f(),
            prev_outlet: b.f(),
            prev_ref: b.f(),
            undershoot: b.d(),
            storage: b.d(),
            capped: b.u() != 0,
            ..Reach::default()
        };
        r.nodes = (0..b.u()).map(|_| b.f()).collect();
        r.reference.step = b.l() * SCALE as u64;
        r.reference.peaks = (0..b.u()).map(|_| (b.l() * SCALE as u64, b.f())).collect();
        Self {
            g,
            r,
            parents,
            hills,
            bytes: b,
        }
    }
}
fn main() {
    std::thread::Builder::new()
        .stack_size(64 << 20)
        .spawn(run)
        .unwrap()
        .join()
        .unwrap();
}
fn run() {
    let args: Vec<_> = std::env::args().collect();
    let (folder, event, outdir) = (&args[1], &args[2], &args[3]);
    let rough: f32 = args.get(4).map_or(0., |x| x.parse().unwrap());
    let exact = SCALE == 1 && rough == 0. && args.len() == 4;
    let mut channels: Vec<_> = (0..315)
        .map(|i| Channel::load(folder, event, i, rough))
        .collect();
    let mut days = BufWriter::new(File::create(format!("{outdir}/days.csv")).unwrap());
    let mut flow = BufWriter::new(File::create(format!("{outdir}/flow.csv")).unwrap());
    writeln!(days,"year,day,step,opening_m3,closing_m3,external_m3,requested_exchange_m3,limited_m3,volume_m3,residual_m3,peak_m3_s,peak_time_s,capped,negative_c3,short,cells,samples").unwrap();
    writeln!(
        flow,
        "year,day,end_s,external_m3_s,exchange_m3_s,outlet_m3_s"
    )
    .unwrap();
    while channels[0].bytes.pos < channels[0].bytes.data.len() {
        let opening: f64 = channels.iter().map(|c| c.r.storage).sum();
        let mut streams: Vec<Rates> = Vec::with_capacity(channels.len());
        let mut date = None;
        let mut stats = Stats::default();
        let mut external = [0f64; N];
        let mut change = [0f64; N];
        let mut clipped = 0.;
        for ch in &mut channels {
            let b = &mut ch.bytes;
            let key = (b.u(), b.u());
            assert_eq!(key, *date.get_or_insert(key));
            let mut src = Sources {
                upstream: [0.; N + 1],
                head: [0.; N + 1],
                side: [0.; N + 1],
                amounts: [0.; N],
            };
            for rates in [&mut src.head, &mut src.side] {
                for block in rates[1..].chunks_exact_mut(SCALE) {
                    block.fill(b.f());
                }
            }
            for &p in &ch.parents {
                for (u, v) in src.upstream.iter_mut().zip(&streams[p]) {
                    *u += *v;
                }
            }
            let mut exchange = [0f64; N];
            for block in exchange.chunks_exact_mut(SCALE) {
                block.fill(b.d() / SCALE as f64);
            }
            for t in 1..=N {
                let inherited = 0.5 * (f64::from(src.upstream[t - 1]) + f64::from(src.upstream[t]));
                src.amounts[t - 1] =
                    (inherited + f64::from(src.head[t]) + f64::from(src.side[t])) * f64::from(DT);
                external[t - 1] += f64::from(src.head[t]) + f64::from(src.side[t]);
                let v = &mut exchange[t - 1];
                change[t - 1] += *v / f64::from(DT);
                if -*v > src.amounts[t - 1] {
                    clipped += -*v - src.amounts[t - 1];
                    *v = -src.amounts[t - 1];
                }
            }
            for j in 0..144 {
                let expected = b.d();
                if exact {
                    assert_eq!(expected, src.amounts[j]);
                }
            }
            ch.r.stats = Stats::default();
            let (out, _, _) =
                ch.r.solve(&ch.g, src, &exchange, &mut Manning::default())
                    .unwrap();
            for j in 0..=144 {
                let expected = b.f();
                if exact {
                    assert_eq!(out[j], expected);
                }
            }
            let stock = b.d();
            if exact {
                assert_eq!(ch.r.storage, stock);
            }
            let a = &ch.r.stats;
            stats.samples += a.samples;
            stats.capped += a.capped;
            stats.negative += a.negative;
            stats.short += a.short;
            stats.cells += a.cells;
            streams.push(out);
        }
        let (year, day) = date.unwrap();
        let closing: f64 = channels.iter().map(|c| c.r.storage).sum();
        let out = streams.last().unwrap();
        let mut peak = 0f32;
        let mut peak_time = 0;
        let mut volume = 0.;
        for i in 0..=N {
            if out[i] > peak {
                peak = out[i];
                peak_time = i * SECONDS;
            }
            if i > 0 {
                volume += 0.5 * f64::from(DT) * (f64::from(out[i - 1]) + f64::from(out[i]));
                writeln!(
                    flow,
                    "{year},{day},{},{},{},{}",
                    i * SECONDS,
                    external[i - 1],
                    change[i - 1],
                    out[i]
                )
                .unwrap();
            }
        }
        let hills = external.iter().sum::<f64>() * f64::from(DT);
        let exchange = change.iter().sum::<f64>() * f64::from(DT);
        let residual = opening + hills + exchange + clipped - volume - closing;
        writeln!(days,"{year},{day},{SECONDS},{opening},{closing},{hills},{exchange},{clipped},{volume},{residual},{peak},{peak_time},{},{},{},{},{}",stats.capped,stats.negative,stats.short,stats.cells,stats.samples).unwrap();
    }
    assert!(channels.iter().all(|c| c.bytes.pos == c.bytes.data.len()));
}

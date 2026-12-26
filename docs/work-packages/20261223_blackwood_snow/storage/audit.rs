// Audit build only. The single-OFE worker owns this log.
use std::io::{BufWriter, Write};
thread_local! {
    static LEDGER: std::cell::RefCell<BufWriter<std::fs::File>> =
        std::cell::RefCell::new(BufWriter::new(std::fs::File::create_new("hours.bin").unwrap()));
}

fn audit(
    year: i32,
    j: i32,
    hour: usize,
    water: Depth,
    rain: Depth,
    b: Inventory,
    f: Exchange,
    pending: bool,
) {
    LEDGER.with_borrow_mut(|file| {
        for v in [
            (year * 1000 + j) as f64,
            hour as f64,
            water as f64,
            rain as f64,
            b.ice as f64,
            b.liquid as f64,
            b.depth as f64,
            f.melted as f64,
            f.pack.ice as f64,
            f.pack.liquid as f64,
            f.pack.depth as f64,
            f.capacity as f64,
            f.cap_extra as f64,
            f.released as f64,
            f.rain_out as f64,
            u8::from(pending) as f64,
        ] {
            file.write_all(&v.to_le_bytes()).unwrap();
        }
        if hour == 24 {
            file.flush().unwrap();
        }
    });
}

impl Snow {
    // Restore a fresh winter object every dispatched midnight, preserving
    // the pending precipitation tail. This is not a soil or basin restart.
    fn checkpoint(&mut self) {
        let a = self.pending;
        let snapshot = [
            self.ice as f64,
            self.liquid as f64,
            self.depth as f64,
            self.density as f64,
            self.age as f64,
            u8::from(self.active) as f64,
            self.previous_temp as f64,
            a.map_or(0., |v| v.remaining_hours as f64),
            a.map_or(0., |v| v.year as f64),
            a.map_or(0., |v| v.julian as f64),
            a.map_or(0., |v| v.start_slot as f64),
            a.map_or(0., |v| v.duration as f64),
            a.map_or(0., |v| v.depth_mm as f64),
            a.map_or(0., |v| u8::from(v.accepted) as f64),
        ]
        .map(f64::to_le_bytes);
        let z = std::hint::black_box(snapshot).map(f64::from_le_bytes);
        *self = Snow {
            ice: z[0] as Depth,
            liquid: z[1] as Depth,
            depth: z[2] as Depth,
            density: z[3] as Depth,
            age: z[4] as u32,
            active: z[5] > 0.,
            previous_temp: z[6] as f32,
            pending: (z[7] > 0.).then(|| Tail {
                remaining_hours: z[7] as usize,
                year: z[8] as i32,
                julian: z[9] as i32,
                start_slot: z[10] as usize,
                duration: z[11] as usize,
                depth_mm: z[12] as Depth,
                accepted: z[13] > 0.,
            }),
        };
    }
}

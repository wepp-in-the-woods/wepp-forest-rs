// Compiled against the scratch D6 sweep, before any Cedar work.
#[allow(dead_code)]
enum Flow {
    Down(usize, f64),
    Lateral(usize, f64),
}
mod d6;
mod infiltration;
mod ponding;
use d6::{Batch, Rates, sweep};
use ponding::{Plane, Ponding};

fn same(a: f64, b: f64) {
    assert!(
        (a - b).abs() <= 128. * f64::EPSILON * a.abs().max(b.abs()),
        "{a} != {b}"
    );
}
fn donor() -> Batch {
    let mut b = Batch::new(3, 200., None);
    b.dz[..3].copy_from_slice(&[0.1, 0.1, 0.2]);
    b.state[2] = 0.02;
    b.rates[2] = Rates {
        guard: 0.,
        limit: 0.1,
        kv: 0.1,
        kh: 0.3,
        vertical: 1.,
        horizontal: 1.,
    };
    b
}
fn main() {
    let depart = 4. * (1. - (-0.4f64).exp());
    for (label, area, intercept) in [
        ("shallow", 50., false),
        ("fraction", 37.5, false),
        ("cut", 37.5, true),
        ("rock", 0., false),
    ] {
        let mut next = Batch::default();
        if area > 0. {
            next = Batch::new(1, area, None);
            next.dz[0] = 0.1;
            next.rates[0].limit = 0.1;
            next.intercept = intercept;
        }
        let mut line = [donor(), next];
        sweep(&mut line);
        let [source, receiver] = line;
        let (side, deep) = (source.lateral() * 200., source.deep * 200.);
        same(side, depart * 0.75);
        same(deep, depart * 0.25);
        same(side + deep + source.state[2] * 200., 4.);
        same(receiver.diverted + receiver.state[0] * area, side);
        same(
            receiver.diverted,
            if area == 0. || intercept { side } else { 0. },
        );
        same(receiver.lateral(), 0.);
        println!(
            "{label},{side},{deep},{},{}",
            receiver.state[0] * area,
            receiver.diverted
        );
    }
    // The rock receives 10 mm net liquid on 50 m². Close at the toe or
    // deliver at hour close to a 100 m² receiver. A frozen cell has zero
    // pore room. Thaw opens 5 mm. Check moving water and local water separately.
    let pulse = depart * 0.75 + 0.01 * 50.;
    for (name, room) in [("frozen", 0.), ("thaw", 0.005), ("deep", 0.05)] {
        let mut cell = Ponding {
            mobile_m: pulse / 100.,
            ..Default::default()
        };
        let law = Plane {
            ks: 0.001,
            percolation: 0.,
            suction: 0.,
            depression: 0.,
            length: 10.,
            alpha: 1.,
        };
        let f = cell.step(law, 60., 0., true, room, infiltration::ponded_depth);
        same(f.entry * 100., pulse.min(room * 100.));
        same(f.reinfiltration, f.entry);
        same(f.entry * 100. + cell.mobile_m * 100., pulse);
        println!("{name},{pulse},{},{}", f.entry * 100., cell.mobile_m * 100.);
    }
}

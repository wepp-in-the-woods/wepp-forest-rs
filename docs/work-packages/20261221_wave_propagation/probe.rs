// Appended to the pinned wave module only in a scratch binary.
use std::f64::consts::TAU;

#[derive(Clone, Copy)]
struct Base {
    plane: Plane,
    area: f64,
    depth: f64,
    speed: f64,
}

// Weights of the linear transfer across j cells. The successive ratio
// decreases after the mode, so a geometric sum bounds the remaining tail.
fn delay(j: usize, c: f64) -> Vec<f64> {
    let mut p = c.powi(j as i32);
    assert!(p > 0.);
    let mut weights = vec![p];
    for k in j.. {
        let ratio = (1. - c) * k as f64 / (k + 1 - j) as f64;
        if ratio < 1. && p * ratio / (1. - ratio) < f64::EPSILON {
            break;
        }
        p *= ratio;
        weights.push(p);
    }
    weights
}

fn probe(base: Base, n: usize, c: f64, mode: usize, bits: i32, driven: bool) {
    let theta = TAU * mode as f64 / n as f64;
    let dx = f64::from(base.plane.length) / n as f64;
    let dt = c * dx / base.speed;
    let eps = 2_f64.powi(-bits);
    let sinc = (theta / 2.).sin() / (theta / 2.);
    let steps = if driven {
        n + delay(n, c).len() - 1
    } else {
        (0.75 * n as f64 / c) as usize
    };
    let mut signals = vec![[[0.; 20]; 4]; if driven { 1 } else { 3 }];
    let mut worst = 0_f64;
    for channel in 0..4 {
        let signed = if channel % 2 == 0 { eps } else { -eps };
        let signal = |angle: f64| {
            if channel < 2 {
                angle.cos()
            } else {
                angle.sin()
            }
        };
        let mut wave = Wave::new(n);
        for (i, cell) in wave.cells.iter_mut().enumerate() {
            let value = if driven {
                0.
            } else {
                signed * sinc * signal(theta * (i as f64 + 0.5))
            };
            cell.mobile_m = base.depth * (1. + value);
            cell.ponded = true;
        }
        let mut work = Workspace::new(vec![0.; n]);
        let initial = wave.mean().mobile_m * base.area;
        let mut supplied = 0.;
        let mut lost = 0.;
        let mut snap = 0;
        for step in 1..=steps {
            let flux = wave.advance_observed(
                base.plane,
                dt,
                0.,
                true,
                &mut work,
                |_, _, s, strips, _, _| {
                    assert_eq!(dt, s);
                    assert!(strips.iter().all(|w| w.out > 0. && w.out < w.mobile));
                },
            );
            assert_eq!(flux.entry, 0.);
            assert_eq!(flux.excess, 0.);
            let outlet = flux.runoff * base.area;
            let input = if driven {
                // Sample a prescribed oscillation in discharge at step opening.
                // The first-order derivative dq/dh is speed.
                let q = f64::from(base.plane.alpha) * base.depth.powf(1.5)
                    + base.speed * base.depth * signed * signal(c * theta * (step - 1) as f64);
                q * dt * (base.area / f64::from(base.plane.length))
            } else {
                outlet
            };
            wave.accept(input, base.area);
            supplied += input;
            lost += outlet;
            let stored = wave.mean().mobile_m * base.area;
            let (a, b) = if driven {
                (initial + supplied, stored + lost)
            } else {
                (initial, stored)
            };
            worst = worst.max((a - b).abs() / a.max(b));
            if step == steps || (!driven && (step == steps / 5 || step == steps / 2)) {
                for (j, v) in signals[snap][channel].iter_mut().enumerate() {
                    *v = wave.cells[(j + 1) * (n / 20) - 1].mobile_m;
                }
                snap += 1;
            }
        }
        assert_eq!(snap, signals.len());
    }
    assert!(worst <= 1e-7);
    let name = if driven { "driven" } else { "periodic" };
    for (snap, a) in signals.iter().enumerate() {
        let step = if driven {
            steps
        } else {
            [steps / 5, steps / 2, steps][snap]
        };
        let scale = 2. * eps * base.depth * if driven { 1. } else { sinc };
        for j in 0..20 {
            let real = (a[0][j] - a[1][j]) / scale;
            let imag = (a[2][j] - a[3][j]) / scale;
            println!(
                "{name},{n},{c},{mode},{eps},{step},{dt},{},{real:e},{imag:e},{worst:e}",
                j + 1
            );
        }
    }
}

pub fn experiment() {
    let args: Vec<f64> = std::env::args()
        .skip(1)
        .map(|v| v.parse().unwrap())
        .collect();
    let [length, area, alpha, volume, slot] = args[..5].try_into().unwrap();
    let plane = Plane {
        length: length as f32,
        alpha: alpha as f32,
        ks: 0.,
        suction: 0.,
        depression: 0.,
        percolation: 0.,
    };
    let depth = (volume / (slot / 8.) / (area / length) / alpha).powf(2. / 3.);
    let base = Base {
        plane,
        area,
        depth,
        speed: 1.5 * alpha * depth.sqrt(),
    };
    println!("test,n,c,mode,eps,step,dt_s,station,real,imag,water_error");
    for n in [20, 40, 80, 160, 320, 640] {
        for c in [0.375, 0.75] {
            for mode in [1, 2, 4] {
                for bits in [6, 8, 10, 12] {
                    for driven in [false, true] {
                        probe(base, n, c, mode, bits, driven);
                    }
                }
            }
        }
    }
    dry(base, volume, slot, &args[5..]);
}
include!("dry.rs");

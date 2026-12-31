// Finite volume maximum principle under a spatially uniform source.
// Depths mm. 1 m cells, speed 1 m/h, span 100 mm, no basal loss.
include!("face.rs");
include!("../d4/loss.rs");
fn trial(dt: f64, method: u32, rain: f64, contrast: f64, deficit: f64) {
    // Upstream equilibrium of the discrete uniform ramp. This is the mean
    // face discharge needed to increase every stock by rain*dt under D4.
    let input = contrast - deficit;
    let mut q = 0.;
    // Match the equilibrium plateau on both sides of mobile activation.
    for _ in 0..f64::MANTISSA_DIGITS {
        q = losses(input, rain + q / dt, dt, 0., 1., 0., 100.).1;
    }
    assert_eq!(q, losses(input, rain + q / dt, dt, 0., 1., 0., 100.).1);
    let mut base = q;
    let mut previous = input + rain * dt;
    let mut balance = 0.;
    let mut largest = 0f64;
    let mut rise = 0f64;
    let mut small = 0f64;
    let profile = [contrast, contrast, contrast, contrast / 4., 0., 0., 0.].map(|u| u - deficit);
    for (i, &x) in profile.iter().enumerate() {
        let left = if i == 0 { x } else { profile[i - 1] };
        let right = if i + 1 == profile.len() {
            x
        } else {
            profile[i + 1]
        };
        let p = if method == 2 { rain * dt / 2. } else { 0. };
        let k = if method == 0 {
            1.
        } else {
            face(left + p, x + p, right + p, 100., 1.)
        };
        let incoming = rain + q / dt;
        let next = losses(x, incoming, dt, 0., k, 0., 100.).1;
        let end = x + incoming * dt - next;
        balance += x + rain * dt - end;
        largest = largest.max(end - input - rain * dt);
        small = small.max(-deficit + rain * dt - end);
        rise = rise.max(end - previous);
        if dt == 0.125 && rain == 8. && contrast == 0.01 {
            eprintln!("{method},{deficit},{i},{x},{q},{k},{next},{end}");
        }
        previous = end;
        q = next;
    }
    base += balance - q;
    assert!(base.abs() < 128. * f64::EPSILON * (contrast + rain * dt));
    let bound = 128. * f64::EPSILON * (contrast + rain * dt);
    let fail = largest.max(small).max(rise) > bound;
    if method == 0 || rain == 0. {
        assert!(!fail);
    }
    println!("{method},{deficit},{dt},{rain},{contrast},{largest},{small},{rise},{base},{fail}");
}
fn main() {
    println!("limited,deficit,dt,input,contrast,overshoot,undershoot,rise,error,failed");
    eprintln!("limited,deficit,i,open,arriving,k,out,close");
    for steps in [4, 8, 16, 32, 60, 120] {
        for rain in [0., 8.] {
            for contrast in [1., 0.01, 0.0001, 0.000001] {
                for method in 0..3 {
                    let dt = 1. / steps as f64;
                    trial(dt, method, rain, contrast, 0.);
                    if rain > 0. {
                        trial(dt, method, rain, contrast, rain * dt / 2.);
                    }
                }
            }
        }
    }
}

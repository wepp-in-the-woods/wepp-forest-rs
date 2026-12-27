// Exercise the scratch replay and D5 overlap together.
include!("replay.rs");
include!("../d5/link.rs");
fn integrate(input: &[Frames], method: u32) -> Vec<Output> {
    let mut result = vec![[[0.; Z]; 7]; input.len()];
    unsafe {
        replay(
            input.as_ptr(),
            result.as_mut_ptr(),
            input.len(),
            1,
            8,
            1,
            method,
        )
    };
    result
}
fn main() {
    let mut blank = [[0.; Z]; 12];
    blank[2] = [0.1; Z];
    blank[11] = blank[2];
    let mut data = [blank; 3];
    for (i, f) in data.iter_mut().enumerate() {
        f[0][2] = 0.01 * (i + 1) as f64;
        f[4][2] = 1.;
        f[6][2] = 0.1;
        f[3][2] = 1.;
        f[5][2] = 0.1;
    }
    let trial = integrate(&data, 1);
    assert_ne!(trial, integrate(&data, 0));
    assert_eq!(trial, integrate(&data, 1));
    for (j, o) in trial.iter().enumerate() {
        let incoming = if j == 0 { 0. } else { trial[j - 1][1][2] };
        let available = data[j][0][2] + incoming;
        assert!((available - o[0][2] - o[1][2] - o[2][2]).abs() < 32. * f64::EPSILON * available);
        assert!((o[2][2] - o[0][3]).abs() < 8. * f64::EPSILON * o[2][2]);
    }
    // A change in contact property turns the only full stencil off.
    let mut change = data;
    change[2][4][2] = 0.;
    change[2][6][2] = 0.;
    let output = integrate(&change, 1);
    assert_eq!(output, integrate(&change, 0));
    assert_eq!(output[2][1][2], 0.);
    // At full capacity allow simultaneous vertical throughflow.
    let mut full = blank;
    full[0][2] = 0.05;
    full[0][3] = 0.1;
    full[3][2] = 1.;
    full[5][2] = 0.1;
    full[3][3] = 0.01;
    full[5][3] = 0.001;
    let thru = integrate(&[full], 1);
    assert!((thru[0][2][2] - 0.001).abs() < 32. * f64::EPSILON * 0.1);
    assert_eq!(thru[0][0][3], 0.1);
    full[3][3] = 0.;
    assert_eq!(integrate(&[full], 1)[0][2][2], 0.);
    // Frozen contact, no available pores. Nothing remains below the
    // return clock, even when the incoming volume has no surface supply.
    let mut blocked = data;
    blocked[2] = blank;
    blocked[2][2].fill(0.);
    let ice = integrate(&blocked, 1);
    assert_eq!(ice[2][0], [0.; Z]);
    assert!((ice[2][4][0] - ice[1][1][2]).abs() < 8. * f64::EPSILON * ice[1][1][2]);
    // A depth-varying receipt flattens the reconstruction at the interface.
    // Use the last donor with the actual integrated outgoing volume.
    let mut volumes = [0.; 10];
    volumes[2] = trial[2][1][2] * 200.;
    let from = [0.1, 0.1, 0.2, 0., 0., 0., 0., 0., 0., 0.];
    let to = [0.1, 0.1, 0.13, 0.07, 0., 0., 0., 0., 0., 0.];
    println!("receiver_m2,donor_m3,upper_m,lower_m,closure_m3,return_m,through_m");
    for area in [20., 100., 640.] {
        let add = credit(volumes, &overlap(from, to), area);
        let error = add.iter().sum::<f64>() * area - volumes[2];
        assert!(error.abs() < 8. * f64::EPSILON * volumes[2]);
        assert!((add[2] * area / volumes[2] - 0.65).abs() < 8. * f64::EPSILON);
        println!(
            "{area},{},{},{},{error},{},{}",
            volumes[2], add[2], add[3], ice[2][4][0], thru[0][2][2]
        );
    }
}

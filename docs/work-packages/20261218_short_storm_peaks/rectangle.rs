// Append to channel.rs in a disposable build. Supply a 120 s unit pulse at
// the head of a cold reach. No lateral flux, channel loss or tributary.
pub fn rectangle() {
    let g = Geometry {
        width: 0.7,
        length: 894.,
        slope: 0.03,
        rough: 0.04,
        focal: 0.7 * 19.99 / 8.,
        critical_outlet: false,
    };
    let mut input = Sources {
        head: [0.; N + 1],
        side: [0.; N + 1],
        upstream: [0.; N + 1],
        amounts: [0.; N],
    };
    for i in 0..N {
        let elapsed = (i as f32 * DT - 600.).clamp(0., 120.);
        let next = ((i + 1) as f32 * DT - 600.).clamp(0., 120.);
        let amount = next - elapsed;
        input.head[i + 1] = amount / DT;
        input.amounts[i] = f64::from(amount);
    }
    let mut reach = Reach::default();
    let (out, volume, _) = reach
        .solve(&g, input, &[0.; N], &mut Manning::default())
        .unwrap();
    let peak = out.iter().copied().fold(0., f32::max);
    let centroid = out
        .iter()
        .enumerate()
        .map(|(i, &v)| i as f64 * f64::from(v))
        .sum::<f64>()
        * f64::from(DT).powi(2)
        / f64::from(volume);
    println!(
        "{DT},{peak},{},{volume},{centroid},{}",
        peak_time(&out, peak),
        reach.storage
    );
}

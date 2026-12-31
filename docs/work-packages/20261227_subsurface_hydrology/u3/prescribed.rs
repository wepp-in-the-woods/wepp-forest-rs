// A single, uncapped layer with no surface, upstream, ET or feedback.
// Constant hourly input, independent closed form over the *whole* hour.
pub(crate) fn prescribed() {
    let mut layer = Batch {
        n: 1,
        area: 20.,
        ..Default::default()
    };
    let (kv, kh) = (1. / 24., 0.2);
    let k: f64 = kv + kh;
    layer.rates[0] = [0., 1., kv, kh, 1., 1.];
    layer.dz[0] = 1.;
    let mut stored = 0.02;
    layer.state[0] = stored;
    let (mut lateral, mut basal, mut worst) = (0., 0., 0_f64);
    for h in 0..24 {
        let input = match h {
            0 => 0.01,
            9..=12 => 0.003,
            23 => 0.02,
            _ => 0.,
        };
        layer.source[0] = input;
        sweep(&mut [&mut layer], 8, true, true);
        let close = stored * (-k).exp() - input * (-k).exp_m1() / k;
        let loss = stored + input - close;
        lateral += loss * kh / k;
        basal += loss * kv / k;
        stored = close;
        for diff in [
            layer.state[0] - stored,
            layer.total[0] - lateral,
            layer.deep - basal,
        ] {
            worst = worst.max(diff.abs());
        }
        assert!(worst <= f64::EPSILON * ((h + 1) * 8) as f64 * (stored + lateral + basal));
    }
    eprintln!("soil,24,{stored},{lateral},{basal},{worst}");
}

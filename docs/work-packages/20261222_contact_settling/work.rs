// Compiled only in the archived W06 diagnostics.
#[derive(Default)]
struct Counts {
    bins: [[usize; 14]; 3],
    prior: Vec<Option<[u64; 3]>>,
}
thread_local! {static WORK:std::cell::RefCell<Counts>=std::cell::RefCell::default();}
fn observe(
    physics: &Physics,
    step: &Step,
    widths: (f64, f64),
    source: Source,
    incoming: bool,
    loads: &[Load],
) {
    let phase = if step.rain_rate > 0. {
        0
    } else if incoming {
        1
    } else {
        2
    };
    let area = physics.area / loads.len() as f64;
    WORK.with_borrow_mut(|work| {
        let Counts { bins, prior } = work;
        prior.resize(loads.len(), None);
        let b = &mut bins[phase];
        b[0] += 1;
        let mut previous = None;
        let mut run = 0;
        let mut keys = Vec::with_capacity(loads.len());
        for (i, (stock, strip)) in loads.iter().zip(step.strips).enumerate() {
            b[1] += 1;
            let n = stock.0.len();
            b[2] += n;
            b[3] += usize::from(n > 0);
            b[4] += usize::from(n > 1);
            b[5] = b[5].max(n);
            if strip.out == 0. && n == 0 {
                b[6] += 1;
                b[7] += usize::from(run == 0);
                run += 1;
                b[8] = b[8].max(run);
            } else {
                run = 0;
            }
            let key = if strip.out > 0. {
                b[9] += 1;
                let q = strip.out * area / step.dt;
                let width = if i == 0 && source.0 > 1 && widths.1 > 0. {
                    widths.1
                } else {
                    widths.0
                };
                let key = [
                    (q / physics.width * physics.spacing).to_bits(),
                    physics.slopes[i].to_bits(),
                    width.to_bits(),
                ];
                b[10] += usize::from(previous == Some(key));
                b[11] += usize::from(prior[i] == Some(key));
                if keys.contains(&key) {
                    b[12] += 1;
                } else {
                    keys.push(key);
                }
                Some(key)
            } else {
                None
            };
            prior[i] = key;
            previous = key;
            b[13] += usize::from(strip.out == 0. && n > 0);
        }
    });
}
fn flush_counts(source: Source, h: usize) {
    WORK.with_borrow_mut(|work| {
        for (phase, b) in work.bins.iter().enumerate() {
            if b[0] != 0 {
                eprintln!(
                    "CONTACT {} {} {} {} {:?}",
                    source.0,
                    source.1,
                    h + 1,
                    phase,
                    b
                );
            }
        }
        *work = Counts::default();
    });
}

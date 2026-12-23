// W06 full-deck observation. Reset on OFE-day entry. Keep missing
// previous samples separate from observed zero-to-positive transitions.
#[derive(Default, Clone, Copy)]
struct Group {
    visits: usize,
    stock: usize,
    events: usize,
    mass: f64,
    det: f64,
    with_cap: f64,
    max: f64,
    start: f64,
    q: f64,
    i: usize,
    dt: f64,
}
#[derive(Default)]
struct Ledger {
    last: Vec<Option<(f64, bool)>>,
    index: usize,
    step: (f64, f64),
    groups: [Group; 8],
}
thread_local! {static LEDGER:std::cell::RefCell<Ledger>=std::cell::RefCell::default();}
fn record(water: Strip, q: f64, opening: f64, cap: f64, bed: f64, det: f64, dt: f64) {
    LEDGER.with_borrow_mut(|s| {
        let i = s.index;
        let (start, end) = s.step;
        let mode = if water.out == 0. {
            if water.mobile == 0. {
                if water.loss == 0 { 0 } else { 4 + water.loss }
            } else {
                1
            }
        } else if let Some((t, wet)) = s.last[i]
            && t == start
        {
            if wet { 4 } else { 3 }
        } else {
            2
        };
        s.last[i] = Some((end, water.out > 0.));
        let g = &mut s.groups[mode];
        g.visits += 1;
        g.stock += usize::from(opening > 0.);
        g.events += usize::from(bed > 0.);
        g.mass += bed;
        g.det += det;
        if cap > 0. {
            g.with_cap += bed;
        }
        if bed > g.max {
            g.max = bed;
            g.start = start;
            g.q = q;
            g.i = i + 1;
            g.dt = dt;
        }
    })
}
fn emit(source: Source) {
    LEDGER.with_borrow(|s| {
        for (mode, g) in s.groups.iter().enumerate() {
            if g.visits > 0 {
                eprintln!(
                    "VISIT {} {} {mode} {} {} {} {} {} {} {} {} {} {} {}",
                    source.0,
                    source.1,
                    g.visits,
                    g.stock,
                    g.events,
                    g.mass,
                    g.det,
                    g.with_cap,
                    g.max,
                    g.start,
                    g.q,
                    g.i,
                    g.dt
                );
            }
        }
    });
}

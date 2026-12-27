// One station per soil column. Only the hourly barrier exposes the whole line.
#[derive(Default)]
pub(super) struct Batch {
    n: usize,
    area: f64,
    dz: Bin,
    source: Bin,
    state: Bin,
    rates: [[f64; 6]; 10],
    carry: Bin,
    total: Bin,
    deep: f64,
    pub(super) incoming: f64,
    smooth: [bool; 10],
    map: [Bin; 10],
}

impl Column {
    pub(super) fn submit(&mut self, input: Depth, area: f64) -> Batch {
        assert!(input >= 0. && area > 0.);
        // D5c geometry and layer laws inserted here.
        Batch { n, area, dz, source, state, rates, ..Batch::default() }
    }
    pub(super) fn settle(&mut self, b: &Batch) -> Depth {
        for (i,l) in self.layers.iter_mut().enumerate() {
            l.st=b.state[i];
            self.early[i]=b.total[i];
        }
        b.deep
    }
}

pub(super) fn sweep(line: &mut [&mut Batch], steps: usize, integrated: bool) -> f64 {
    let dt = 1. / steps as f64;
    let mut courant = 0_f64;
    let count = line.len();
    for x in 0..count {
        let (left, rest) = line.split_at_mut(x);
        let (c,right) = rest.split_first_mut().unwrap();
        if x > 0 {
            c.map = overlap(left[x-1].dz, c.dz);
        }
        for i in 0..c.n {
            courant = courant.max(c.rates[i][3] * dt);
            let same = |b: &Batch| b.dz == c.dz && b.area == c.area && b.rates[i] == c.rates[i];
            c.smooth[i] = integrated && x > 0 && x+1 < count && same(left[x-1]) && same(right[0]);
        }
    }
    assert!(!integrated || courant <= 0.5, "kh dt={courant}");
    for _ in 0..steps {
        let mut upstream = [0.;10];
        let mut volume = [0.;10];
        for x in 0..count {
            // Save the unmodified left value before advancing this column.
            // The right column has yet to advance. Inflow alone is causal.
            let (c,right) = line[x..].split_first_mut().unwrap();
            let opening = c.state;
            let mut supply = c.source;
            if x > 0 {
                let add = credit(volume, &c.map, c.area);
                for i in 0..c.n {
                    supply[i] += add[i] / dt;
                    c.incoming += add[i] * c.area;
                }
            }
            let mut allowed = f64::INFINITY;
            let mut caps = [0.;10];
            for i in (0..c.n).rev() {
                let [guard, limit, kv, kh, v, h] = c.rates[i];
                let w = (opening[i] - guard).max(0.);
                caps[i] = v.min(allowed);
                allowed = ((limit - opening[i])/dt + (kv*w).min(caps[i]) + (kh*w).min(h)
                    - supply[i]).max(0.);
            }
            let mut down = 0.;
            volume = [0.;10];
            for i in 0..c.n {
                let [guard, limit, kv, kh, _, h] = c.rates[i];
                let recharge = supply[i] + down/dt;
                let w = opening[i]-guard;
                let (q,r) = if c.smooth[i] {
                    let stencil = [upstream[i]-guard,w,right[0].state[i]-guard];
                    BinLaw{dt,kv,kh,vertical:caps[i],horizontal:h}
                        .integrated(stencil,recharge,limit-opening[i])
                } else {
                    losses(w,recharge,dt,kv,kh,caps[i],h)
                };
                let down_in = down;
                let before = opening[i] + supply[i]*dt + down;
                let side = r.min(before);
                down = q.min(before-side);
                let change = (supply[i]*dt + down_in-side-down) - c.carry[i];
                let next = opening[i]+change;
                c.carry[i] = (next-opening[i])-change;
                assert!(next >= 0. && side >= 0. && down >= 0.);
                c.state[i] = next;
                c.total[i] += side;
                volume[i] = side * c.area;
            }
            c.deep += down;
            upstream = opening;
        }
    }
    courant
}

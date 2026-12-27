impl Column {
    pub(super) fn widths(&self) -> Bin {
        let mut dz = [0.; 10];
        for (x, l) in dz.iter_mut().zip(&self.layers) {
            *x = l.dz as f64;
        }
        dz
    }
    pub(super) fn cascade(
        &mut self,
        input: Depth,
        area: f64,
        from: Bin,
        inflow: &[Bin],
        out: &mut [Bin],
    ) -> Result<Depth, String> {
        if input < 0. {
            self.withdraw_hourly(-f64::from(input))?;
        }
        let dt = 1. / out.len() as f64;
        let dz = self.widths();
        let map = overlap(from, dz);
        let n = self.layers.len();
        let mut state = [0.; 10];
        let mut source = [0.; 10];
        source[0] = f64::from(input.max(0.)) * dz[0] / (dz[0] + dz[1]);
        source[1] = f64::from(input.max(0.)) - source[0];
        let mut rates = [[0.; 6]; 10];
        for (i, l) in self.layers.iter().enumerate() {
            let ice = f64::from(l.ice);
            let guard = (f64::from(l.fc) - ice).max(0.);
            let room = (f64::from(l.ul) - ice).max(0.);
            let span = f64::from(l.ul) - f64::from(l.fc);
            let ka = f64::from(l.frost_k);
            let scale = if l.ks > 0. { ka / f64::from(l.ks) } else { 0. };
            let side = f64::from(l.lateral_k) * scale * dz[i] * f64::from(self.geom);
            let (v, kv) = if i + 1 < n {
                let kb = f64::from(self.layers[i + 1].frost_k);
                let k = if ka > 0. && kb > 0. {
                    3600. * (dz[i] + dz[i + 1]) / (dz[i] / ka + dz[i + 1] / kb)
                } else {
                    0.
                };
                (k, k / span)
            } else {
                (
                    3600. * f64::from(self.bottom.conductivity(l, true)),
                    1. / 24.,
                )
            };
            state[i] = f64::from(l.st);
            rates[i] = [guard, room, kv, side / span, v, side];
        }
        let mut carry = [0.; 10];
        let mut deep = 0.;
        let mut total = [0.; 10];
        for (j, bin) in out.iter_mut().enumerate() {
            let mut supply = source;
            if !inflow.is_empty() {
                let add = credit(inflow[j], &map, area);
                for i in 0..n {
                    supply[i] += add[i] / dt;
                }
            }
            let mut caps = [0.; 10];
            let mut allowed = f64::INFINITY;
            for i in (0..n).rev() {
                let [guard, limit, kv, kh, v, h] = rates[i];
                let w = (state[i] - guard).max(0.);
                caps[i] = v.min(allowed);
                allowed = ((limit - state[i]) / dt + (kv * w).min(caps[i]) + (kh * w).min(h)
                    - supply[i])
                    .max(0.);
            }
            let mut down = 0.;
            for i in 0..n {
                let [guard, _, kv, kh, _, h] = rates[i];
                let recharge = supply[i] + down / dt;
                let (q, r) = losses(state[i] - guard, recharge, dt, kv, kh, caps[i], h);
                let down_in = down;
                let before = state[i] + supply[i] * dt + down;
                let side = r.min(before);
                down = q.min(before - side);
                // Kahan sum the net increment rather than repeatedly adding
                // tiny credits and debits to the entire liquid stock.
                let change = (supply[i] * dt + down_in - side - down) - carry[i];
                let next = state[i] + change;
                carry[i] = (next - state[i]) - change;
                state[i] = next.max(0.);
                total[i] += side;
                bin[i] = side * area;
            }
            deep += down;
        }
        for (i, l) in self.layers.iter_mut().enumerate() {
            l.st = state[i] as Depth;
            self.early[i] = total[i] as Depth;
        }
        Ok(deep as Depth)
    }
}

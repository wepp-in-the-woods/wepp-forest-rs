// Scratch only. Inputs, outputs and cell inventories in m³.
// Geometry, Manning, Reference and McGrid come from the pinned Rust source.
#[derive(Default)]
struct VolumeReach {
    reference: Reference,
    qref: f32,
    cells: Vec<f64>,
}

impl VolumeReach {
    // Preserve inventory over each overlap when the number of cells changes.
    fn resize(&mut self, n: usize) {
        let m = self.cells.len();
        if m == n {
            return;
        }
        let mut new = vec![0.; n];
        for (i, &water) in self.cells.iter().enumerate() {
            let mut left = i * n;
            let end = left + n;
            while left < end {
                let j = left / m;
                let right = end.min((j + 1) * m);
                new[j] += water * ((right - left) as f64 / n as f64);
                left = right;
            }
        }
        self.cells = new;
    }

    fn route(&mut self, g: &Geometry, head: &mut [f64], side: &[f64]) {
        let mut manning = Manning::default();
        let mut grid = McGrid::new(g, self.qref, &mut manning, false);
        let dt = f64::from(DT);
        let mut empty = self.cells.iter().all(|&v| v == 0.);
        for (flow, &lateral) in head.iter_mut().zip(side) {
            let inlet = ((*flow + lateral * 0.5) / dt) as f32;
            let q = self.reference.next(inlet, self.qref, empty);
            if empty && *flow == 0. && lateral == 0. {
                self.qref = q;
                continue;
            }
            if q != self.qref {
                grid = McGrid::new(g, q, &mut manning, false);
                self.qref = q;
            }
            self.resize(grid.n);
            let k = f64::from(grid.tk);
            // Trapezoidal MC4 weights expressed as closing inventory.
            // Require nonnegative weights on incoming and stored water.
            let a = (k * f64::from(grid.cx) + dt / 2.).clamp(0., k.min(dt));
            let b = k - a;
            let retain = b / (dt + b);
            let through = (dt - a) / (dt + b);
            let half = lateral / (2 * grid.n) as f64;
            empty = true;
            for stock in &mut self.cells {
                let incoming = *flow + half;
                let held = *stock * retain + incoming * (1. - through);
                // Compute the small outgoing amount directly even in slow cells.
                *flow = *stock * (1. - retain) + incoming * through + half;
                *stock = held;
                empty &= held == 0.;
            }
        }
    }
}

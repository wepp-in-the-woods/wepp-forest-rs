// Scratch only. Equal lengths preserve width, source slope and material.
// Each profile stores liquid in m. The parent exposes the area mean.
#[derive(Default)]
struct Volume {
    state: Bin,
    opening: Bin,
}

impl Column {
    // Frost, evaporation and uptake operate on the source OFE. Share
    // additions evenly and draw losses in proportion to local liquid.
    fn reconcile(&mut self) {
        let n = self.volumes.len() as f64;
        for (i, l) in self.layers.iter().enumerate() {
            let target = l.st;
            let old = self.mean[i];
            if target == old {
                continue;
            }
            assert!(target >= 0.);
            for cell in &mut self.volumes {
                if target < old {
                    cell.state[i] *= target / old;
                } else {
                    cell.state[i] += target - old;
                }
            }
            self.mean[i] = self.volumes.iter().map(|c| c.state[i]).sum::<f64>() / n;
        }
    }

    pub(super) fn split_submit(
        &mut self,
        input: f64,
        area: f64,
        line: &mut Vec<Batch>,
        count: usize,
    ) {
        let n = count as f64;
        let mut model = self.submit(input, area / n);
        if count == 1 {
            line.clear();
            line.push(model);
            return;
        }
        if self.volumes.is_empty() {
            self.mean = model.state;
            self.volumes.resize_with(count, Volume::default);
            for cell in &mut self.volumes {
                cell.state = model.state;
            }
        }
        self.reconcile();
        // The lateral factor is inversely proportional to travel length.
        for rate in &mut model.rates[..model.n] {
            rate[3] *= n;
            rate[5] *= n;
        }
        line.clear();
        for cell in &mut self.volumes {
            cell.opening = cell.state;
            model.state = cell.state;
            line.push(model.clone());
        }
    }

    pub(super) fn split_settle(&mut self, line: &[Batch]) -> f64 {
        if line.len() == 1 {
            return self.settle(&line[0]);
        }
        let n = line.len() as f64;
        let mut deep = 0.;
        self.mean.fill(0.);
        for (cell, b) in self.volumes.iter_mut().zip(line) {
            cell.state = b.state;
            deep += b.deep;
            for i in 0..b.n {
                self.mean[i] += b.state[i] / n;
                self.down[i] += b.down[i] / n;
                self.potential[i] += b.demand[i] / n;
            }
        }
        // Internal transfers cancel. Only the last cell supplies the
        // next OFE. Its depth is converted to the source area here.
        for (i, layer) in self.layers.iter_mut().enumerate() {
            layer.st = self.mean[i];
            self.early[i] = line.last().unwrap().total[i] / n;
            self.incoming[i] = line[0].received[i] / n;
        }
        deep / n
    }

    pub fn drain_link(
        &mut self,
        draws: &mut Bin,
        fin: f64,
        slope: f32,
        length: f32,
        pipe: Option<&super::tile::Pipe>,
    ) -> (f64, f64, f64) {
        if self.volumes.is_empty() {
            return self.drain_one(draws, fin, slope, length, pipe);
        }
        // The final hour includes OFE evaporation before excess returns.
        self.reconcile();
        let n = self.volumes.len() as f64;
        self.mean.fill(0.);
        let mut surface = 0.;
        let mut rise = [0.; 10];
        for x in 0..self.volumes.len() {
            self.opening = self.volumes[x].opening;
            for (i, layer) in self.layers.iter_mut().enumerate() {
                layer.st = self.volumes[x].state[i];
            }
            self.rise.fill(0.);
            self.redistribute_excess(fin);
            surface += self.top_return();
            for (i, layer) in self.layers.iter().enumerate() {
                self.volumes[x].state[i] = layer.st;
                self.mean[i] += layer.st / n;
                rise[i] += self.rise[i] / n;
            }
        }
        self.rise = rise;
        for (i, layer) in self.layers.iter_mut().enumerate() {
            layer.st = self.mean[i];
        }
        assert!(pipe.is_none() && trial() == Trial::Room);
        *draws = self.early;
        (draws.iter().sum(), surface / n, 0.)
    }
}

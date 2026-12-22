// Isolated PURK/PERC experiment for frozen Stage 1. Depths in metres.
// Keep Forest ordering and the existing bottom boundary coefficient.
impl Column {
    pub(super) fn wide(&self, st: &mut [f64], input: f32) -> f64 {
        let dz = |i: usize| f64::from(self.layers[i].dz);
        let input = f64::from(input);
        let top = input * dz(0) / (dz(0) + dz(1));
        st[0] += top;
        st[1] += input - top;
        let mut deep = 0.;
        for i in (0..st.len()).rev() {
            let l = &self.layers[i];
            let ice = f64::from(l.ice);
            let vv = st[i] - (f64::from(l.fc) - ice).max(0.);
            if vv <= 0. {
                continue;
            }
            let bottom = i + 1 == st.len();
            let sat = (st[i] + ice) / f64::from(l.ul);
            let fx = if sat >= 0.95
                || bottom
                || st[i + 1] + f64::from(self.layers[i + 1].ice)
                    >= 0.95 * f64::from(self.layers[i + 1].ul)
            {
                1.
            } else {
                sat.powf(f64::from(l.hk)).max(0.002)
            };
            let k = if bottom {
                self.bottom.conductivity(l, true)
            } else {
                l.frost_k
            };
            let sep = (86400. * fx * f64::from(k)).min(vv) / 24.;
            st[i] -= sep;
            // Existing Forest PURK trace clearing rule, unchanged.
            if st[i] < 1e-10 {
                st[i] = 0.;
            }
            if bottom {
                deep = sep;
            } else {
                st[i + 1] += sep;
            }
        }
        deep
    }

    pub(super) fn experiment(
        &mut self,
        st: &mut Vec<f64>,
        input: f32,
        trace: bool,
    ) -> Result<f32, String> {
        assert!(input >= 0.);
        let stock = |c: &Self| c.layers.iter().map(|l| f64::from(l.st)).collect::<Vec<_>>();
        let before = stock(self);
        if trace {
            let mut paired = before.clone();
            let deep = self.wide(&mut paired, input);
            let l = self.layers.last().unwrap();
            eprintln!(
                "PAIR {:?} {:?} {} {} {} {}",
                before,
                paired,
                deep,
                f64::from(l.fc),
                f64::from(l.ice),
                f64::from(self.bottom.conductivity(l, true))
            );
        }
        if WIDE {
            // The day starts from actual REAL layers. Between percolations
            // surrender the column to REAL whenever drainage changes it.
            if st.len() != before.len()
                || st.iter().zip(&before).any(|(&x, &y)| x as f32 != y as f32)
            {
                *st = before;
            }
            let deep = self.wide(st, input);
            for (l, &v) in self.layers.iter_mut().zip(st.iter()) {
                l.st = v as f32;
            }
            Ok(deep as f32)
        } else {
            let deep = self.percolate(input)?;
            if trace {
                eprintln!("POST {:?}", stock(self));
            }
            Ok(deep)
        }
    }
}

// Scratch only. Layers 0 and 1 are the split surface cell, followed by
// at most eight 200 mm cells to the 1,800 mm limit.
struct Link<'a> {
    volumes: &'a [[f64; 10]; 24],
    area: Depth,
    enabled: bool,
    day: Option<(i32, i32, usize)>,
}

impl Link<'_> {
    fn receive(&self, h: usize, c: &mut soil::Column, combined: Depth) -> Result<Depth, String> {
        let last = c.layers.len() - 1;
        let amounts = self.volumes[h];
        let input = amounts.iter().sum::<f64>();
        let mut applied = 0.;
        let mut fallback = 0.;
        if self.day.is_some() {
            let (y, j, i) = self.day.unwrap();
            eprint!("W,{y},{j},{i},{h},{},{combined},{input}", self.area);
            for l in &c.layers {
                eprint!(",{},{},{},{},{}", l.st, l.ice, l.fc, l.threshold, l.ul);
            }
            eprintln!();
        }
        if input > 0. {
            for (index, v) in amounts.into_iter().enumerate() {
                if v == 0. {
                    continue;
                }
                let depth = (v / f64::from(self.area)) as Depth;
                if self.enabled {
                    c.layers[index.min(last)].st += depth;
                }
                applied += f64::from(depth) * f64::from(self.area);
                if index > last {
                    fallback += v;
                }
            }
            // Each volume is divided, cast to Depth, multiplied back and summed.
            let bound =
                input * (f64::from(Depth::EPSILON) + (2 * amounts.len() + 2) as f64 * f64::EPSILON);
            assert!(
                (input - applied).abs() <= bound,
                "in={input} applied={applied}"
            );
            if let Some((y, j, i)) = self.day {
                eprintln!(
                    "L,{y},{j},{i},{h},{input},{applied},{fallback},{},{}",
                    amounts[0] + amounts[1],
                    amounts[last..].iter().sum::<f64>()
                );
            }
        }
        let surface = if self.enabled && input > 0. {
            combined - (input as Depth / self.area)
        } else {
            combined
        };
        let seepage = c.percolate(surface)?;
        if let Some((y, j, i)) = self.day {
            eprint!("P,{y},{j},{i},{h},{seepage}");
            for l in &c.layers {
                eprint!(",{}", l.st);
            }
            eprintln!();
        }
        Ok(seepage)
    }
    fn record(
        &self,
        h: usize,
        c: &soil::Column,
        draw: &mut [f64; 10],
        flux: (Depth, Depth, Depth),
    ) {
        if let Some((y, j, i)) = self.day {
            eprint!("F,{y},{j},{i},{h},{},{}", flux.0, flux.1);
            for (l, x) in c.layers.iter().zip(draw.iter()) {
                eprint!(",{},{x}", l.st);
            }
            eprintln!();
        }
        let sum = draw.iter().sum::<f64>();
        if sum == 0. {
            assert_eq!(flux.0, 0.);
            return;
        }
        let actual = f64::from(flux.0 * self.area);
        assert!(
            (sum - f64::from(flux.0)).abs()
                <= 2. * c.layers.len() as f64 * f64::from(Depth::EPSILON) * sum
        );
        for v in draw.iter_mut() {
            *v = (*v / sum) * actual;
        }
    }
}

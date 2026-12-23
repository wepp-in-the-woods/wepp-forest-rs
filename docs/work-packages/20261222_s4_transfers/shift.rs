// Shift accepted advances as a block with their local forcing. Freeze
// width, soil and boundary inputs from the source hour for both halves.
struct Shift {
    shift: usize,
    test: usize,
    pair: [[usize; 2]; 2],
    midnight: bool,
    bins: [Ledger; 2],
}

impl Shift {
    #[allow(clippy::too_many_arguments)]
    fn replay(
        &mut self,
        source: Source,
        plane: &SlopeOfe,
        soil: &SoilOfe,
        ini: &InitialCroplandData,
        day: &Daily,
        width: f32,
        top: f64,
        minute: &Minutes,
        due: &[Crossing],
        packets: &[Crossing],
    ) -> Result<(), String> {
        let shift = self.shift;
        let mut water = [[0.; 3]; 120];
        water[shift..shift + 60].copy_from_slice(minute);
        let mut incoming = std::mem::take(&mut self.bins);
        let mut pending = Ledger::new();
        for half in 0..2 {
            let h = if self.midnight { [23, 0][half] } else { half };
            let dt = self.pair[half];
            eprintln!(
                "SHIFT {shift} {} {} {} {half} {} {}",
                self.test, self.midnight, source.0, dt[0], dt[1]
            );
            let offset = (shift as f64 - (60 * half) as f64) * 60.;
            let translate = |a: &[Crossing], endpoint: bool| -> Vec<Crossing> {
                a.iter()
                    .filter_map(|p| {
                        let t = p.at_s + offset;
                        let inside = if endpoint {
                            t > 0. && t <= HOUR
                        } else {
                            (0.0..HOUR).contains(&t)
                        };
                        inside.then(|| Crossing {
                            at_s: t + h as f64 * HOUR,
                            ..p.clone()
                        })
                    })
                    .collect()
            };
            let minute = &water[half * 60..(half + 1) * 60];
            let mut flow = Flow {
                direct: [0.; 24],
                water: [0.; 24],
                rain: [0.; 24],
                excess: [0.; 24],
            };
            flow.direct[h] = minute.iter().map(|x| x[0]).sum();
            flow.rain[h] = minute.iter().map(|x| x[1]).sum();
            flow.excess[h] = minute.iter().map(|x| x[2]).sum();
            let index = if self.midnight { half } else { 0 };
            if self.midnight {
                begin_day(&mut incoming[index], &mut pending);
            }
            sweep(
                dt,
                source,
                h,
                plane,
                soil,
                ini,
                day,
                &flow,
                width,
                top,
                minute,
                &mut incoming[index],
                &translate(due, false),
                &translate(packets, true),
                0.,
                &mut self.bins[index],
            )?;
            eprintln!("DONE");
        }
        assert!(pending.is_empty() && incoming.iter().all(Ledger::is_empty));
        Ok(())
    }
}

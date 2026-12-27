        assert!(!routed && hourly_balance && quality.is_none());
        let n = planes.len();
        let mut guess = vec![[0_f32; 24]; n];
        let mut seen = Vec::new();
        let mut blocked = vec![false; n];
        let mut passes = 0;
        let mut transfer;
        let mut days;
        loop {
            passes += 1;
            // Repeat only the route pass. Climate, winter and daily preparation ran once.
            let mut states: Vec<_> = planes.iter().map(|p| p.state.clone()).collect();
            let mut origin = inverse_origin;
            transfer = Transfer::default();
            days = Vec::with_capacity(n);
            let mut next = vec![[0_f32; 24]; n];
            let early = RefCell::new(Transfer::default());
            let stations: Vec<_> = (0..n)
                .map(|_| RefCell::new(soil::Batch::default()))
                .collect();
            let audit = RefCell::new(Audit::default());
            {
                use std::future::Future;
                use std::task::{Context, Waker};
                let late = RefCell::new((&mut transfer, &mut origin));
                let mut tasks: Vec<_> = states
                    .iter_mut()
                    .zip(&planes)
                    .zip(&prepared)
                    .zip(&mut next)
                    .enumerate()
                    .map(|(i, (((s, p), input), actual))| {
                        Box::pin((p.route)(
                            s,
                            input.clone(),
                            timed.as_ref(),
                            irs_active,
                            d,
                            year,
                            julian,
                            None,
                            &early,
                            &late,
                            &stations[i],
                            guess[i],
                            actual,
                            &audit,
                        ))
                    })
                    .collect();
                let mut ctx = Context::from_waker(Waker::noop());
                for _ in 0..24 {
                    for task in &mut tasks {
                        if let std::task::Poll::Ready(result) = task.as_mut().poll(&mut ctx) {
                            result?;
                            panic!("premature close");
                        }
                    }
                    let mut held: Vec<_> = stations.iter().map(|s| s.borrow_mut()).collect();
                    let mut line: Vec<_> = held.iter_mut().map(|v| &mut **v).collect();
                    let rate = soil::sweep(&mut line, STEPS, integrated, true, &blocked);
                    let mut sent = 0_f64;
                    for cell in &line {
                        let received = cell.incoming;
                        assert!(
                            (sent - received).abs()
                                <= (STEPS * 10 * 4) as f64 * f64::EPSILON * (sent + received)
                        );
                        sent = cell.total.iter().sum::<f64>() * cell.area;
                    }
                    let mut a = audit.borrow_mut();
                    a.rate = a.rate.max(rate);
                }
                for mut task in tasks {
                    let std::task::Poll::Ready(result) = task.as_mut().poll(&mut ctx) else {
                        panic!("extra hour")
                    };
                    let day = result?;
                    assert!(day.terminating_ponds.is_none());
                    days.push(day);
                }
            }
            // The toe has no receiver. It never feeds back into the day's intake.
            if next[..n - 1] == guess[..n - 1] {
                let a = audit.into_inner();
                eprintln!(
                    "PAIR,{},{julian},{},{},{},{},{},{},{}",
                    d.year, passes, a.rate, a.worst, a.net, a.supply, a.ret, a.volume
                );
                inverse_origin = origin;
                for (p, s) in planes.iter_mut().zip(states) {
                    p.state = s;
                }
                break;
            }
            if let Some(start) = seen
                .iter()
                .position(|v: &Vec<[f32; 24]>| v[..n - 1] == next[..n - 1])
            {
                // Cut the feedback into the earliest varying return on this cycle.
                let i = (0..n - 1)
                    .find(|&i| seen[start..].iter().any(|v| v[i] != guess[i]))
                    .unwrap();
                let (h, delta) = (0..24)
                    .map(|h| {
                        (
                            h,
                            seen[start..]
                                .iter()
                                .map(|v| (v[i][h] - guess[i][h]).abs())
                                .fold(0_f32, f32::max),
                        )
                    })
                    .max_by(|x, y| x.1.total_cmp(&y.1))
                    .unwrap();
                eprintln!(
                    "CYCLE,{},{julian},{passes},{},{},{},{delta}",
                    d.year,
                    seen.len() + 1 - start,
                    i + 1,
                    h + 1
                );
                if fallback && !blocked[i] {
                    blocked[i] = true;
                    seen.clear();
                    guess.fill([0.; 24]);
                    continue;
                }
                return Err(format!(
                    "unsettled standard return {} day {julian} after {passes} passes",
                    d.year
                )
                .into());
            }
            // A one-way chain needs at most n trials. Stop and report other nonconvergence.
            if seen.len() >= 2 * n + 24 {
                return Err(format!(
                    "unsettled standard return {} day {julian} after {} passes",
                    d.year,
                    seen.len() + 1
                )
                .into());
            }
            seen.push(guess);
            guess = next;
        }
        {
            let mut balance = 0.;
            let mut area = 0.;
            for ((p, day), start) in planes.iter().zip(&days).zip(&before) {
                let ar = f64::from(p.area_m2);
                area += ar;
                balance += start - stock(&p.state, ar) + (d.prcp - day.external_loss_m) * ar;
            }
            let (surface, lateral, _) = transfer.outlet(slope.ofes.last().unwrap().fwidth, 0.);
            balance -= f64::from(surface) + f64::from(lateral);
            eprintln!(
                "WHOLE,{},{julian},{},{balance},{area}",
                d.year,
                blocked.iter().filter(|v| **v).count()
            );
        }
        prepared.clear();

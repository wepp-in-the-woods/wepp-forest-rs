        assert!(routed && quality.is_none());
        let mut days = Vec::with_capacity(planes.len());
        {
            use std::future::Future;
            use std::task::{Context, Waker};
            let handoff = RefCell::new((&mut transfer, &mut inverse_origin));
            let stations:Vec<_> = (0..=planes.len()).map(|_|Station::default()).collect();
            let mut tasks: Vec<_> = planes.iter_mut().zip(prepared.drain(..)).map(|(p,input)| {
                Box::pin((p.route)(&mut p.state,input,timed.as_ref(),irs_active,d,year,julian,
                    None,&handoff,&stations))
            }).collect();
            let mut ctx = Context::from_waker(Waker::noop());
            for _ in 0..24 {
                for task in &mut tasks {
                    if let std::task::Poll::Ready(result) = task.as_mut().poll(&mut ctx) {
                        result?;
                        panic!("premature day close");
                    }
                }
                let mut held:Vec<_> = stations[..tasks.len()].iter().map(|s|s.soil.borrow_mut()).collect();
                let mut line:Vec<_> = held.iter_mut().map(|v|&mut **v).collect();
                max_courant = max_courant.max(soil::sweep(&mut line,steps,integrated));
            }
            for mut task in tasks {
                let std::task::Poll::Ready(result) = task.as_mut().poll(&mut ctx) else {
                    panic!("extra hourly barrier");
                };
                let day = result?;
                assert!(day.terminating_ponds.is_none());
                days.push(day);
            }
        }
        if final_day {eprintln!("SYNC,{integrated},{steps},{max_courant}");}

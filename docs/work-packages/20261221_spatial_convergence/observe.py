"""Extra observations for the W06 endpoint and class probe."""

from build_water import change


def extra(src):
    hourly = src / "hourly.rs"
    change(
        hourly,
        "pub water_steps: usize,",
        """pub water_steps: usize,
    pub cfl: usize, pub splits: usize, pub elapsed_s: f64,""",
    )
    change(
        hourly,
        "let seconds = next - now;",
        """let seconds = next - now;
                    history.splits += usize::from(next < end);""",
    )
    change(
        hourly,
        "let at_s = if s == seconds",
        """history.cfl += usize::from(s < seconds);
                                history.elapsed_s += step;
                                let at_s = if s == seconds""",
    )
    driver = src / "driver.rs"
    change(
        driver,
        "let initial_soil = if distributed",
        """let ice_start = column.layers[0].ice;
            let initial_soil = if distributed""",
    )
    change(
        driver,
        "transfer.audit.plane(",
        """
    eprintln!("SPATIAL {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
        d.year,julian,index+1,h.cfl,h.splits,h.elapsed_s,liquid,carry,plant_int,residue_int,
        net,opening.mobile_m,opening.retained_m,initial_soil,ice_start,ks,usize::from(melt_event),
        h.intake.iter().map(|x|x.volume()).sum::<f64>(),to_m3(tile),gradient,length,area,
        h.intake.iter().map(|x|x.return_m3).sum::<f64>(), surface_stock.front_m);
    transfer.audit.plane(""",
    )
    timed = src / "erosion/timed.rs"
    change(
        timed,
        "shear: f64,",
        """shear: f64,
    location: [f64; 8],""",
    )
    change(
        timed,
        "self.shear = self.shear.max(b.shear);",
        """
        if b.shear > self.shear { self.location = b.location; }
        self.shear = self.shear.max(b.shear);""",
    )
    change(
        timed,
        "budget.shear = budget.shear.max(tau);",
        """
            if tau > budget.shear {
                budget.location = [0.,0.,dt,slope,q,q/self.width*self.spacing,wetted,water.mobile];
            }
            budget.shear = budget.shear.max(tau);""",
    )
    change(
        timed,
        "let out = physics\n                .cell(",
        """let before_tau = budget.shear;
            let out = physics
                .cell(""",
    )
    change(
        timed,
        "cell.mix(&moving);",
        """if budget.shear > before_tau {
                budget.location[0] = (i+1) as f64;
                budget.location[1] = step.end;
            }
            cell.mix(&moving);""",
    )
    change(
        timed,
        "let kg = total(daily.exported);",
        """
        eprintln!("MAXIMUM {} {} {:?}",source.1,source.0,daily.location);
        if source.1 == 1 {
            eprintln!("PROFILE_SLOPES {} {:?}",source.0,p.slopes);
        }
        for (k,load) in [&self.exchange.opening,&self.exchange.accepted,
            &self.exchange.deposited,&self.exchange.exported,&self.exchange.closing,
            &self.exchange.pending].iter().enumerate() {
            for ((ofe,day),kg) in &load.0 {
                eprintln!("SOURCE {} {} {} {} {} {:?}",source.1,source.0,k,ofe,day,kg);
            }
        }
        let kg = total(daily.exported);""",
    )

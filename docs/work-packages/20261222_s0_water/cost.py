"""Additional counters and nested times for the untimed water-only build."""

from pathlib import Path

from build import sub


def instrument(src):
    allocator = (
        Path(__file__).resolve().parent.parent
        / "20261221_hydrology_architecture/probe.rs"
    )
    code = (
        allocator.read_text()
        .replace("[AtomicU64; 13]", "[AtomicU64; 26]")
        .replace("}; 13]", "}; 26]")
    )
    (src / "probe.rs").write_text(code)
    sub(src / "mod.rs", "mod audit;", "mod audit; mod probe;")
    f = src / "driver.rs"
    for idx, marker in enumerate(
        [
            "let hourly_balance = run.",
            "let (day, rows, storm, q) = hourly",
            "let (updated,hydraulic,q,rows)=erosion::timed::water",
            "let estimate = if report_peak",
            "ledger.external(opening[i]",
            "let state = hbp::states(",
        ]
    ):
        sub(f, marker, f"let _timer{idx}=probe::time({idx}); " + marker)
    sub(
        f,
        "            state.overnight_q=",
        "            drop(_timer2); state.overnight_q=",
    )
    sub(
        f,
        "            let area_m2 = geometry.slplen",
        "            drop(_timer3); let area_m2 = geometry.slplen",
    )
    sub(
        f,
        "                transfer.audit.plane(",
        """                probe::count(6,h.intake.len()); probe::count(7,h.direct.len());
                probe::count(8,h.minutes.capacity()*8+h.direct.capacity()*32+h.intake.capacity()*std::mem::size_of::<wave::Arrival>());
                transfer.audit.plane(""",
    )
    f = src / "hourly.rs"
    sub(
        f,
        "                    let seconds = next - now;",
        """                    super::probe::count(9,usize::from(next<end));
                    let seconds = next - now;""",
    )
    sub(
        f,
        "                        let flux = surface.advance_observed(",
        """                        let _wave=super::probe::time(10);
                        let flux = surface.advance_observed(""",
    )
    sub(
        f,
        "                    work.room.fill(post(",
        """                    let _soil=super::probe::time(11);
                    work.room.fill(post(""",
    )
    f = src / "wave.rs"
    sub(
        f,
        "            let mut incoming = 0.;",
        """            let mut activity=[0usize;11];
            let mut incoming = 0.;""",
    )
    marker = "                *space += plane.percolation * step;"
    sub(
        f,
        marker,
        marker
        + """
                activity[0]+=1;
                activity[1]+=usize::from(start==0. && local==0.);
                activity[2]+=usize::from(*space==0.);
                activity[3]+=usize::from(start>0.);
                activity[4]+=usize::from(*space==0. && local==0. && start>0.);
                activity[5]+=usize::from(start==0. && local==0. && incoming==0.);
                activity[6]+=usize::from(rain>0.);
                activity[7]+=usize::from(start>0. && local==0. && *space>0.);
                let storage=*space==0. && start==0. && local<=plane.depression;
                activity[8]+=usize::from(storage);
                activity[9]+=usize::from(!storage && *space==0. && local>=plane.depression);
                activity[10]+=usize::from(*space>0. && (plane.ks==0. || (local==0. && start==0.)));""",
    )
    sub(
        f,
        "            let start = elapsed;",
        """            for (i,v) in activity.into_iter().enumerate(){super::probe::count(i+12,v);}
            super::probe::count(23,1);
            super::probe::count(24,usize::from(step<left));
            super::probe::count(25,usize::from(activity[1]==self.len()));
            let start = elapsed;""",
    )

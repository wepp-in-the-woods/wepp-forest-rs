"""Manual instrumentation on the integrated calculation, in a separate archive."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
S5 = HERE.parent / "20261222_s5_coupled"
sys.path.insert(0, str(S5))
from couple import S4, base, sub


def controls(src, t, d):
    # Reuse S4's frozen translations, passing them to the integrated sweep.
    sub(
        src / "driver.rs",
        "timed_chain.prepare(&days);",
        "timed_chain.prepare(&days,day_index+1);",
    )
    sub(
        t,
        "    durations: [usize; 24],",
        "    shifts: Vec<distributed::Shift>,\n    durations: [usize; 24],",
    )
    sub(
        t,
        "                stations.interrill = 0.;",
        """                if h==0 && !self.shifts.is_empty() {
                    assert_eq!(returned,0.);
                    for s in &mut self.shifts {
                        s.replay(source,plane,soil,ini,day,prior.0,*top_width,&history.minute[..60],
                            &due[first..next],&self.departing[begin_hour..])?;
                    }
                }
                stations.interrill = 0.;""",
    )
    clock = (S4 / "clock.rs").read_text().split("    // Trace the frozen")[1]
    clock = "    // Trace the frozen" + clock.split("            let clock =")[0]
    clock = clock.replace("chain.durations[0][0]", "self.durations[0]").replace(
        "[[0.; 3]; 120]", "[Minute::default();120]"
    )
    clock += """
            let clock=std::array::from_fn(|h|schedule(&series,h));
            for (test,pair) in [clock,[1,5],[5,1],[1,60],[60,1],[5,60],[60,5],[1,1]].into_iter().enumerate(){
                for midnight in [false,true] {
                    self.shifts.push(Shift{shift,test,pair,midnight,bins:Default::default()});
                }
            }
        }
    }
"""
    sub(
        d,
        "fn prepare(&mut self, days: &[Daily])",
        "fn prepare(&mut self, days: &[Daily],day:usize)",
    )
    pos = "self.durations = std::array::from_fn(|h| schedule(&series, h));"
    sub(d, pos, pos + "\n" + clock)
    shift = (S4 / "shift.rs").read_text().split("            let mut flow")[0]
    shift = (
        shift.replace("struct Shift {", "pub(super) struct Shift {")
        .replace("fn replay(", "pub(super) fn replay(")
        .replace("[[usize; 2]; 2]", "[usize; 2]")
        .replace("[[0.; 3]; 120]", "[Minute::default();120]")
        .replace("pending = Ledger::new()", "pending = None")
        .replace("{half} {} {}", "{half} {dt}")
        .replace(", dt[0], dt[1]", "")
    )
    with d.open("a") as stream:
        stream.write(
            shift
            + """
            let index=if self.midnight {half} else {0};
            if self.midnight {begin_day(&mut incoming[index],&mut pending);}
            Hour{source:(source.0,source.1+usize::from(self.midnight)*half),h,plane,soil,ini,day,width,top,dt}
            .sweep(&mut Exchange::default(),&mut [0.;5],&mut Vec::new(),&mut Stations::default(),
                &mut [[0.;6];crate::pass_day::INTERVALS], &mut [0.;5],minute,
                &mut incoming[index],&translate(due,false),&translate(packets,true),0.,&mut self.bins[index])?;
            eprintln!("DONE");
        }
        assert!(pending.is_none() && incoming.iter().all(Ledger::is_empty));
        Ok(())
    }
}
"""
        )
    # On 1143 replay the original 5-minute station case in a disposable
    # chain. Nothing from this second calculation reaches the driver.
    f = src / "driver.rs"
    pos = "        let mut profile_length = 0.;"
    sub(
        f,
        pos,
        """        let mut retry=erosion::timed::Chain::default();
"""
        + pos,
    )
    pos = "                    (state.rill_width_m, sediment, boundary) = timed_chain"
    sub(
        f,
        pos,
        """                    if DISTRIBUTED && day_index+1==1189 && days.len()==5 {
                        eprintln!("SHIFT retry");
                        retry.fixed_five();
                        retry.route::<true>((index+1,day_index+1),&mut state.event.sediment.clone(),
                            &slope.ofes[index],&profile.ofes[index],plane.initial,day,flow,history,
                            &mut state.top_width_m.clone(),false)?;
                        eprintln!("DONE");
                    }
"""
        + pos,
    )
    sub(
        t,
        "impl Chain {",
        "impl Chain {pub(crate) fn fixed_five(&mut self){self.durations=[5;24];}",
    )


def patch(src):
    base.s0.observe(src)
    e = src / "erosion.rs"
    t = src / "erosion/timed.rs"
    d = src / "erosion/timed/distributed.rs"
    f = src.parents[1] / "third_party/openwepp/erosion/erosion_continuity.rs"
    sub(
        f,
        "pub struct DirectWave1ContinuityState {",
        "pub struct DirectWave1ContinuityState {pub stress:[f64;2],",
    )
    sub(f, "regions: vec![],", "regions:vec![],stress:[0.;2],")
    sub(
        f,
        "    Ok(DirectWave1ContinuityState {",
        """    let mut peak=0f64;
    for s in coefficients {
        let eval=|x|wave1_classifier_shear(s.a,s.b,s.c,x);
        peak=peak.max(eval(s.xu)).max(eval(s.xl));
        if s.a<0. {
            let x=-s.b/(2.*s.a);
            if x>s.xu && x<s.xl { peak=peak.max(eval(x)); }
        }
    }
    Ok(DirectWave1ContinuityState {
        stress:[peak*inputs.shrsol_pa,inputs.tcadjf*inputs.shcrit_pa],""",
    )
    sub(e, "struct Composition {", "struct Composition { stress:[f64;2],")
    sub(e, "then(|| Composition {", "then(|| Composition { stress:result.stress,")
    sub(d, "        soil: frac,", "        stress:_, soil:frac,")
    sub(
        d,
        "        for (idx, chunk)",
        """        let (mut active,mut absorbed,mut max_residual)=(0,0,0f64);
        for (idx, chunk)""",
    )
    sub(
        d,
        "let (mut det, mut dep) = (0., 0.);",
        "let (mut det,mut dep,mut splash)=(0.,0.,0.);",
    )
    sub(d, "let splash = boundary.", "splash = boundary.")
    sub(
        d,
        "                det = boundary.det;",
        """                active+=1;
                if direct==0. {absorbed+=1;}
                if boundary.loads.len()!=101 {eprintln!("ACCEPT {} {} {dt} {start} {}",source.1,source.0,boundary.loads.len()-1);}
                det=boundary.det;""",
    )
    sub(
        d,
        "if load + det + dep + splash + mass > 0. {",
        "if load+det+dep+splash+mass>0. || source==(2,2686) {",
    )
    sub(
        d,
        "                    origins = account(",
        """                    let regions=composition.regions.iter().map(|r|{
                        let [a,b,c,d,e]=r.fractions;
                        [r.top,r.bottom,r.inlet,r.outlet,a,b,c,d,e]
                    }).collect::<Vec<_>>();
                    eprintln!("SUPPLY span {} {} {dt} {start} {early} {last} {scale} {} {} {:?} {:?} {:?} {:?}",
                        source.1,source.0,composition.theta,boundary.loads.last().unwrap(),composition.stress,composition.soil,composition.interrill,regions);
                    origins = account(""",
    )
    tags = (S4 / "origins.rs").read_text().split("    for (kind, load)")[1]
    sub(d, "    stock\n}", "    for (kind, load)" + tags)
    sub(
        d,
        "            let error = (supply - spent).abs();",
        """            let error=(supply-spent).abs();
            max_residual=max_residual.max(error);
            if supply+spent+splash>0. {
                eprintln!("MASS span {} {} {dt} {start} {det} {dep} {splash} {:?} {:?} {:?}",source.1,source.0,link.kg,exported,late);
            }""",
    )
    sub(
        d,
        "        debug_assert!(left.is_empty()",
        """        eprintln!("BINS span {} {} {dt} {h} {active} {absorbed} {max_residual}",source.1,source.0);
        assert!(left.is_empty()""",
    )
    controls(src, t, d)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve() / "probe"
    base.PIN = sys.argv[2]
    base.patch = patch
    base.build(root)
    shutil.copy(S5 / "pass.rs", root / "tree/examples/s5_pass.rs")
    subprocess.run(
        [
            "cargo",
            "build",
            "--release",
            "--offline",
            "--locked",
            "--example",
            "s5_pass",
        ],
        cwd=root / "tree",
        check=True,
    )

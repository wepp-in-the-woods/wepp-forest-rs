"""Opt-in S2 build and replay. Keep S1 running as an in-process control."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_s1_wave1"))
import replay as base
from build import sub

PIN = "eae2e1ffb697647899120bca51b6dd65c8bfbd66"
hourly_patch = base.patch


def grid_patch(f):
    text = f.read_text()
    head, body = text.split("const WAVE1_GRID_DX: f64 = 0.01;", 1)
    body = body.replace("DIRECT_WAVE1_GRID_POINTS", "points()").replace(
        "WAVE1_GRID_DX", "spacing()"
    )
    body = body.replace(
        "pub fn compute_direct_wave1_continuity_quantum(", "fn station_trial("
    )
    f.write_text(
        head
        + "const WAVE1_GRID_DX: f64 = 0.01;\n"
        + (HERE / "grid.rs").read_text()
        + body
    )
    sub(
        f,
        "    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {",
        """    if REFINEMENT.get()>1 || flux_residual>WAVE1_FLUX_CLOSURE_REL_TOL*flux_gate_scale {
        eprintln!("GRID {} {} {} {} {} {} {} {} {} {} {} {}",points()-1,flux_residual,flux_gate_scale,
        WAVE1_FLUX_CLOSURE_REL_TOL,denorm*inputs.field_width_m,inputs.qin_m2_s,drivers.qout_m2_s,
        inflow_kg_m*inputs.field_width_m,exported_kg_m*inputs.field_width_m,
        total_detach_kg_m*inputs.field_width_m,total_depos_kg_m*inputs.field_width_m,closure_residual*inputs.field_width_m);
    }
    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL * flux_gate_scale {""",
    )


def patch(src):
    hourly_patch(src)
    grid_patch(src.parents[1] / "third_party/openwepp/erosion/erosion_continuity.rs")
    # S1 retains the three-way length sensitivity test. Fine intervals
    # need only the verified full-length branch and dry-outlet assertion.
    sub(
        src / "erosion.rs",
        "    let replay = |d| {",
        "    if inputs.effdrn_s < 3600. { return Ok(r); }\n    let replay = |d| {",
    )
    h = src / "hourly.rs"
    sub(
        h,
        "    pub water_steps: usize,",
        "    pub minute: Vec<[f64;3]>,\n    pub water_steps: usize,",
    )
    sub(
        h,
        "            area_m2: area,",
        "            minute: vec![[0.;3];1440],\n            area_m2: area,",
    )
    sub(
        h,
        "                        partition.direct[h] += flux.runoff;",
        """                        let k=(now/MINUTE) as usize;
                        assert!(next <= (k+1) as f64 * MINUTE);
                        history.minute[k][0]+=flux.runoff;
                        history.minute[k][2]+=flux.excess;
                        partition.direct[h] += flux.runoff;""",
    )
    sub(
        h,
        "                partition.rain[h] += water;",
        """                if water>0. {
                    let k=(t/MINUTE) as usize;
                    assert!(end <= (k+1) as f64 * MINUTE);
                    history.minute[k][1]+=water;
                }
                partition.rain[h] += water;""",
    )
    sub(
        h,
        "            partition.rain[h] += net / N as f64;",
        """            for m in &mut history.minute[h*60..(h+1)*60] {m[1]+=net / N as f64 / 60.;}
            partition.rain[h] += net / N as f64;""",
    )
    t = src / "erosion/timed.rs"
    sub(t, "    s1_pending: Link,", "    pending_bins: Ledger,\n    s1_pending: Link,")
    sub(
        t,
        "            s1_pending: Link::default(),",
        "            pending_bins: Ledger::new(),\n            s1_pending: Link::default(),",
    )
    sub(t, "    s1: [Link;25],", "    bins: Ledger,\n    s1: [Link;25],")
    sub(
        t,
        "        let mut incoming=std::mem::take(&mut self.s1);",
        """        let mut bins=std::mem::take(&mut self.bins);
        for dt in INTERVALS {
            let mut opening=state.pending_bins.remove(&(dt,0)).unwrap_or_default();
            if let Some(end)=bins.remove(&(dt,1440)) {state.pending_bins.insert((dt,0),end);}
            if opening.direct+opening.returned>0. {
                if let Some(now)=bins.remove(&(dt,0)) {
                    opening.append(now.direct,now.returned,now.kg,now.boundary.as_deref());
                }
                bins.insert((dt,0),opening);
            }
        }
        let mut incoming=std::mem::take(&mut self.s1);""",
    )
    sub(
        t,
        "            shadow(source,h,",
        """            sweep(source,h,plane,soil,ini,day,flow,prior.0,*top_width,
                &history.minute[h*60..(h+1)*60],&mut bins,&due[first..next],
                &self.departing[begin_hour..],returned,&mut self.bins)?;
            if h==23 {assert!(bins.is_empty());}
            shadow(source,h,""",
    )
    # Keep S1 arithmetic for normal rates. A positive tail may vanish
    # when the original f32 quantum is divided by the bin duration.
    e = src / "erosion.rs"
    sub(e, "    runoff: f32,", "    tail: Option<f64>,\n    runoff: f32,")
    for f in (e, t):
        f.write_text(f.read_text().replace("Quantum {", "Quantum { tail:None,"))
    sub(
        e,
        "    let (runoff, peak, melt) = (step.runoff, step.peak, day.melt);",
        """    let melt=day.melt;
    let (runoff,peak)=match step.tail {
        Some(d)=>(d,d/f64::from(step.duration)),
        None=>(f64::from(step.runoff),f64::from(step.peak)),
    };""",
    )
    sub(
        e,
        "let discharge = f64::from(peak * hydraulic_length);",
        "let discharge = if step.tail.is_some() {peak*f64::from(hydraulic_length)} else {f64::from(step.peak*hydraulic_length)};",
    )
    with t.open("a") as out:
        out.write("\n" + (HERE / "interval.rs").read_text())


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1]).resolve()
    base.PIN = PIN
    base.patch = patch
    base.build(root)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda i: base.run(root, i), base.IDS))
        if not all(results):
            raise SystemExit("Incomplete S2 replay")

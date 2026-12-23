"""Manual S4 trial. Instrument only the archived S3 solver."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
S3 = HERE.parent / "20261222_s3_reduction"
sys.path.insert(0, str(S3))
from reduce import base, sub
from reduce import patch as s3_patch

PIN = "02bfc2614df30de8e396e14efe0fe835b3063621"


def patch(src):
    s3_patch(src)
    t = src / "erosion/timed.rs"
    sub(
        src / "driver.rs",
        "timed_chain.durations=erosion::timed::durations(&days);",
        "erosion::timed::prepare(&mut timed_chain,&days,day_index+1);",
    )
    sub(t, (S3 / "clock.rs").read_text(), (HERE / "clock.rs").read_text())
    sub(t, "    bins: Ledger,", "    shifts:Vec<Shift>,\n    bins: Ledger,")
    text = t.read_text()
    i = text.index("        for dt in 0..LANES.len() {")
    j = text.index("        let mut incoming=std::mem::take(&mut self.s1);", i)
    body = text[i:j].replace("state.pending_bins", "pending")
    t.write_text(
        text[:i]
        + "        begin_day(&mut bins,&mut state.pending_bins);\n"
        + text[j:]
        + "\nfn begin_day(bins:&mut Ledger,pending:&mut Ledger){\n"
        + body
        + "}\n"
        + (HERE / "shift.rs").read_text()
    )
    sub(
        t,
        "            sweep(self.durations[h],",
        """            if h==0 && !self.shifts.is_empty() {
                assert_eq!(returned,0.);
                for s in &mut self.shifts {
                    s.replay(source,plane,soil,ini,day,prior.0,*top_width,&history.minute[..60],
                        &due[first..next],&self.departing[begin_hour..])?;
                }
            }
            sweep(self.durations[h],""",
    )
    # Trace the accepted region results only, even on spatial retries.
    e = src / "erosion.rs"
    kernels = src.parents[1] / "third_party/openwepp/erosion"
    f = kernels / "erosion_enrichment.rs"
    sub(
        f,
        "pub struct Wave1EnrichmentState {",
        "pub struct Wave1EnrichmentState {\n    pub regions:Vec<[f64;9]>,",
    )
    sub(f, "            frcflw,", "            regions:vec![],\n            frcflw,")
    sub(
        f,
        "        self.frcflw = allocate_classes(ldbot, gend, supply)?;",
        """        self.frcflw = allocate_classes(ldbot, gend, supply)?;
        let [a,b,c,d,e]=self.frcflw;
        self.regions.push([xtop,xbot,ldtop,ldbot,a,b,c,d,e]);""",
    )
    f = kernels / "erosion_continuity.rs"
    sub(
        f,
        "pub struct DirectWave1ContinuityState {",
        "pub struct DirectWave1ContinuityState {\n    pub regions:Vec<[f64;9]>,pub stress:[f64;2],",
    )
    sub(
        f,
        "            active: false,",
        "            regions:vec![],stress:[0.;2],active: false,",
    )
    sub(
        f,
        "    Ok(DirectWave1ContinuityState {\n        active: true,",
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
        regions:enrichment.map_or_else(Vec::new,|x|x.regions.clone()),
        stress:[peak*inputs.shrsol_pa,inputs.tcadjf*inputs.shcrit_pa],
        active: true,""",
    )
    sub(
        e,
        "pub struct Boundary {",
        """pub struct Boundary {
        trace:Option<([f64;2],[f64;5],[f64;5],f64,Vec<[f64;9]>)>,""",
    )
    sub(
        t,
        "        let boundary = Boundary {",
        "        let boundary = Boundary {trace:None,",
    )
    sub(
        e,
        "    *boundary = Some(Boundary {",
        """    *boundary = Some(Boundary {
        trace: Some((result.stress,classes.map(|p|p.frac),delivery.fractions,result.theta,result.regions)),""",
    )
    sub(
        t,
        "                boundary.loads.clear();",
        """                let (stress,frac,fidel,theta,regions)=boundary.trace.take().unwrap();
                if load+det+dep+splash+mass>0. || source==(2,2686) {
                    let scale=boundary.load_scale_kg_m*plane.fwidth;
                    eprintln!("SUPPLY {name} {} {} {dt} {start} {early} {last} {scale} {theta} {} {:?} {:?} {:?} {:?}",
                       source.1,source.0,boundary.loads.last().unwrap(),stress,frac,fidel,regions);
                }
                boundary.loads.clear();""",
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1]).resolve()
    base.PIN = PIN
    base.patch = patch
    base.build(root)
    with ThreadPoolExecutor(6) as pool:
        if not all(pool.map(lambda i: base.run(root, i), base.IDS)):
            raise SystemExit("Incomplete S4 replay")

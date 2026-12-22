"""Manual projection of the S4 experiment to one coupled calculation."""

import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
S4 = HERE.parent / "20261222_s4_transfers"
sys.path.insert(0, str(S4))
import ledger
from trial import base, sub

cut = base.s0.cut
PIN = "19fd5030709fb06106fd37afb2d47973f6e34d5c"


def project(src, probe):
    # Retain the day and water audit only in the verification binary.
    if probe:
        ledger.patch(src)
    else:
        with patch.object(base.s0, "observe", lambda src: None):
            ledger.patch(src)
    t = src / "erosion/timed.rs"
    e = src / "erosion.rs"
    kernels = src.parents[1] / "third_party/openwepp/erosion"
    f = kernels / "erosion_enrichment.rs"
    cut(f, "/// Legacy `ldtop` activation", "/// Legacy SSA constants", "")
    sub(
        f,
        "if ldtop <= (if TRACK.get() {0.} else {ENRICH_BLEND_LDTOP_MIN})",
        "if ldtop <= 0.",
    )
    # No repeated mixed-length diagnostics on 60-minute bins.
    cut(e, "    if inputs.effdrn_s < 3600.", "    Ok(r)\n}", "")
    cut(t, "    s4_bed:Classes,", "    pending_bins: Ledger,")
    cut(t, "            s4_bed:[0.;5],", "            pending_bins: Ledger::new(),")
    for line in [
        "    s1_pending: Link,",
        "            s1_pending: Link::default(),",
        "    shifts:Vec<Shift>,",
        "    s1: [Link;25],",
    ]:
        sub(t, line + "\n", "")
    sub(
        t,
        "    pub(crate) durations: [[usize;LANES.len()];24],",
        "    durations: [usize;24],",
    )
    sub(
        t,
        "        (self.inventory().classes(), pending, self.bed)",
        """        for link in self.pending_bins.values(){ add(&mut pending,link.kg); }
        (self.inventory().classes(), pending, self.bed)""",
    )
    # Geometry still sees every original packet, in order, before solving
    # the associated hour at its entering width. Pass water retains its clock.
    sub(t, "let mut gross = vec![[0.; 2]; cells];", "let mut gross=Vec::new();")
    cut(
        t,
        "        let mut incoming=std::mem::take(&mut self.s1);",
        "        let mut daily = Budget::default();",
        "        let mut station=[0.;2];\n",
    )
    cut(
        t,
        "            let opening = state.inventory().classes();",
        "            let first = next;",
        "            let begin_hour=self.departing.len();\n",
    )
    cut(
        t,
        "                // Melt supplies water",
        "                let direct = step.outlet_depth()",
    )
    sub(
        t,
        "                        balance.exported,",
        "                        [0.;5],",
    )
    sub(
        t,
        "                        slope: slopes.slpend,\n                        load,",
        "                        slope: slopes.slpend,\n                        load: Load::default(),",
    )
    cut(
        t,
        "            while let Some(step) = tails.next_if",
        "            // Retain the hourly Gilley",
    )
    cut(
        t,
        "            if h==0 && !self.shifts",
        "            if returned > 0. {",
        """            sweep(&mut self.exchange,&mut hour,&mut gross,&mut station,arrivals,
                &mut state.bed,self.durations[h],source,h,plane,soil,ini,day,flow,prior.0,*top_width,
                &history.minute[h*60..(h+1)*60],&mut bins,&due[first..next],
                &self.departing[begin_hour..],returned,&mut self.bins)?;
            if h==23 {assert!(bins.is_empty());}
""",
    )
    cut(
        t,
        "            if trace\n                && (first < next",
        "            daily.accumulate(&hour);",
    )
    cut(
        t,
        "        if !history.furrow.is_empty() && !history.spatial_furrow {",
        "        let (mobile, pending, _) = state.stocks();",
        """        for link in state.pending_bins.values() {
            self.exchange.pending.mix(&link.origins);
        }
""",
    )
    sub(
        t,
        "        let det = total(daily.interrill) + total(daily.rill);\n        let dep = total(daily.deposited);",
        "        let [det,dep]=station;",
    )
    # Keep Link, the S4 clock, the only active sweep, the day exchange and
    # the source ledger. Remove S1, the outlet control and all shifted tests.
    cut(t, "#[allow(clippy::too_many_arguments)]\nfn shadow(", "type Minutes =")
    sub(t, "h: usize) -> [usize; 2] {", "h: usize) -> usize {")
    cut(t, "            if j > start && j + count", "            j += count;")
    sub(
        t,
        "    [outlet, if short { 1 } else { outlet }]",
        "    if short {1} else {outlet}",
    )
    cut(
        t,
        "    // Trace the frozen S2 pulse",
        "#[allow(clippy::too_many_arguments)]\nfn sweep(",
        """ }
type Ledger = std::collections::BTreeMap<(usize,usize),Link>;
""",
    )
    cut(
        t,
        "    shifted:bool,bed:&mut Classes,",
        "    source: Source,",
        """    exchange:&mut Exchange,hour:&mut Budget,gross:&mut Vec<[f64;2]>,station:&mut [f64;2],
    arrivals:&mut crate::pass_day::Arrivals,bed:&mut Classes,dt:usize,
""",
    )
    sub(
        t,
        "    for (lane,dt) in durations.into_iter().enumerate() {\n        let name=LANES[lane];",
        '    { let lane=0; let name="span";',
    )
    cut(
        t,
        "                if source==(2,2686) && h==0 {",
        "                let (_,mass)=solve(",
    )
    sub(t, "                enrichment::TRACK.set(false);", "")
    cut(
        t,
        "                if source==(2,2686) && h==0 {",
        "                det = boundary.det;",
    )
    sub(t, '                    if shifted || name=="span" {', "                    {")
    sub(
        t,
        "direct==0.,det,frac,fidel,&regions,bed);",
        "direct==0.,det,frac,fidel,&regions,bed,exchange);",
    )
    sub(
        t,
        "                boundary.loads.clear();",
        (HERE / "publish.rs").read_text() + "\n                boundary.loads.clear();",
    )
    sub(t, "        for dt in 0..LANES.len() {", "        { let dt=0;")
    cut(t, "// Shift accepted advances as a block", "fn transfer(dst:")
    sub(
        t,
        "    bed: &mut Classes,\n) -> Load {",
        "    bed: &mut Classes,exchange:&mut Exchange,\n) -> Load {",
    )
    sub(
        t,
        "    add(bed, deposit.classes());",
        """    add(bed, deposit.classes());
    exchange.accepted.mix(incoming);
    exchange.deposited.mix(&deposit);
    exchange.exported.mix(&stock);""",
    )
    if not probe:
        cut(t, "    let expected = [flow.direct[h]", "    if packets.is_empty()")
        cut(t, "        let (mut active, mut absorbed)", "        for (idx, chunk)")
        cut(t, "                active += 1;", "                let rain = chunk")
        cut(t, "                if tail.is_some() {", "                let mut rows =")
        cut(
            t,
            "                if boundary.loads.len() != 101 {",
            "                det = boundary.det;",
        )
        cut(
            t,
            '                    eprintln!("SUPPLY',
            "                        origins=account(",
            "                    {\n",
        )
        sub(
            t,
            "if load+det+dep+splash+mass>0. || source==(2,2686)",
            "if load+det+dep+splash+mass>0.",
        )
        cut(
            t,
            "            max_residual = max_residual.max(error);",
            "        assert!(left.is_empty()",
            "        }\n",
        )
        cut(
            t,
            '        eprintln!(\n            "BINS',
            "    Ok(())\n}\n\nfn begin_day",
            "    }\n",
        )
        cut(t, '    for (kind, load) in [("IN", incoming)', "    stock\n}")
        f = kernels / "erosion_continuity.rs"
        cut(
            f,
            "    if REFINEMENT.get()>1 || flux_residual",
            "    if flux_residual > WAVE1_FLUX_CLOSURE_REL_TOL",
        )
        cut(
            f,
            "    let mut peak=0f64;",
            "    Ok(DirectWave1ContinuityState {\n        regions:",
        )
        sub(
            f,
            "stress:[peak*inputs.shrsol_pa,inputs.tcadjf*inputs.shcrit_pa],",
            "stress:[0.;2],",
        )
        assert "eprintln!" not in t.read_text().split("impl Chain {")[1]
    assert all(
        x not in t.read_text()
        for x in [
            "fn shadow(",
            "state.advance::<",
            "self.shifts",
            "LANES",
            "s1_pending",
        ]
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    variant = sys.argv[2]
    assert variant in ["clean", "probe"]
    base.PIN = PIN
    base.patch = lambda src: project(src, variant == "probe")
    base.build(Path(sys.argv[1]).resolve() / variant)

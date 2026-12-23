"""Second archived replay. Track generating OFE and day in the span calculation."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from trial import HERE, PIN, base, sub
from trial import patch as trial


def patch(src):
    trial(src)
    t = src / "erosion/timed.rs"
    f = src.parents[1] / "third_party/openwepp/erosion/erosion_enrichment.rs"
    sub(
        f,
        "const ENRICH_BLEND_LDTOP_MIN: f64 = 1.0e-5;",
        """const ENRICH_BLEND_LDTOP_MIN: f64 = 1.0e-5;
thread_local! {pub(super) static TRACK:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}""",
    )
    sub(
        f,
        "if ldtop <= ENRICH_BLEND_LDTOP_MIN {",
        "if ldtop <= (if TRACK.get() {0.} else {ENRICH_BLEND_LDTOP_MIN}) {",
    )
    sub(
        t,
        "                let (_,mass)=solve(",
        """                enrichment::TRACK.set(name=="span");
                let (_,mass)=solve(""",
    )
    sub(
        t,
        "                let boundary = b.as_mut().unwrap();",
        """                enrichment::TRACK.set(false);
                let boundary = b.as_mut().unwrap();""",
    )
    sub(t, "struct Link {", "struct Link {\n    origins:Load,")
    sub(
        t, "    pending_bins: Ledger,", "    s4_bed:Classes,\n    pending_bins: Ledger,"
    )
    sub(
        t,
        "            pending_bins: Ledger::new(),",
        "            s4_bed:[0.;5],\n            pending_bins: Ledger::new(),",
    )
    sub(
        t,
        "                    opening.append(now.direct",
        "                    opening.origins.mix(&now.origins);\n                    opening.append(now.direct",
    )
    sub(t, "fn sweep(\n", "fn sweep(\n    bed:&mut Classes,\n")
    sub(
        t,
        "            sweep(self.durations[h],",
        "            sweep(&mut state.s4_bed,self.durations[h],",
    )
    sub(
        t,
        "            sweep(\n                dt,\n                source,",
        """            sweep(
                &mut [0.;5],
                dt,
                (source.0,source.1+usize::from(self.midnight)*half),""",
    )
    sub(
        t,
        "            let load = total(link.kg);",
        "            let mut origins=Load::default();\n            let load = total(link.kg);",
    )
    sub(
        t,
        "                       source.1,source.0,boundary.loads.last().unwrap(),stress,frac,fidel,regions);",
        """                       source.1,source.0,boundary.loads.last().unwrap(),stress,frac,fidel,regions);
                    if name=="span" {
                        origins=account(source,&link.origins,scale,theta,boundary.loads[0],*boundary.loads.last().unwrap(),
                            direct==0.,det,frac,fidel,&regions,bed);
                    }""",
    )
    sub(
        t,
        "                out.entry((lane, start))",
        """                transfer(out.entry((lane,start)).or_default(),&origins,early/face);
                out.entry((lane, start))""",
    )
    sub(
        t,
        "                out.entry((lane, start + dt))",
        """                if last>0. {
                    transfer(out.entry((lane,start+dt)).or_default(),&origins,last/face);
                }
                out.entry((lane, start + dt))""",
    )
    sub(t, "    bed:&mut Classes,", "    shifted:bool,bed:&mut Classes,")
    sub(t, "sweep(&mut state.s4_bed,", "sweep(false,&mut state.s4_bed,")
    sub(t, "                &mut [0.;5],", "                true,&mut [0.;5],")
    sub(t, 'if name=="span" {', 'if shifted || name=="span" {')
    with t.open("a") as w:
        w.write((HERE / "origins.rs").read_text())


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

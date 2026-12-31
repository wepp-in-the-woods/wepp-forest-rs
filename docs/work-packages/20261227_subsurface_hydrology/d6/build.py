"""Build two private D6 diagnostic models from the verified surface-thaw tree."""

import shutil
import subprocess
import sys
from pathlib import Path

from panel import HERE, digest

ARCHIVE = Path("/workdir/scratch/forest-d5-thaw.eqITBd")
ROOT = HERE.parents[3]


def sub(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


def replace_span(s, start, end, new):
    a = s.index(start)
    return sub(s, s[a : s.index(end, a + len(start))], new)


def modify_soil(s, stock, sync):
    # Record accepted layer fluxes before redistribution.
    s = sub(
        s,
        "pub struct Column {",
        """pub struct Column {
    pub(super) down:[f64;10],
    pub(super) incoming:[f64;10],
    pub(super) potential:[f64;10],
    pub(super) switched:[u8;10],
    pub(super) rise:[f64;10],""",
    )
    s = sub(
        s,
        "early: [0.;10],",
        "down:[0.;10],incoming:[0.;10],potential:[0.;10],switched:[0;10],rise:[0.;10], early: [0.;10],",
    )
    s = sub(
        s,
        "self.early = [0.;10];",
        "self.early = [0.;10]; self.down=[0.;10];self.potential=[0.;10];self.switched=[0;10];self.rise=[0.;10];self.incoming=[0.;10];",
    )
    if stock:
        code = subprocess.check_output(
            ["git", "show", "6a39076a:src/continuous/soil.rs"], cwd=ROOT, text=True
        )
        old = code[
            code.index("    fn redistribute_excess(") : code.index(
                "\n}\n\n// Forest INFPAR"
            )
        ]
        old = old.replace(
            "pub fn drain_hourly(",
            "pub fn drain_link(\n        &mut self, draw_by_layer: &mut [f64;10],",
        ).replace("        &mut self,\n", "")
        old = (
            s[s.index("    pub fn drain_hourly(") : s.index("    pub fn drain_link(")]
            + old
        )
        old = sub(
            old,
            "                transmissivity += l.lateral_k as Depth",
            """                self.potential[i]=f64::from(l.lateral_k as Depth
                    * ((l.st - l.threshold as Depth)/(l.ul as Depth - l.threshold as Depth)).min(1.)
                    *l.dz as Depth);
                transmissivity += l.lateral_k as Depth""",
        )
        old = sub(
            old,
            "        let mut left = lateral;",
            """        if conducting_depth>0. {
            for x in &mut self.potential {*x *= f64::from(wet_depth/ conducting_depth * 3600. * sin(atan(slope)) as Depth / length as Depth);}
        }
        let mut left = lateral;""",
        )
        old = sub(
            old,
            "            left -= draw;",
            "            draw_by_layer[i]=f64::from(draw); left -= draw;",
        )
        s = replace_span(
            s, "    fn redistribute_excess(", "\n}\n\n// Forest INFPAR", old
        )
        s = replace_span(
            s,
            "            let sep = if hourly && matches!",
            "            if let Some(log)",
            """            self.down[i]=f64::from(sep);
            self.switched[i]=if bottom {4} else { (sat>=0.95) as u8 + 2*((self.layers[i+1].st+self.layers[i+1].ice>=0.95*self.layers[i+1].ul as Depth) as u8) };
""",
        )
    s = sub(
        s,
        "            layer.st = limit;",
        "            self.rise[i]=f64::from(excess); layer.st = limit;",
    )
    if sync:
        s = sub(
            s,
            "    smooth: [bool; 10],",
            """    down:Bin, received:Bin, demand:Bin,
    smooth: [bool; 10],""",
        )
        s = sub(
            s,
            "        b.deep\n",
            """        self.down=b.down;self.incoming=b.received; self.potential=b.demand;
        b.deep
""",
        )
        s = sub(
            s,
            "            c.smooth[i] = integrated &&",
            """            c.smooth[i] = integrated && c.rates[i][3]*dt<=0.5 &&""",
        )
        s = sub(
            s,
            '    assert!(!integrated || courant <= 0.5, "kh dt={courant}");',
            """    if PROBE.with(|p|p.get()) {
        for (j,c) in line.iter().enumerate(){
            for i in 0..c.n {
                let candidate=j>0 && j+1<count && [j-1,j+1].iter().all(|&x|line[x].dz==c.dz && line[x].area==c.area && line[x].rates[i]==c.rates[i]);
                eprintln!("RATE,{j},{i},{},{candidate},{}",c.rates[i][3]*dt,c.smooth[i]);
            }
        }
        std::process::exit(0);
    }
    if line.iter().all(|c|(0..c.n).all(|i|c.source[i]==0. && c.state[i]<=c.rates[i][0])) {return courant;}""",
        )
        s += "\nthread_local!{pub(super) static PROBE:std::cell::Cell<bool>=const{std::cell::Cell::new(false)};}\n"
        s = sub(
            s,
            "                    c.incoming +=",
            "                    c.received[i]+=add[i]; c.incoming +=",
        )
        s = sub(
            s,
            "                c.total[i] += side;",
            """                c.down[i]+=down;
                c.demand[i]+=(kh*w.max(0.)).min(h)*dt;
                c.total[i] += side;""",
        )
    return s


def driver(s, stock, sync):
    if sync:
        s = sub(
            s,
            "let spec=std::fs",
            'soil::PROBE.with(|p|p.set(Path::new("probe").exists())); let spec=std::fs',
        )
        s = sub(s, "    let seepage = c.settle(&b);", "    let seepage = c.settle(&b);")
    else:
        s = sub(
            s,
            "let target_m = distributed.then_some(wave::DISTRIBUTED_SPACING_M);",
            'let target_m=distributed.then_some(std::fs::read_to_string("sync")?.split_whitespace().next().unwrap().parse::<f64>()?);',
        )
    if stock:
        s = replace_span(
            s,
            "        let j=h*STEPS;",
            "        if let Some((y, j, i)) = self.day",
            """        assert!(!self.enabled);
        let frac=f64::from(c.layers[0].dz)/(f64::from(c.layers[0].dz)+f64::from(c.layers[1].dz));
        c.incoming[0]=input/f64::from(self.area)*frac;
        c.incoming[1]=input/f64::from(self.area)-c.incoming[0];
        let seepage=c.percolate(combined)?;
""",
        )
        s = replace_span(
            s,
            "        let mut rows=self.emitted.borrow_mut();",
            "        assert!(\n            (sum",
            "",
        )
        s = s.replace("vec![[0.;10];24*STEPS]", "Vec::new()")
    # Only trace requested events. Other histories need the same numerical operations.
    s = sub(
        s,
        "    let distributed = DISTRIBUTED;",
        """    let distributed = DISTRIBUTED;
    let log_layers=Path::new("layers").exists();""",
    )
    s = replace_span(
        s,
        "            let day=matches!",
        ".then_some((d.year",
        """            let day=(log_layers && matches!((d.year,julian),(1990,103..=104)|(1994,299..=300)|(1996,336..=366)|(1997,1..=7|60..=61)|(1999,55|329)))""",
    )
    s = sub(
        s,
        "            let before_draw: Vec<_> = column.layers.iter().map(|l|l.st).collect();",
        """            let before_draw:[Depth;10]=std::array::from_fn(|i|column.layers.get(i).map_or(0.,|l|l.st));""",
    )
    s = sub(
        s,
        '            {\n                use std::fmt::Write;\n                let mut row = format!("ROOT,',
        '            if day.is_some(){\n                use std::fmt::Write;\n                let mut row = format!("ROOT,',
    )
    s = sub(
        s,
        'eprint!("F,{y}',
        """eprint!("X,{y},{j},{i},{h}");
            for k in 0..c.layers.len(){eprint!(",{},{},{},{},{}",c.down[k],c.incoming[k],c.potential[k],c.rise[k],c.switched[k]);}
            eprintln!();
            eprint!("F,{y}""",
    )
    s = sub(
        s,
        "            annual_state.carry = water.carry.into();",
        """            if final_marker(d.year,julian){eprintln!("YEAR,{},{}",d.year,index+1);}
            annual_state.carry = water.carry.into();""".replace(
            "final_marker(d.year,julian)", "index==0 && julian==1"
        ),
    )
    return s


def build(w, arm):
    stock = arm == "legacy"
    assert stock or arm == "candidate"
    m = w / arm / "model"
    for line in (HERE.parent / "d5_thaw/sources.sha256").read_text().splitlines():
        sha, file = line.split()
        assert digest(ARCHIVE / file) == sha
    shutil.copytree(ARCHIVE / "model", m)
    c = m / "src/continuous"
    for module in ["driver", "soil", "scheduled", "coupled_soil"]:
        sync = module in ["scheduled", "coupled_soil"]
        if stock and sync:
            continue
        f = c / (module + ".rs")
        func = modify_soil if module.endswith("soil") else driver
        f.write_text(func(f.read_text(), stock, sync))
    if stock:
        f = c / "mod.rs"
        f.write_text(
            f.read_text()
            .replace('#[path="scheduled.rs"] ', "")
            .replace('#[path="coupled_soil.rs"] ', "")
        )
    with (m.parent / "build.log").open("w") as f:
        subprocess.run(
            ["cargo", "build", "--offline", "--locked", "--release", "-j", "8"],
            cwd=m,
            stderr=f,
            stdout=f,
            check=True,
        )
    print(arm, digest(m / "target/release/wepp-forest-rs"))


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2])

"""Exercise the new function inside the existing D5 activation and competition suites."""

import csv
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
pkg = here.parent
work = Path(sys.argv[1]).resolve()
for trial in ["bounds", "stress"]:
    s = (
        pkg / ("d5_spatial" if trial == "bounds" else "d5_integrated") / (trial + ".rs")
    ).read_text()
    s = s[s.index("fn ") :]
    if trial == "bounds":
        start = s.index("        let p = if method")
        end = s.index("        let end =", start)
        s = (
            s[:start]
            + """        let law=BinLaw{dt,kv:0.,kh:1.,vertical:0.,horizontal:100.};
        let incoming=rain+q/dt;
        let next=check(law,[left,x,right],rain+q/dt,method).1;
        let k=1.;
"""
            + s[end:]
        )
    else:
        start = s.index("                                let (v, s) = if method")
        end = s.index("                                let y =", start)
        s = (
            s[:start]
            + """                                let (v,s)=check(law,xs,source+q/dt,method);
"""
            + s[end:]
        )
    prefix = "".join(
        f'include!("{p}");\n'
        for p in (
            pkg / "d4/loss.rs",
            pkg / "d5_integrated/integral.rs",
            here / "face.rs",
        )
    )
    src = work / (trial + ".rs")
    src.write_text(
        prefix
        + """
fn check(law:BinLaw,x:[f64;3],input:f64,m:u32)->(f64,f64){
    let p=x.map(|w|Point{w,area:1.,k:law.kh,cap:law.horizontal});
    law.face(p,input,f64::INFINITY,[Scheme::Exact,Scheme::Flux,Scheme::Balanced][m as usize])
}
"""
        + s.replace("|| method == 0", "")
    )
    subprocess.run(
        ["rustc", "--edition=2024", "-O", src, "-o", work / trial], check=True
    )
    with (work / (trial + ".csv")).open("w") as f:
        subprocess.run([work / trial], check=True, stdout=f, stderr=subprocess.DEVNULL)
    with (work / (trial + ".csv")).open() as f:
        rows = list(csv.DictReader(f))
    for i in range(3):
        group = [r for r in rows if int(next(iter(r.values()))) == i]
        print(trial, i, len(group), sum(r["failed"] == "true" for r in group))

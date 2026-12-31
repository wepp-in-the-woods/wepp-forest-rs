"""Install the verified discharge calculation inside the experimental synchronized sweep."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from build import ARCHIVE, driver, modify_soil, replace_span, sub
from geometry import stage
from panel import digest


def install(s):
    s = sub(
        s,
        "pub(super) fn sweep(",
        (HERE.parent / "d6_face/face.rs").read_text()
        + """
impl Batch {
    fn point(&self,i:usize,state:f64)->Point {
        let [guard,_,_,k,_,cap]=self.rates[i];
        Point{w:state-guard,area:self.area,k,cap}
    }
}
pub(super) fn sweep(""",
    )
    s = sub(
        s,
        "steps: usize, integrated: bool) -> f64",
        "steps: usize, integrated: bool, flux:bool) -> f64",
    )
    s = replace_span(
        s,
        "            let same = |b: &Batch|",
        "        }\n    }\n    if PROBE",
        """            let ok=|b:&Batch| b.dz==c.dz && if flux {b.rates[i][3]>0.} else {b.area==c.area && b.rates[i]==c.rates[i]};
            let k=c.rates[i][3];
            let allowed=if flux {k>0. && k*dt<1.}else{k*dt<=0.5};
            c.smooth[i]=integrated && allowed && x>0 && x+1<count && ok(left[x-1]) && ok(right[0]);
""",
    )
    s = sub(
        s,
        "            let (c,right) = line[x..].split_first_mut().unwrap();",
        """            let (left,rest)=line.split_at_mut(x);
            let (c,right) = rest.split_first_mut().unwrap();""",
    )
    s = sub(
        s,
        "                let (q,r) = if c.smooth[i] {",
        """                let (q,r) = if c.smooth[i] && flux {
                    let stencil=[left[x-1].point(i,upstream[i]),c.point(i,opening[i]),right[0].point(i,right[0].state[i])];
                    BinLaw{dt,kv,kh,vertical:caps[i],horizontal:h}.face(stencil,recharge,limit-opening[i],Scheme::Flux)
                } else if c.smooth[i] {""",
    )
    return s


def main(w):
    for line in (HERE.parent / "d5_thaw/sources.sha256").read_text().splitlines():
        sha, file = line.split()
        assert digest(ARCHIVE / file) == sha
    m = w / "candidate/model"
    shutil.copytree(ARCHIVE / "model", m)
    folder = m / "src/continuous"
    soil = folder / "coupled_soil.rs"
    assert (
        digest(soil)
        == "201f676a51737d49a24dfb3aa0d74e9dc92323cd95f824571b0d2599be7ff8b1"
    )
    soil.write_text(install(modify_soil(soil.read_text(), False, True)))
    schedule = folder / "scheduled.rs"
    s = driver(schedule.read_text(), False, True)
    s = sub(
        s,
        "    let mut max_courant=0_f64;",
        """    let flux=Path::new("discharge").exists();
    eprintln!("DISCHARGE,{flux}");
    let mut max_courant=0_f64;""",
    )
    s = sub(
        s,
        "soil::sweep(&mut line,steps,integrated)",
        "soil::sweep(&mut line,steps,integrated,flux)",
    )
    schedule.write_text(s)
    for path in (soil, schedule):
        print(path.name, digest(path))
    with (m.parent / "build.log").open("x") as f:
        subprocess.run(
            ["cargo", "build", "--offline", "--locked", "--release", "-j", "8"],
            cwd=m,
            stdout=f,
            stderr=f,
            check=True,
        )
    stage(w)
    print(digest(m / "target/release/wepp-forest-rs"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

"""Build isolated vertical variations of archived Room. No runtime selectors."""

import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from contacts import RULES
from observe import FIELD, SURFACE, cases, source
from panel import launch


def selected():
    return [
        r
        for r in cases()
        if (r["hill"] == "1" and r["soil_cells"] == "40" and r["target"] != "2")
        or (r["hill"] != "1" and r["target"] != "1")
    ]


def replace(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)


def patch(root, rule):
    soil = root / "src/continuous/soil.rs"
    lines = soil.read_text()
    # Also record the two realized fluxes on the first affected identical state.
    lines = replace(
        lines,
        "pub struct Column {",
        "pub struct Column {\n    pub stamp:(i32,i32,usize,usize),\n    seen:bool,",
    )
    lines = replace(
        lines,
        "            geom: 0.,",
        "            stamp:(0,0,0,0), seen:false, geom: 0.,",
    )
    lower = "self.layers[i+1].st + self.layers[i+1].ice >= 0.95*self.layers[i+1].ul as Depth"
    switch = {
        "donor": "sat >= 0.95",
        "receiver": lower,
        "power": "false",
        "series": "false",
    }[rule]
    material = (
        """
                    let k2=lower.frost_k as Depth;
                    let a=l.dz as Depth;
                    let b=lower.dz as Depth;
                    let contact=if k>0. && k2>0. {
                        (a+b)/(a/k+b/k2)
                    } else {0.};
"""
        if rule == "series"
        else "                    let contact=k;"
    )
    lines = replace(
        lines,
        "                    (3600. * fx * k).min((lower.ul as Depth - lower.ice - lower.st).max(0.))",
        material
        + """
                    let room=(lower.ul as Depth - lower.ice - lower.st).max(0.);
                    let factor=if SWITCH {1.} else {
                        (f64::from(sat.min(1.)).powf(f64::from(l.hk)) as Depth).max(0.002)
                    };
                    let v=(3600.*factor*contact).min(room);
                    if !self.seen {
                        let old=(3600.*fx*k).min(room);
                        let left=lateral_share(l,self.geom,old).min(vv);
                        let right=lateral_share(l,self.geom,v).min(vv);
                        let q0=old.min(vv-left);
                        let q1=v.min(vv-right);
                        if q0!=q1 || left!=right {
                            let (y,j,o,h)=self.stamp;
                            eprintln!("FIRST,{y},{j},{o},{h},{i},{},{},{},{},{},{},{q0},{q1},{left},{right}",
                                l.st,l.ice,l.ul,lower.st,lower.ice,lower.ul);
                            self.seen=true;
                        }
                    }
                    v""".replace("SWITCH", switch),
    )
    soil.write_text(lines)
    driver = root / "src/continuous/driver.rs"
    code = driver.read_text()
    for var in ("h", "hour"):
        marker = f"deep += link.receive({var},column,"
        code = replace(
            code,
            marker,
            f"column.stamp=(d.year as i32,julian as i32,index+1,{var}+1);\n                    "
            + marker,
        )
    # Keep ROOT and the original event observations. All published fields are unchanged.
    driver.write_text(code)


def build(job):
    dest, rule, t = job
    model = dest / f"{rule}-{t}" / "model"
    shutil.copytree((SURFACE if t == 1 else FIELD) / "model", model)
    patch(model, rule)
    with (model.parent / "build.log").open("w") as f:
        subprocess.run(
            ["cargo", "build", "--release", "--locked", "-j", "5"],
            cwd=model,
            stdout=f,
            stderr=f,
            check=True,
        )
    binary = model / "target/release/wepp-forest-rs"
    print(binary, hashlib.sha256(binary.read_bytes()).hexdigest(), flush=True)
    return (rule, t), binary


def execute(job):
    dest, r, binary = job
    h = int(r["hill"])
    dest.mkdir()
    for name in ("runs", "trial", "study-arm", "inflow"):
        (dest / name).symlink_to(source(r) / name)
    try:
        launch((0, binary, dest, h, None))
    except subprocess.CalledProcessError:
        print("FAILED", dest, flush=True)
        return False
    if r["mode"] == "D":
        with (dest / f"{h}.err").open() as f:
            assert f" target_m={r['target']} " in f.readline()
    return True


def main(work):
    jobs = [(work, rule, t) for t in [1, 2] for rule in RULES[1:]]
    with ThreadPoolExecutor(8) as pool:
        binaries = dict(pool.map(build, jobs))
    runs = []
    for r in selected():
        t = 1 if r["target"] == "1" else 2
        for rule in RULES[1:]:
            binary = binaries[rule, t]
            runs.append((binary.parents[3] / r["run"], r, binary))
    with ThreadPoolExecutor(32) as pool:
        passed = list(pool.map(execute, runs))
    print(sum(passed), len(passed), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

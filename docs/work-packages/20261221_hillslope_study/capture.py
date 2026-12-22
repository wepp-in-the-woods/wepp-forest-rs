"""Obtain physical inputs from unshortened, instrumented W06 histories."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_architecture"))
from bench import execute
from build import change
from work import compare


def rebuild(root, name):
    folder = root / "fixed-src"
    subprocess.run(
        ["cargo", "build", "--release", "--locked", "--target-dir", "target"],
        cwd=folder,
        check=True,
    )
    shutil.copy(folder / "target/release/wepp-forest-rs", root / name)


def capture(root):
    src = root / "fixed-src/src/continuous"
    for rel in (
        "src/continuous/erosion/timed.rs",
        "src/continuous/hourly.rs",
        "third_party/openwepp/erosion/erosion_operands.rs",
    ):
        (root / "fixed-src" / rel).write_bytes(
            subprocess.check_output(
                ["git", "show", f"716195208cb3180badb45b9b36b46099d9d30dee:{rel}"]
            )
        )
    hourly = src / "hourly.rs"
    change(
        hourly,
        "pub water_steps: usize,",
        "pub water_steps: usize, pub hydraulic: Option<Plane>,",
    )
    change(
        hourly,
        "let mut history = History {\n            area_m2: area,",
        "let mut history = History {hydraulic:Some(plane), area_m2: area,",
    )
    timed = src / "erosion/timed.rs"
    change(
        timed,
        "let (balance, load) = state.advance(",
        """
        if matches!(source,(1,1902)|(5,1901)|(2,1328)) && count==1 {
            if let Some(hyd)=history.hydraulic {
               let c=&p.cover;
               eprintln!("GEOM {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}",
                 source.0,source.1,f64::from(hyd.length),p.area,p.width,f64::from(hyd.alpha),p.critical,p.kr,
                 p.spacing,width,*top_width,c.rilcov,c.canhgt_m,c.hmax_m,c.flivmx,
                 hyd.ks,hyd.suction,hyd.depression,hyd.percolation,grade,p.temporary,accepted);
               eprintln!("PART {} {:?} {}",p.sand,p.particles, f64::from(width));
               for point in &plane.points {eprintln!("BREAK {} {}",point.xinput,point.slpinp);}
            }
        }
        let (balance, load) = state.advance(""",
    )
    rebuild(root, "inputs")
    for idx in [925, 1143, 1641]:
        d = root / "hist" / str(idx)
        result = execute(root, d / "inputs", idx, "inputs")
        print(idx, result, flush=True)
        assert result[-1]
        compare(d / "fixed", d / "inputs")
        for line in (d / "inputs/log").read_text().splitlines():
            if line.startswith(("GEOM ", "BREAK ", "PART ")):
                print(idx, line, flush=True)


if __name__ == "__main__":
    capture(Path(sys.argv[1]).resolve())

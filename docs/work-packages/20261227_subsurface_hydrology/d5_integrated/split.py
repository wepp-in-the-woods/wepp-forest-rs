"""Classify which reconstructed faces change the matched December result."""

import ctypes
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from build import OLD, replace

sys.path.insert(0, str(OLD))
from isolate import get, one, save


def build(w):
    path = w / "src/replay.rs"
    code = replace(
        path.read_text(),
        "let mut entered =",
        "let mut count=[[0u64;4];6]; let mut adjustment=[[0.;4];6]; let mut entered =",
    )
    code = replace(
        code,
        "let (q,r)=law.integrated(stencil,supply[z]+down/dt,room[z]-s[z]);",
        """
    let input=supply[z]+down/dt;
    let base=law.solve(stencil[1],input,law.kh);
    let trial=law.integrated(stencil,input,room[z]-s[z]);
    let starts=|x:f64| x<=0. && x+input*dt>0.;
    let class=if starts(stencil[1]) {0} else if starts(stencil[0]) || starts(stencil[2]) {1}
        else if stencil.iter().any(|x| *x<=0.) {2} else {3};
    if time<16*24 && trial.1!=base.1 {
        count[z][class]+=1;
        adjustment[z][class]+=(trial.1-base.1).abs();
    }
    let use_trial=match variant {
        0=>true, 1=>class==0, 2=>class!=0, 3=>class==3, 4=>z==2, 5=>z>2, 6=>z<2, _=>false
    };
    let (q,r)=if use_trial{trial}else{base};""",
    )
    code = replace(
        code,
        "let inputs = unsafe",
        "let variant=method; let method=1; let inputs = unsafe",
    )
    code = (
        code.rstrip()[:-1]
        + """
    if variant==0 {
        for i in 0..6 {
            for c in 0..4 {
                eprintln!("{n},{i},{c},{},{}",count[i][c],adjustment[i][c]*1000./n as f64);
            }
        }
    }
}
"""
    )
    src = path.with_name("partition.rs")
    src.write_text(code)
    subprocess.run(
        [
            "rustc",
            "--edition",
            "2024",
            "-O",
            "--crate-type",
            "cdylib",
            src,
            "-o",
            w / "partition.so",
        ],
        check=True,
    )


def main(w):
    build(w)
    fn = ctypes.CDLL(str(w / "partition.so")).replay
    fn.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_size_t] * 3 + [ctypes.c_uint] * 2
    fn.restype = None
    archive = get(w.parent, 80)
    rows = []
    print("n,z,class,changes,absolute_mm", file=sys.stderr, flush=True)
    for n in [40, 80, 160, 320]:
        for variant in range(8):

            def kernel(*args, v=variant):
                fn(*args[:-1], v)

            cases = list(one(kernel, archive, 80, n, 15, 3, 1, 8))
            rows.extend(
                dict(
                    variant=variant,
                    **{
                        k: v for k, v in case.items() if k not in ["elapsed", "limited"]
                    },
                )
                for case in cases
            )
    save(w, "partition", rows)
    p = pd.read_csv(w / "partition.csv")
    m = pd.read_csv(w / "matched.csv").query(
        'start=="1996-12-16" and mode==3 and steps==8 and n<=320'
    )
    for v, j in [(0, 1), (7, 0)]:
        a = p[p.variant == v].drop(columns="variant").sort_values(["n", "window"])
        b = (
            m[m.limited == j]
            .drop(columns=["limited", "elapsed"])
            .sort_values(["n", "window"])
        )
        pd.testing.assert_frame_equal(
            a.reset_index(drop=True), b.reset_index(drop=True), check_exact=True
        )
    assert np.isfinite(p.lateral).all()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

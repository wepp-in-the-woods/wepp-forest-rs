"""Re-run the matched prescribed-input D5 benchmark with the new face."""

import ctypes
import hashlib
import subprocess
import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
pkg = here.parent
sys.path[:0] = [str(pkg / "d5_integrated"), str(pkg / "d5_spatial")]
from build import block, main
from isolate import get, one

work = Path(sys.argv[1]).resolve()
archive = Path("/workdir/scratch/forest-d5-spatial.oYEka5")
for line in (pkg / "d5_integrated/inputs.sha256").read_text().splitlines():
    sha, file = line.split()
    if file.endswith("80.npz"):
        assert hashlib.sha256((archive / file).read_bytes()).hexdigest() == sha
out = work / "december"
out.mkdir()
main(out)
src = out / "src/replay.rs"
s = block(
    src.read_text(),
    "                    let same=",
    "                    let change = (supply",
    """
                    let point=|j:usize|Point{area:1.,w:starting[j][z]-rows[j][1][z],k:rows[j][4][z],cap:rows[j][6][z]};
                    let stencil=[point(i.saturating_sub(1)),point(i),point((i+1).min(n-1))];
                    let law=BinLaw{dt,kv:kv[z],kh:kh[z],vertical:caps[z],horizontal:h[z]};
                    let (q,r)=law.face(stencil,supply[z]+down/dt,room[z]-s[z],
                        [Scheme::Cascade,Scheme::Flux,Scheme::Balanced][method as usize]);
""",
)
src.write_text(f'include!("{here}/face.rs");\n' + s)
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
        out / "trial.so",
    ],
    check=True,
)
kernel = ctypes.CDLL(str(out / "trial.so")).replay
kernel.argtypes = [ctypes.c_void_p] * 2 + [ctypes.c_size_t] * 3 + [ctypes.c_uint] * 2
kernel.restype = None
series = get(archive, 80)
rows = [
    r
    for n in [40, 80, 160, 320]
    for m in range(3)
    for r in one(kernel, series, 80, n, 15, 3, m, 8)
]
df = pd.DataFrame(rows).drop(columns=["elapsed"])
print(df[["n", "limited", "window", "lateral", "returned"]])
df.to_csv(work / "december.csv", index=False, float_format="%.12g")

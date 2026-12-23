"""Run the archived November observer and verify every traced hillslope pass."""

import subprocess
import sys
from pathlib import Path

import pandas as pd
from replay import HERE, MODES, digest

sys.path.insert(0, str(HERE.parent))
from event import read_hours, site

archive, work, dest = [Path(s).resolve() for s in sys.argv[1:]]
observer = archive / "drainage/event/tracer/target/release/wepp-forest-rs"
folder = work / "trace"
folder.mkdir(exist_ok=True)
traces = []
for h in (417, 572):
    traces.append(site(archive / "drainage", "D", "distributed", h))
    for mode in MODES:
        case = work / "full" / mode
        out = folder / f"{mode}-{h}"
        log = out.with_suffix(".log")
        if not out.exists():
            with log.open("wb") as f:
                subprocess.run(
                    [
                        observer,
                        "hillslopes",
                        out,
                        case / f"runs/p{h}.run.toml",
                        "--threads",
                        "1",
                    ],
                    check=True,
                    stdout=f,
                    stderr=f,
                )
        assert digest(out / f"H{h}.hbp") == digest(case / f"hills/{h}/H{h}.hbp")
        traces.append(read_hours(log, mode, h))
z = pd.concat(traces)
data = z.groupby(["hill", "model", "date", "ofe"], sort=False)
table = data[["input", "returned", "above", "base"]].sum()
table["bottom_open"] = data.opening.first()
table["bottom_close"] = data.closing.last()
table["max_residual"] = data.max_residual.max()
table.to_csv(dest / "trace.csv", float_format="%.12g")

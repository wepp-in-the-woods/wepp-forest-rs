"""Reset soil water to the original trajectory before every comparison."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from analyze_timing import census, codes, read, save, work
from replay_timing import ENV


def match(hill):
    orig = hill / "baseline"
    key = orig.relative_to(work / "legacy")
    out = work / "matched" / key
    out.mkdir(exist_ok=True, parents=True)
    env = dict(
        ENV,
        TIMING="legacy",
        MATCHED=str(out / "matched.bin"),
        OBSERVE=str(out / "daily.bin"),
    )
    env.pop("START", None)
    with (out / "events.csv").open("wb") as log:
        subprocess.run(
            [
                work / "target/release/wepp-forest-rs",
                "run",
                f"p{hill.name[1:]}.run",
                "--output",
                "daily",
            ],
            cwd=census / "cases" / key / "runs",
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=log,
            check=True,
        )
    for name in ["events.csv", "daily.bin"]:
        assert (out / name).read_bytes() == (orig / name).read_bytes()
    a = np.fromfile(out / "matched.bin", dtype="<f4").reshape(-1, 4)
    b = read(orig)
    i = b["released"] > 0
    assert np.array_equal(a[:, 0] * 1000 + a[:, 1], codes[i])
    return pd.DataFrame(
        {
            "scenario": hill.parent.name,
            "hill": int(hill.name[1:]),
            "date": codes[i],
            "release": b["released"][i] * 1000,
            "legacy": b["ret"][i] * 1000,
            "trial": a[:, 2].astype(float) * 1000,
            "peak": b["hours"][i].max(axis=1).astype(float) * 1000,
            "trial_peak": a[:, 3].astype(float) * 1000,
            "storm": b["storm"][i] * 1000,
        }
    )


with ThreadPoolExecutor(int(sys.argv[3])) as pool:
    hills = sorted(p.parent for p in (work / "legacy").glob("*/*/cover-plus"))
    assert len(hills) == 264
    data = pd.concat(pool.map(match, hills), ignore_index=True)
rows = []
for sc, f in data.groupby("scenario"):
    for name, g in [
        ("all", f),
        ("return", f[f.legacy > 0]),
        ("pure", f[(f.storm == 0) & (f.legacy > 0)]),
    ]:
        dp = g.trial_peak - g.peak
        dv = g.trial - g.legacy
        loc = dp.abs().idxmax()
        rows.append(
            {
                "scenario": sc,
                "subset": name,
                "n": len(g),
                "lower": (dp < 0).sum(),
                "higher": (dp > 0).sum(),
                "ties": (dp == 0).sum(),
                "gained": ((g.legacy == 0) & (g.trial > 0)).sum(),
                "lost": ((g.legacy > 0) & (g.trial == 0)).sum(),
                "median_dpeak_mm_h": dp.median(),
                "median_abs_dvolume_mm": dv.abs().median(),
                "max_abs_dvolume_mm": dv.abs().max(),
                "hill": g.hill[loc],
                "date": g.date[loc],
                "max_abs_dpeak_mm_h": dp.abs().max(),
                "peak_mm_h": g.peak[loc],
                "trial_peak_mm_h": g.trial_peak[loc],
            }
        )
save(work, "matched", rows)

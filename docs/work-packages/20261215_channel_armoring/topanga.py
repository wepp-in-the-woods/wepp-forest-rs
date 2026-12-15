"""Independent behavior checks on both Topanga land covers. No fitting."""

import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from cases import HERE, label, run

sys.path.insert(0, str(HERE.parent / "20261214_topanga"))
from replay import HILLS, SCENARIOS, stage

work = Path(sys.argv[1]).resolve()
exe = HERE.parents[2] / "target/release/wepp-forest-rs"
project = Path("/wc1/runs/ha/hand-to-mouth-drought")


def prepare(site):
    root = work / site
    stage(project / SCENARIOS[site] / "wepp/runs", root)
    print(
        site,
        hashlib.sha256((root / "inputs.sha256").read_bytes()).hexdigest(),
        flush=True,
    )
    (root / "output").mkdir()

    def hill(i):
        with (root / f"output/H{i}.hbp").open("wb") as f:
            subprocess.run(
                [exe, "write-pass", root / f"runs/p{i}.run", str(i)],
                stdout=f,
                check=True,
            )

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(hill, HILLS))
    subprocess.run(
        [exe, "watershed", root / "runs/pw0.run", root / "routed", "--threads", "2"],
        check=True,
    )


def compare(site, alpha):
    case = label(alpha)
    root = work / site
    run(work, site, case, alpha, root / "runs/pw0.run")
    path = work / (site + "_" + case)
    base = pd.read_csv(root / "routed/water_events.csv")
    test = pd.read_csv(path / "water_events.csv")
    dates = pd.date_range("1980-01-01", "2024-12-31")
    assert len(test) == len(dates)
    np.testing.assert_array_equal(test.year, dates.year)
    np.testing.assert_array_equal(test.day, dates.dayofyear)
    assert test[["volume_m3", "peak_m3_s"]].equals(base[["volume_m3", "peak_m3_s"]])
    m = np.fromfile(str(path) + ".bin", dtype="<f8").reshape(len(test), 14)
    assert np.isfinite(m).all() and (m[:, :6] >= 0).all() and (m[:, 7:] >= 0).all()
    change = (test.outlet_sediment_kg - base.outlet_sediment_kg).abs().idxmax()
    return {
        "site": site,
        "alpha": alpha,
        "volume_m3": m[:, 8].sum(),
        "hill_kg": m[:, 2].sum(),
        "det_kg": m[:, 3].sum(),
        "dep_kg": m[:, 4].sum(),
        "export_kg": m[:, 7].sum(),
        "max_day": dates[change].date(),
        "base_day_kg": base.outlet_sediment_kg[change],
        "case_day_kg": test.outlet_sediment_kg[change],
        "class_error_kg": m[:, 5].max(),
        "network_error_kg": np.abs(
            m[:, 2] + m[:, 3] - m[:, 4] + m[:, 6] - m[:, 7]
        ).max(),
    }


if "--staged" not in sys.argv:
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(prepare, SCENARIOS))
with ThreadPoolExecutor(6) as pool:
    jobs = [pool.submit(compare, s, a) for s in SCENARIOS for a in [0, 0.25, 4]]
    pd.DataFrame([j.result() for j in jobs]).to_csv(
        work / "report/topanga.csv", index=False, float_format="%.12g"
    )

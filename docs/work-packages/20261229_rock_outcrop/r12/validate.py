"""Verify full daily histories, individual class limits and accepted transfers."""

import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from hills import HERE, R4, sha

x = Path(os.environ["X"])
archive = Path(os.environ["D"])
ref = pd.read_csv(R4 / "handoff.csv.gz").set_index(["arm", "hill"])
cohort = pd.read_csv(HERE.parent / "r1/results/decks.csv").set_index("hill")
prior = {
    a: pd.read_csv(HERE.parent / f"r1/results/histories_{a}.csv").set_index("hill")
    for a in ("A", "B")
}
old = pd.read_csv(HERE.parent / "r8/results.csv").query("case=='D0'").set_index("hill")
PAT = r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+)"


def verify(pair):
    arm, i = pair
    d = x / arm / str(i)
    actual = sha(d / "pass.hbp")
    assert actual == (d / "ok").read_text().strip()
    info = {
        "model": arm,
        "hill": i,
        "cohort": i in cohort.index,
        "source": d.resolve().parent.name,
        "hbp": actual,
    }
    if arm in ("A", "B", "M", "D0"):
        r = ref.loc[arm, i]
        if arm != "D0":
            assert actual == r.hbp, (arm, i, actual, r.hbp)
        if i in cohort.index and arm in ("A", "B"):
            assert not d.is_symlink()
            assert (
                sha(d / f"p{i}.sol")
                == cohort.loc[i, "control_sha256" if arm == "A" else "spatial_sha256"]
            )
            assert prior[arm].loc[i, "hbp_sha256"] == actual
        if arm == "D0":
            before = archive / r.source / str(i) / "pass.hbp"
            assert sha(before) == r.hbp
            args = [x / "verify", str(i), d / "pass.hbp", before]
            row = subprocess.check_output(args, text=True).strip().split(",")
            assert row[:4] == [str(i), "8766", "0", "0"], (i, row)
            if i in old.index:
                assert actual == old.loc[i, "sha256"]
    text = (d / "log").read_text()
    for key, days, drift, peak, bound in re.findall(PAT, text):
        assert int(days) == 8766 and abs(float(peak)) <= float(bound), (
            d,
            key,
            peak,
            bound,
        )
        info[key + "_max_m3"] = abs(float(peak))
        info[key + "_drift_m3"] = float(drift)
    for k in ("surface", "soil", "link", "hill", "lateral"):
        assert k + "_max_m3" in info, (arm, i, k)
    wall, u, s, rss = map(float, (d / "time").read_text().split(","))
    info.update(wall_s=wall, cpu_s=u + s, peak_KiB=int(rss))
    return info


if __name__ == "__main__":
    assert __debug__
    for a in sys.argv[1:]:
        with ThreadPoolExecutor(max_workers=5) as pool:
            data = list(pool.map(verify, [(a, i) for i in range(1, 865)]))
        frame = pd.DataFrame(data)
        frame.to_csv(x / f"{a}.csv", index=False)
        print(a, len(frame), frame.cohort.sum(), frame.hill_max_m3.max(), flush=True)

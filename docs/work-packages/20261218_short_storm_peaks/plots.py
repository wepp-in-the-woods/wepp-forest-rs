"""Score the final WET step against measured plot runoff at the observed support."""
from collections import Counter
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
LENGTH = 6.1  # m from the USDA WGRS protocol
TRACER = 3.2  # m from tracer application to flume
MM_H = 3_600_000  # mm/h per m/s
DIGEST = "6db82e5c484e99f1663e9b0e7259572be97a7c99e12a928db204403b7a23c9d9"


def prepare(g):
    if not (g["Run-on"] == "0").all():
        return "runon_or_unknown"
    t, p, q, v = (g[k].to_numpy(float) for k in
                  ("Time", "Precipitation", "Runoff", "Velocity mean"))
    if not np.isfinite([t, p]).all() or t[0] != 0 or not (np.diff(t) > 0).all():
        return "clock_or_forcing"
    changes = np.flatnonzero(np.diff(p)) + 1
    if len(changes) < 2 or p[-1] != 0:
        return "no_terminal_step"
    start, stop = changes[-2:]
    previous = changes[-3] if len(changes) > 2 else 0
    if not 0 < p[start-1] < p[start] or stop == len(t)-1 or stop == start+1:
        return "no_sampled_rise_and_recession"
    prior = np.flatnonzero(np.isfinite(v[previous:start]) & (v[previous:start] > 0))
    if not len(prior):
        return "no_prior_velocity"
    i = previous + prior[-1]
    if not 0 < q[i] <= p[i]:
        return "invalid_prior_flow"
    if not (np.isfinite(q[start:]) & (q[start:] >= 0)).all():
        return "missing_response"
    # Under steady, uniform excess r, v(x) = alpha^(2/3) (r x)^(1/3).
    # Integrate 1/v over the measured tracer path to infer alpha.
    r = q[i] / MM_H
    factor = 1.5 * (LENGTH**(2/3) - (LENGTH-TRACER)**(2/3)) / TRACER
    alpha = (v[i]*factor)**1.5 / np.sqrt(r)
    ks = (p[i] - q[i]) / MM_H
    times = 60 * (t[start:] - t[start])
    wet = times[stop-start]
    forcing = (LENGTH, alpha, ks, r, p[start]/MM_H, wet, times[-1])
    return forcing, times, q[start:], t[i], t[start]


def solve(cases):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for file in ("infiltration.rs", "event/ponding.rs", "continuous/wave.rs"):
            shutil.copyfile(Path("src") / file, root / Path(file).name)
        with (root / "wave.rs").open("ab") as f:
            f.write(b"\n" + (HERE / "plot.rs").read_bytes())
        (root / "main.rs").write_text(
            "mod infiltration; pub mod ponding; mod event { pub use crate::ponding; } "
            "mod wave; fn main() { wave::replay(); }")
        subprocess.run(["rustc", "--edition", "2024", "-O", "-A", "dead_code", "main.rs"],
                       cwd=root, check=True)
        inputs = "".join(" ".join(map(str, case[0])) + "\n" for _, case in cases)
        data = subprocess.check_output([root / "main"], input=inputs, text=True)
    for line in data.splitlines():
        yield np.fromstring(line, sep=" ").reshape(-1, 2).T


def regroup(at, cumulative, step, t):
    """Export constant bin means, then average over irregular sample intervals."""
    edges = np.r_[np.arange(0, t[-1], step), t[-1]]
    bins = 3600 * np.diff(np.interp(edges, at, cumulative)) / np.diff(edges)
    means = []
    for a, b in zip(t[:-1], t[1:]):
        first = np.searchsorted(edges, a, side="right") - 1
        end = np.searchsorted(edges, b)
        if end == first + 1:
            # Preserve exact ties among samples within a single export bin.
            means.append(bins[first])
        else:
            widths = np.diff(np.r_[a, edges[first+1:end], b])
            means.append(np.average(bins[first:end], weights=widths))
    return np.array(means)


def score(key, case, curve):
    forcing, t, q, tracer, onset = case
    at, cumulative = curve
    assert at[0] == 0 and at[-1] == t[-1] and (np.diff(at) > 0).all()
    assert np.isfinite(cumulative).all() and (np.diff(cumulative) >= 0).all()
    row = dict(zip(["site", "condition", "plot", "year", "month", "day"], key))
    row.update(tracer_min=tracer, onset_min=onset, rain_s=forcing[-2],
               sample_count=len(t), min_gap_s=np.diff(t).min())

    dt = np.diff(t)
    observed = (q[:-1] + q[1:]) / 2
    # The published runoff samples in the retained records are whole mm/h.
    assert np.array_equal(q, np.rint(q))

    def add(label, rates):
        mass = rates * dt
        row[label+"_mm_h"] = rates.max()
        row[label+"_s"] = t[rates.argmax()+1] if rates.max() else np.nan
        # Trapezoidal interval means have a half-unit reporting increment.
        rounded = np.rint(2 * rates) / 2
        row[label+"_rounded_s"] = t[rounded.argmax()+1] if rounded.max() else np.nan
        row[label+"_centroid_s"] = (np.average((t[1:]+t[:-1])/2, weights=mass)
                                    if mass.sum() else np.nan)
        row[label+"_mm"] = mass.sum() / 3600
        row[label+"_mae_mm_h"] = np.average(abs(rates-observed), weights=dt)

    row["obs_peak_intervals"] = (observed == observed.max()).sum()
    add("obs", observed)
    for step in (600, 10):
        label = f"dt{step}"
        add(label, regroup(at, cumulative, step, t))
        # Allow for reordering the nonnegative increments at both grids.
        terms = len(at) + len(t) + int(np.ceil(t[-1] / step))
        assert abs(row[label+"_mm"] - cumulative[-1]) <= terms*np.finfo(float).eps*cumulative[-1]
    return row


def main(source, destination):
    if hashlib.sha256(source.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("expected USDA file 43727238, corrected November 2017")
    data = pd.read_csv(source, encoding="latin1")
    data.columns = data.columns.str.strip()
    data["Condition"] = data.Condition.str.strip()
    cases, skipped = [], Counter()
    keys = ["Site ID", "Condition", "Plot number", "Year", "Month", "Day"]
    for key, group in data[data.Run == "WET"].groupby(keys, dropna=False):
        case = prepare(group)
        if any(pd.isna(x) for x in key):
            skipped["incomplete_key"] += 1
        elif isinstance(case, str):
            skipped[case] += 1
        else:
            cases.append((key, case))
    results = [score(key, case, curve) for (key, case), curve in
               zip(cases, solve(cases), strict=True)]
    scores = pd.DataFrame(results)
    print("records", len(scores), "sites", scores.site.nunique(), "excluded", skipped)
    scores.to_csv(destination, index=False, float_format="%.12g")
    for step in ("dt600", "dt10"):
        for unit in ("mm_h", "s", "rounded_s", "centroid_s", "mm"):
            delta = scores[step+"_"+unit] - scores["obs_"+unit]
            print(step, unit, "median signed, median absolute, mean absolute",
                  delta.median(), delta.abs().median(), delta.abs().mean())
        print("median profile MAE", scores[step+"_mae_mm_h"].median())


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))

"""Rebuild the localized temperature report from solar/temperature.py scratch data."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "humidity"))
from evaluate import SITES, complete, estimate, inputs

NAMES = {
    "TVL": "Lake Tahoe, CA",
    "RNO": "Reno, NV",
    "MFR": "Medford, OR",
    "BZN": "Bozeman, MT",
    "SLC": "Salt Lake City, UT",
    "BTV": "Burlington, VT",
}


def localized(x, lo, hi, radius, anchors=None):
    """Cosine tapers at the specified hours or the first interior low and high."""
    h = np.arange(24)[None, :]
    low = x[:, 1:-1].argmin(1, keepdims=True) + 1
    high = x[:, 1:-1].argmax(1, keepdims=True) + 1
    if anchors is not None:
        low, high = anchors
    assert (low != high).all()

    def weight(anchor, other):
        # On each side stop at the nearest edge, opposite anchor or nominal radius.
        edge = np.where(h < anchor, anchor, 23 - anchor)
        toward = (h - anchor) * (other - anchor) > 0
        width = np.minimum(
            radius, np.where(toward, np.minimum(edge, abs(other - anchor)), edge)
        )
        # An anchor at 23 has zero outward width at its own bin.
        return 0.5 + 0.5 * np.cos(
            np.pi * np.minimum(1, abs(h - anchor) / np.maximum(1, width))
        )

    corrected = x.copy()
    for target, anchor, other in [(lo, low, high), (hi, high, low)]:
        corrected += (target - np.take_along_axis(x, anchor, axis=1)) * weight(
            anchor, other
        )
    corrected = np.clip(corrected, lo, hi)
    np.testing.assert_allclose(corrected.min(1, keepdims=True), lo, atol=1e-12, rtol=0)
    np.testing.assert_allclose(corrected.max(1, keepdims=True), hi, atol=1e-12, rtol=0)
    if anchors is None:
        np.testing.assert_array_equal(corrected[:, [0, 23]], x[:, [0, 23]])
    return corrected


def load(tmp):
    a = pd.read_csv(tmp / "hourly.csv", parse_dates=["day", "valid"])
    groups = a.groupby(["station", "day"])
    # The preceding study excludes days with reversed RH endpoints.
    a = a[groups.daylight_snow.transform("count") > 0].reset_index(drop=True)
    assert len(a) == 2559 * 24 and a.groupby(["station", "day"]).size().eq(24).all()
    obs = []
    for site, offset in SITES.items():
        x, d = complete(inputs(tmp, site)[0], offset)
        obs.append(x.join(d, on="day"))
    keys = ["station", "valid"]
    obs = (
        pd.concat(obs)
        .set_index(keys)
        .loc[pd.MultiIndex.from_frame(a[keys])]
        .reset_index()
    )
    assert obs.tmpc.eq(a.tmpc).all() and obs.day.eq(a.day).all()
    assert (
        a.valid.diff().to_numpy().reshape(-1, 24)[:, 1:] > np.timedelta64(0, "s")
    ).all()
    # Use a unique key for the shared evaluator since station dates repeat.
    obs["day"] = obs.index
    return a, obs


def calculate(tmp):
    a, obs = load(tmp)
    models = {
        m: a[m].to_numpy().reshape(-1, 24)
        for m in ["observed", "forest", "daylight", "stretched"]
    }
    y = models["observed"]
    lo = y.min(1, keepdims=True)
    hi = y.max(1, keepdims=True)
    for r in [2, 3, 4]:
        models[f"local{r}"] = localized(models["daylight"], lo, hi, r)
    return summarize(tmp, a, obs, models)


def summarize(tmp, a, obs, models, extra=None):
    pairs = obs[["tmin", "tmax", "vpdmin", "vpdmax"]]
    y = models["observed"]
    lo, hi = y.min(1, keepdims=True), y.max(1, keepdims=True)
    site = a.station.to_numpy()[::24]
    day = a.day.to_numpy()[::24]
    consecutive = (site[:-1] == site[1:]) & (
        (day[1:] - day[:-1]) == np.timedelta64(1, "D")
    )
    snow = {}
    rows = []
    for name, t in models.items():
        out = estimate(tmp / "probe", obs, pairs, t.ravel())
        if name + "_snow" in a:
            np.testing.assert_allclose(
                a[name + "_snow"], out.H4_snow, atol=1e-10, equal_nan=True
            )
        snow[name] = out.H4_snow.to_numpy().reshape(-1, 24)
        for code in ["ALL", *NAMES]:
            mask = site != "" if code == "ALL" else site == code
            b = out[np.repeat(mask, 24)]
            w = b[b.wet & b.tmpc.between(-3, 5)]
            g = w.dropna(subset=["phase"])
            pred = g.H4_snow >= 0.5
            x = t[mask]
            ref = y[mask]
            crosses = (ref.min(1) <= 0) & (ref.max(1) > 0)
            junction = consecutive & mask[1:]
            jump = abs(t[1:, 0] - t[:-1, -1])[junction]
            xlo = x.min(axis=1)
            xhi = x.max(axis=1)
            diff = (x <= 0).sum(1) - (ref <= 0).sum(1)
            rows.append(
                {
                    "method": name,
                    "site": code,
                    "days": len(x),
                    "wet": len(w),
                    "labels": len(g),
                    "range": np.mean(xhi - xlo),
                    "min_bias": (xlo - ref.min(1)).mean(),
                    "max_bias": (xhi - ref.max(1)).mean(),
                    "cross": crosses.sum(),
                    "miss": (crosses & ((xlo > 0) | (xhi <= 0))).sum(),
                    "air": abs(b.air - b.tmpc).mean(),
                    "mae": abs(w.air - w.tmpc).mean(),
                    "accuracy": (pred == g.phase).mean() * 100,
                    "mse": ((g.H4_snow - g.phase) ** 2).mean(),
                    "snow": g.phase.eq(1).sum(),
                    "snow_hit": (pred & g.phase.eq(1)).sum(),
                    "rain": g.phase.eq(0).sum(),
                    "rain_hit": ((~pred) & g.phase.eq(0)).sum(),
                    "freeze": diff.mean(),
                    "abs_freeze": abs(diff).mean(),
                    "fdh": abs(
                        np.maximum(-x, 0).sum(1) - np.maximum(-ref, 0).sum(1)
                    ).mean(),
                    "pdh": abs(
                        np.maximum(x, 0).sum(1) - np.maximum(ref, 0).sum(1)
                    ).mean(),
                    "step": np.quantile(abs(np.diff(x)), 0.95),
                    "midnight": jump.mean(),
                    "junctions": len(jump),
                }
            )
            if extra:
                rows[-1].update(extra(name, x, ref, b, code))
    scores = pd.DataFrame(rows)
    assert scores[scores.site.eq("ALL")].labels.eq(3969).all()

    # Quantize only the chart series. Preserve phase classifications near 0.5.
    def series(x, scale):
        return np.rint(x * scale).astype(int).tolist()

    records = []
    wet = a.p01m.gt(0).to_numpy().reshape(-1, 24)
    phase = a.phase.fillna(-1).to_numpy().reshape(-1, 24)
    for i, code in enumerate(site):
        hours = np.flatnonzero(wet[i])
        fractions = {}
        for name, x in snow.items():
            values = x[i, hours]
            q = np.rint(values * 10000).astype(int)
            q[(values < 0.5) & (q == 5000)] = 4999
            fractions[name] = q.tolist()
        records.append(
            {
                "s": code,
                "d": str(day[i])[:10],
                "t": {name: series(t[i], 1000) for name, t in models.items()},
                "h": hours.tolist(),
                "p": phase[i, hours].astype(int).tolist(),
                "f": fractions,
                "miss": bool(
                    lo[i, 0] <= 0 < hi[i, 0]
                    and not models["daylight"][i].min()
                    <= 0
                    < models["daylight"][i].max()
                ),
            }
        )
    return scores, records


def main(tmp):
    scores, records = calculate(tmp)
    scores.to_csv(HERE / "scores.csv", index=False, float_format="%.10g")
    data = {
        "names": NAMES,
        "scores": json.loads(scores.to_json(orient="records")),
        "days": records,
    }
    template = (HERE / "viewer.html").read_text()
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    text = template.replace("/*THEME*/", theme).replace(
        "/*STYLE*/", (HERE / "study.css").read_text()
    )
    text = text.replace("/*SCRIPT*/", (HERE / "study.js").read_text())
    text = text.replace(
        "/*DATA*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
    (HERE / "temperature.html").write_text(text)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

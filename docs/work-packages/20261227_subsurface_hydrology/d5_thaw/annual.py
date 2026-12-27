"""Reconstruct historical annual differences and the isolated March gate inversion."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5_sensitivity"))
from exports import FLUX, MANIFEST, hashes, series
from impact_runs import ALT, key
from thaw_build import HERE

PREVIOUS = HERE.parent / "d5_sensitivity"
PLANES = pd.read_csv(PREVIOUS / "manifest.csv").set_index("path")
WINTER = (
    pd.read_csv(PREVIOUS / "winter_manifest.csv")
    .query("build=='winter'")
    .set_index(["arm", "n", "clock"])
)
PROFILES = ["integrated", "depth-up", "depth-down", "soil-up", "soil-down"]


def annual(x):
    return x[FLUX].groupby(x.index.year).sum()


def checked(root, reader, basin, n, record):
    actual = hashes(root)
    assert actual == record.loc[list(actual)].to_dict(), root
    return series(root / "hills/1", reader, basin, n)


def profile(args):
    work, sync, impact, basin, label = args
    old = label == "integrated"
    data = []
    for n in [80, 160]:
        name = key(basin, label, 8, n)
        x = checked(
            (sync if old else impact) / name,
            work / "hours",
            basin,
            n,
            (MANIFEST if old else PLANES).loc[name],
        )
        data.append(annual(x.loc["1982" : "2002" if basin == "cedar" else "2025"]))
    a, b = data
    return (basin, label, a, b)


def baseline(work, sync, impact):
    pairs = []
    with ProcessPoolExecutor(5) as pool:
        tasks = [(work, sync, impact, b, label) for b in ALT for label in PROFILES]
        for basin, label, a, b in pool.map(profile, tasks):
            diff = a - b
            assert a.index.equals(b.index)
            for y, r in diff.iterrows():
                pairs.append(
                    dict(
                        basin=basin,
                        profile=label,
                        year=y,
                        **r.to_dict(),
                        fine_delivery=b.delivery[y],
                        relative_pct=100 * r.delivery / b.delivery[y],
                    )
                )
    table = pd.DataFrame(pairs)
    table.to_csv(work / "years.csv", index=False, float_format="%.12g")
    output = []
    for basin, x in table.groupby("basin"):
        assert (x.fine_delivery > 0).all() and len(x) == (
            220 if basin == "blackwood" else 105
        )
        for name in [*FLUX, "relative_pct"]:
            a = x[name].abs()
            worst = x.loc[a.idxmax()]
            output.append(
                {
                    "basin": basin,
                    "quantity": name,
                    "years": len(x),
                    "signed_mean": x[name].mean(),
                    "mean_abs": a.mean(),
                    "p95_abs": a.quantile(0.95, interpolation="linear"),
                    "maximum": a.max(),
                    "profile": worst.profile,
                    "year": worst.year,
                    "signed_worst": worst[name],
                    "above_one_mm": (a > 1).sum() if name in FLUX else None,
                }
            )
    pd.DataFrame(output).to_csv(work / "annual.csv", index=False, float_format="%.12g")
    # Independent reconciliation with the earlier signed means by profile.
    prior = pd.read_csv(PREVIOUS / "partition.csv", dtype={"clock": str})
    for row in prior[(prior.clock == "8") & (prior.grid == "1m-0.5m")].itertuples():
        label = "integrated" if row.profile == "uniform" else row.profile
        y = table.loc[(table.profile == label) & (table.basin == row.basin), row.flux]
        # Prior output is rounded to 12 significant digits. Here yearly
        # sums are differenced after independent accumulation on each grid.
        rounding = 0.5 * 10 ** (np.floor(np.log10(abs(row.mean))) - 11)
        total = table.loc[
            (table.profile == label) & (table.basin == row.basin), "fine_delivery"
        ].mean()
        assert abs(y.mean() - row.mean) <= rounding + 16 * np.finfo(float).eps * total


def intervention(work, impact):
    rows = []
    for k in (8, 16):
        parent, inverted = [
            checked(
                impact / f"winter/{arm}-40-{k}",
                work / "hours",
                "cedar",
                40,
                WINTER.loc[arm, 40, k],
            )
            for arm in ("observed", "inverted")
        ]
        diff = inverted - parent
        assert (diff.loc[:"1997-02-28"] == 0).all().all()
        for a, b in [
            ("1997-03-01", "1997-03-01"),
            ("1997-03-02", "1997-03-02"),
            ("1997-03-03", "1997-03-03"),
            ("1997-03-04", "1997-03-07"),
            ("1997-03-08", "1997-12-31"),
            ("1997-01-01", "1997-12-31"),
        ]:
            rows.append(
                dict(clock=k, start=a, end=b, **diff.loc[a:b, FLUX].sum().to_dict())
            )
    pd.DataFrame(rows).to_csv(
        work / "intervention.csv", index=False, float_format="%.12g"
    )


if __name__ == "__main__":
    w, v, j = map(Path, sys.argv[1:])
    baseline(w, v, j)
    intervention(w, j)

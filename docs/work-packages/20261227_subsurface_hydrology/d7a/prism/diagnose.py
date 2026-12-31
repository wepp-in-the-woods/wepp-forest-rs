"""Quantify precipitation amounts, lags, and the exposure to the TD substitution."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
from prepare import CAL
from cases import HERE


def summarize(root):
    dest = HERE / "prism"
    dates = pd.read_csv(
        root / "precip_daily.csv", parse_dates=["date"], index_col="date"
    )
    assert dates.index.equals(CAL)
    deck, prism, _ = dates.to_numpy().T
    out = []
    for lag in range(-3, 4):
        frame = (
            dates[["Daymet deck"]]
            .join(dates["PRISM interpolated"].shift(-lag))
            .dropna()
        )
        a, b = frame.to_numpy().T
        out.append(
            dict(
                prism_date_minus_deck=lag,
                n=len(a),
                daily_r=np.corrcoef(a, b)[0, 1],
                daily_mae_mm=np.mean(abs(a - b)),
                daily_rmse_mm=np.sqrt(np.mean((a - b) ** 2)),
            )
        )
    pd.DataFrame(out).to_csv(dest / "lags.csv", index=False, float_format="%.10g")
    x = pd.read_csv(root / "h4/td.csv", parse_dates=["date"])
    h = x[x.file != "pw0"].copy()
    a = np.load(root / "archive.npz")["area"]
    h["fraction"] = a[h.file.str[1:].astype(int) - 1] / a.sum()
    h["mm"] = h.ppt * h.fraction
    affected = h.groupby("date").agg(
        hills=("file", "size"),
        area_fraction=("fraction", "sum"),
        precip_mm=("mm", "sum"),
    )
    affected.to_csv(dest / "affected.csv", float_format="%.10g")
    print(
        "H4 substitution",
        len(x),
        len(h),
        len(affected),
        h.fraction.sum() / len(CAL),
        h.mm.sum() / prism.sum(),
    )
    years = dates.groupby(CAL.year).sum()
    years["difference"] = years["PRISM interpolated"] - years["Daymet deck"]
    years.to_csv(dest / "annual.csv", float_format="%.10g", index_label="year")
    print("Wet years", years.difference.gt(0).sum(), years.difference.describe())
    print(
        "Unscaled difference",
        prism.mean() * len(CAL) / 45 - deck.mean() * len(CAL) / 45,
        "matched multiplier",
        1.2 * deck.sum() / prism.sum(),
    )
    for key in [
        "precip.csv",
        "source.csv",
        "prepared.csv",
        "reordered.csv",
        "manifest.csv",
        "verified.json",
        "h4/manifest.csv",
        "h4/td.csv",
        "halo/weights.csv",
        "raw/locations.csv",
    ]:
        path = root / key
        (dest / key.replace("/", "-")).write_bytes(path.read_bytes())


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))

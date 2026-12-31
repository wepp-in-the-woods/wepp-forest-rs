"""Separate plane means and matched-column contrasts through December 1996."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def history(root, n):
    folder = root / f"D-room-{n}"
    flux = pd.read_parquet(folder / "summary.parquet")
    with (folder / "1.err").open("rb") as log:
        data = []
        for line in log:
            if line.startswith(b"ROOT,1996,") and int(line.split(b",", 3)[2]) >= 335:
                data.append(np.fromstring(line[5:], sep=","))
            if line.startswith(b"ROOT,1997,"):
                break
    a = np.array(data).reshape(32, n, -1)
    assert (a[:, :, 1] == np.arange(335, 367)[:, None]).all()
    assert (a[:, :, 2] == np.arange(1, n + 1)).all() and (a[:, :, 3] == 12800 / n).all()
    layers = a[:, :, 12:].reshape(32, n, 6, 7)
    assert (layers[:, :, :, 0] == layers[0, 0, :, 0]).all()
    stores = layers[:, :, :, 2:4] * 1000
    np.testing.assert_allclose(
        stores.sum(axis=(2, 3)).mean(axis=1),
        flux.loc["1996-11-30":"1996-12-31", "soil"],
        atol=0,
        rtol=8 * np.finfo("f").eps,
    )
    return flux, stores


def main(work):
    records = []
    strips = []
    for t in [0.5, 0.25]:
        low = 40 if t == 0.5 else 80
        root = work / f"integrated/{t}-8/blackwood"
        series = {n: history(root, n) for n in (low, 2 * low, 4 * low)}
        for n in (low, 2 * low):
            x, a = series[n]
            y, b = series[2 * n]
            delta = y - x
            diff = b.reshape(32, n, 2, 6, 2).mean(axis=2) - a
            last = 0
            for j in [0, 15, 20, 28, 29, 31]:
                date = pd.Timestamp("1996-11-30") + pd.Timedelta(days=j)
                runs = delta.loc[
                    pd.Timestamp("1996-12-01") + pd.Timedelta(days=last) : date
                ]
                liquid = diff[j, :, :, 0]
                row = {
                    "surface_m": t,
                    "coarse_m": 80 / n,
                    "fine_m": 40 / n,
                    "day": date.date(),
                    "days": j - last,
                    "delta_ice": diff[j, :, :, 1].sum() / n,
                    "delta_liquid": liquid.sum() / n,
                    "layer_l1_mm": abs(liquid).sum() / n,
                    "profile_l1_mm": abs(liquid.sum(axis=1)).mean(),
                }
                for field in ["liquid", "lateral", "surface", "basal", "et"]:
                    row["delta_" + ("forcing" if field == "liquid" else field)] = runs[
                        field
                    ].sum()
                records.append(row)
                for k, band in enumerate(np.split(liquid, 4, axis=0)):
                    strips.append(
                        {
                            "surface_m": t,
                            "coarse_m": 80 / n,
                            "fine_m": 40 / n,
                            "day": date.date(),
                            "from_m": k * 20,
                            **dict(
                                zip(
                                    [
                                        "0_100",
                                        "100_200",
                                        "200_400",
                                        "400_600",
                                        "600_800",
                                        "800_970",
                                    ],
                                    band.mean(axis=0),
                                    strict=True,
                                )
                            ),
                        }
                    )
                last = j
    for name, rows in [("december", records), ("layers", strips)]:
        pd.DataFrame(rows).to_csv(
            work / (name + ".csv"), index=False, float_format="%.12g"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

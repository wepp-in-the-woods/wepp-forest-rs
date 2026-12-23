"""Audit the separate lateral demand cap on every simulated hour of the sentinel histories."""

import io

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from common import DATES, SITES, models, save, work

totals = []
hourly = []
for model in models[3:]:
    for hill in (572, 90, 417):
        tag = f"{model}-{hill}"
        path = work / "trace" / tag
        n = int(SITES.at[hill, "size"])
        with path.with_suffix(".log").open("rb") as f:
            values = io.BytesIO(b"".join(r[3:] for r in f if r.startswith(b"LC,")))
        v = pd.read_csv(
            values,
            names=["request", "available", "lateral"],
        ).to_numpy()
        assert (
            v.shape == (len(DATES) * n * 24, 3)
            and (v >= 0).all()
            and np.isfinite(v).all()
        )
        assert np.array_equal(v[:, 2], np.minimum(v[:, 0], v[:, 1]))
        wat = pq.read_table(
            path / "interchange/H.wat.parquet",
            columns=["OFE", "latqcc", "year", "julian"],
        ).to_pandas()
        for j in range(n):
            z = v.reshape(len(DATES), n, 24, 3)[:, j] * 1000.0
            w = wat[wat.OFE == j + 1]
            assert np.array_equal(w.year, DATES.year) and np.array_equal(
                w.julian, DATES.day_of_year
            )
            np.testing.assert_allclose(
                z[:, :, 2].sum(axis=1), w.latqcc, rtol=2e-6, atol=1e-6
            )
            ratio = np.divide(
                z[:, :, 0], z[:, :, 1], out=np.zeros(z.shape[:2]), where=z[:, :, 1] > 0
            )
            d = DATES.get_loc("2005-05-19")
            first = DATES.get_loc("2005-04-19")
            for h, (q, a, y) in enumerate(z[first : first + 38].reshape(-1, 3)):
                hourly.append(
                    {
                        "model": model,
                        "hill": hill,
                        "ofe": j + 1,
                        "date": DATES[first + h // 24],
                        "hour": h % 24 + 1,
                        "request_mm": q,
                        "available_mm": a,
                        "lateral_mm": y,
                        "limited": q > a,
                    }
                )
            for label, ix in [
                ("all", np.ones(len(DATES), dtype=bool)),
                ("scored", DATES.year >= 1982),
                ("event", DATES == DATES[d]),
            ]:
                x = z[ix]
                r = ratio[ix]
                day, hour = np.unravel_index(r.argmax(), r.shape)
                totals.append(
                    {
                        "model": model,
                        "hill": hill,
                        "ofe": j + 1,
                        "period": label,
                        "hours": r.size,
                        "positive_hours": (x[:, :, 0] > 0).sum(),
                        "limited_hours": (x[:, :, 0] > x[:, :, 1]).sum(),
                        "max_fraction": r.max(),
                        "date": DATES[ix][day],
                        "hour": hour + 1,
                        "request_mm": x[day, hour, 0],
                        "available_mm": x[day, hour, 1],
                        "withheld_mm": (x[:, :, 0] - x[:, :, 2]).sum(),
                    }
                )
save(pd.DataFrame(totals), "lateral-limits")
a = pd.DataFrame(hourly)
save(a, "lateral-trace")
save(a[a.date == "2005-05-19"], "lateral-hours")
print(
    pd.DataFrame(totals)
    .loc[lambda df: df.period == "all"]
    .round(4)
    .to_string(index=False)
)

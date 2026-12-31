"""Separate weather differences, hillslope ET and outlet timing on the common record."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from scores import CAL, AREA, case_path, save, archive, skill, SEASONS, N5, MM

sys.path.insert(0, str(N5))
from hills import table

DATES = CAL[CAL.year >= 1981]
WEATHER = ["tmax_c", "tmin_c", "solar_langley_day", "wind_velocity_m_s", "tdew_c"]


def weather(home, i, new):
    path = home / f"runs/p{i}.cli"
    if new:
        w = (
            pq.ParquetFile(str(path) + ".parquet")
            .read(
                columns=["year", "month", "day_of_month", *WEATHER], use_threads=False
            )
            .to_pandas()
            .to_numpy()
        )
        hi, lo, sun, wind, dew = w[:, 3:].T
    else:
        w = np.loadtxt(path, skiprows=15 + 366, usecols=(2, 1, 0, 7, 8, 9, 10, 12))
        hi, lo, sun, wind, dew = w[:, 3:].T
    np.testing.assert_array_equal(
        w[:, :3], np.column_stack([DATES.year, DATES.month, DATES.day])
    )

    def sat(t):
        return 0.6108 * np.exp(17.27 * t / (237.3 + t))

    deficit = 0.5 * (sat(hi) + sat(lo)) - sat(dew)
    return np.column_stack([hi, lo, sun / 23.9, wind, dew, deficit])


def components(home, new):
    cols = ["Ep", "Es", "Er"]
    agg = np.zeros((len(DATES), len(cols) + 6))
    area = 0
    for i in range(1, 602):
        w = table(
            home / f"hills/{i}/interchange/H.wat.parquet",
            [*cols, "Area"],
            DATES if new else CAL,
        )
        a = w["Area"][0]
        area += a.sum()
        for k, name in enumerate(cols):
            agg[:, k] += (w[name][-len(DATES) :] * a).sum(axis=1)
        agg[:, len(cols) :] += weather(home, i, new) * a.sum()
    assert abs(area - AREA) < 0.001
    y = pd.DataFrame(
        agg / area,
        index=DATES,
        columns=[
            *cols,
            "high_c",
            "low_c",
            "solar_MJ_m2",
            "wind_m_s",
            "dew_c",
            "deficit_kPa",
        ],
    )
    x = pd.read_parquet(home / "all.parquet").loc["1981":]
    assert x.index.equals(y.index)
    np.testing.assert_allclose(y[cols].sum(axis=1), x.et, rtol=1e-9, atol=1e-10)
    return x.join(y)


def main(work):
    rows = []
    times = []
    obs = archive().obs.loc["1981":]
    for key in ["D25", "Q25"]:
        x = components(case_path(work, key), key == "Q25")
        for season, mo in SEASONS.items():
            sel = x.index.month.isin(mo)
            y = x.loc[sel]
            rows.append(
                dict(
                    case=key,
                    period=season,
                    **(
                        y[
                            [
                                "precip",
                                "snow",
                                "liquid",
                                "et",
                                "Ep",
                                "Es",
                                "Er",
                                "surface",
                                "lateral",
                                "deep",
                                "base",
                                "seep",
                                "delivery",
                            ]
                        ].sum()
                        / 45
                    ).to_dict(),
                    outlet_mm=y.q.sum() * MM / 45,
                    gauge_mm=obs[sel].sum() * MM / 45,
                    **y.loc[:, "high_c":"deficit_kPa"].mean().to_dict(),
                )
            )
        for offset in [-1, 0, 1]:
            # Compare model(t+offset) to gauge(t) with identical interior dates.
            a = x.q.shift(-offset).iloc[1:-1]
            b = obs.iloc[1:-1]
            times.append(
                dict(case=key, model_offset_days=offset, days=len(a), **skill(a, b))
            )
    for name, data in [("components", rows), ("timing", times)]:
        print(save(name, data, HERE).to_string(index=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())

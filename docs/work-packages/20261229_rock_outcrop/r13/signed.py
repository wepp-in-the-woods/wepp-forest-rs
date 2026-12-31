"""Trace negative ET fluxes to the historical GW8 archive without correcting them."""

import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from check import ref, x

fields = [
    "wepp_id",
    "ofe_id",
    "year",
    "julian",
    "P",
    "Snow-Water",
    "Ep",
    "Es",
    "Er",
    "InterceptionStorage",
    "Area",
]


def negatives(p):
    filt = [[(k, "<", 0)] for k in ["Ep", "Es", "Er"]]
    df = pq.read_table(p, columns=fields, filters=filt).to_pandas()
    return df.sort_values(["year", "julian", "wepp_id", "ofe_id"]).reset_index(
        drop=True
    )


case = sys.argv[1] if len(sys.argv) > 1 else "A"
assert case in ("A", "C")
old = negatives(ref / "output/interchange/H.wat.parquet")
print("archive", len(old))
table = pd.read_csv(x / f"{case}.ledger.csv")
ids = table[table.filter(regex="_negative$").sum(axis=1) > 0].hill.to_list()
new = (
    pd.concat(
        [negatives(x / f"{case}/{i}/output/interchange/H.wat.parquet") for i in ids]
    )
    .sort_values(["year", "julian", "wepp_id", "ofe_id"])
    .reset_index(drop=True)
)
if case == "A":
    pd.testing.assert_frame_equal(new, old, check_exact=True)
else:
    keys = ["year", "julian", "wepp_id", "ofe_id"]
    print("Matched record keys", len(new.merge(old, on=keys, validate="one_to_one")))

print(len(new), len(ids), new[["year", "julian"]].drop_duplicates().shape[0])
print(new.head(1).to_string(index=False))
print(new[["Ep", "Es", "Er"]].min())


# Diagnose the sign of the aerodynamic demand term on the same driving days.
def vapor(t):
    return 0.6108 * np.exp(17.27 * t / (t + 237.3))


forcing = []
for h, rows in new.groupby("wepp_id"):
    weather = np.loadtxt(ref / f"hills/p{h}.cli", skiprows=15)
    times = pd.to_datetime(rows.year.astype(str), format="%Y") + pd.to_timedelta(
        rows.julian - 1, unit="D"
    )
    a = weather[(times - pd.Timestamp("1980-01-01")).dt.days]
    np.testing.assert_array_equal(a[:, 0], times.dt.day)
    np.testing.assert_array_equal(a[:, 1], times.dt.month)
    np.testing.assert_array_equal(a[:, 2], times.dt.year)
    frame = rows.copy()
    frame[["tmax_c", "tmin_c", "solar", "wind", "tdew_c"]] = a[:, [7, 8, 9, 10, 12]]
    frame["vpd_kPa"] = (vapor(frame.tmax_c) + vapor(frame.tmin_c)) / 2 - vapor(
        frame.tdew_c
    )
    forcing.append(frame)
e = pd.concat(forcing).sort_index()
print("Above Tmax", sum(e.tdew_c > e.tmax_c), "negative VPD", sum(e.vpd_kPa < 0))
e.groupby(["year", "julian"]).agg(
    hills=("wepp_id", "nunique"),
    ofes=("wepp_id", "size"),
    min_ep_mm=("Ep", "min"),
    min_es_mm=("Es", "min"),
    min_vpd_kPa=("vpd_kPa", "min"),
    max_vpd_kPa=("vpd_kPa", "max"),
).to_csv(
    x / ("results/et_days.csv" if case == "A" else "assessment/revised_et_days.csv")
)

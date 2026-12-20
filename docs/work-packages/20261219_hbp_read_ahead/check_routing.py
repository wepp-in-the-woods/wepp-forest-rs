"""Manual key and outlet checks for the HBP read-ahead routing trials."""
import argparse
from calendar import isleap
from math import fsum
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq


# Hills, reaches, first calendar year, year count. Each deck selects its outlet.
CASES = {
    "nominal": (1000, 400, 1, 3),
    "wide": (5000, 2000, 1, 3),
    "long": (1000, 400, 1980, 46),
    "mallorca": (58, 23, 1, 30),
    "local": (24218, 10255, 2001, 10),
    "extreme": (50000, 20000, 1, 3),
}


def check(directory, case):
    hills, reaches, first, count = CASES[case]
    years = np.arange(first, first + count)
    lengths = [365 + isleap(int(y)) for y in years]
    calendar = np.repeat(years, lengths)
    julian = np.concatenate([np.arange(1, n + 1) for n in lengths])

    def verify(table, dates, width=1, key=None, first_id=1, daily=True):
        # Stream two or three columns, even for tens of millions of channel-days.
        file = pq.ParquetFile(directory / f"{table}.parquet")
        columns = ["year"] + (["julian"] if daily else []) + ([key] if key else [])
        offset = 0
        for batch in file.iter_batches(columns=columns):
            rows = np.arange(offset, offset + batch.num_rows)
            day, index = np.divmod(rows, width)
            expected = {"year": dates[day]}
            if daily:
                expected["julian"] = julian[day]
            if key:
                expected[key] = index + first_id
            for name, values in expected.items():
                actual = batch.column(name).to_numpy()
                mismatch = np.flatnonzero(actual != values)
                if mismatch.size:
                    i = mismatch[0]
                    raise ValueError(f"{table} row {rows[i]} {name} {actual[i]} expected {values[i]}")
            offset += batch.num_rows
        if offset != len(dates) * width:
            raise ValueError(f"{table} has {offset} rows, expected {len(dates) * width}")

    for name in ("chnwb", "soil_pw0"):
        verify(name, calendar, reaches, "wepp_id")
    for name in ("chan.out", "chanwb"):
        verify(name, calendar, key="Elmt_ID", first_id=hills + reaches)
    verify("ebe_pw0", calendar)
    verify("loss_pw0.all_years.hill", years, hills, "wepp_id", daily=False)
    verify("loss_pw0.all_years.chn", years, reaches, "chn_enum", daily=False)
    fields = ["runoff_volume", "sediment_yield", "peak_runoff"]
    outlet = pq.read_table(directory / "ebe_pw0.parquet", columns=fields)
    volume, mass, peak = (outlet[k].to_numpy() for k in fields)
    if not all(np.isfinite(column).all() for column in (volume, mass, peak)):
        raise ValueError("Nonfinite outlet values")
    print(f"{case} days={len(calendar)} channel_days={len(calendar) * reaches} "
          f"runoff_m3={fsum(volume)} sediment_kg={fsum(mass)} peak_m3_s={max(peak)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("interchange", type=Path)
    args = parser.parse_args()
    check(args.interchange, args.case)

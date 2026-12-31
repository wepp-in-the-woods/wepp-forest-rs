"""Inspect the failed WAT stock check and HBP 3.0 encoding on hill 333.

Use the R8 snapshot decoder with the 46-year calendar and read only
April 1997. Fields 101, 102 and 901 have a 1 nm quantum in hbp.rs.
"""

import struct
import zlib

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from histories import x


def snapshots(path):
    data = path.read_bytes()
    get = struct.unpack_from
    assert get("<HH", data, 8) == (3, 0)
    n = 46 * 366
    start = data.index(struct.pack("<IIiH", n, 1, 1980, 1), get("<I", data, 13)[0])
    year = 1997 - 1980
    pos, size = get("<QI", data, start + 4 + 29 * n + 4 + 37 * year + 12)
    raw = zlib.decompress(data[pos : pos + size])
    for day in range(94, 103):
        row = get("<IiHBIHIII", data, start + 4 + 29 * (year * 366 + day))
        assert row[1:3] == (1997, day + 1)
        k = row[-3] + 15 + (0, 32, 7492)[row[3]] + 8
        snapshot = {}
        for _ in range(25):
            field, length, required, kind, _unit, rank, count = get("<HIBBHBI", raw, k)
            assert required and rank in (1, 2)
            cells = 10 if rank == 2 else 1
            values = np.frombuffer(
                raw, "<i8" if kind == 1 else "<f8", count * cells, k + 11 + 4 * rank
            )
            snapshot[field] = values.reshape(count, cells)
            k += length + 6
        assert k == row[-3] + row[-2]
        yield day + 1, snapshot


rows = []
for case in ["A", "F", "C", "repeat"]:
    home = x / case / "333"
    w = pq.read_table(
        home / "output/interchange/H.wat.parquet",
        columns=["ofe_id", "year", "julian", "frozwt", "SoilWaterTotal", "Snow-Water"],
    ).to_pandas()
    panel = w.query("year==1997 and ofe_id==3").set_index("julian")
    for j, s in snapshots(home / "pass.hbp"):
        row = panel.loc[j]
        rows.append(
            {
                "model": case,
                "hill": 333,
                "ofe": 3,
                "year": 1997,
                "julian": j,
                "frozen_mm": row.frozwt,
                "soil_mm": row.SoilWaterTotal,
                "swe_mm": row["Snow-Water"],
                "ice_nm": s[101][2].sum(),
                "frost_nm": s[102][2].sum(),
                "frozen_nm": s[901][2].sum(),
            }
        )
tab = pd.DataFrame(rows)
negative = tab.loc[tab.frozen_mm < 0]
assert negative.model.tolist() == ["F", "C", "repeat"] and negative.julian.eq(100).all()
assert negative.frozen_nm.eq(0).all() and negative.frozen_mm.nunique() == 1
tab.to_csv(x / "assessment/ice.csv", index=False)
print(negative.to_string(index=False))

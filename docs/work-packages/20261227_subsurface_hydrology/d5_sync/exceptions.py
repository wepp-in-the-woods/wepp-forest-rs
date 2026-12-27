"""Daily context for the largest Cedar changes outside the designated events."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d5"))
from inspect_planes import read


def report(root):
    rows = []
    for code in ("2-8", "1-4", "1-8", "1-16", "1-32", "1-60", "1-120", "0.5-8"):
        folder = root / "integrated" / code / "cedar/D-room-40"
        x = pd.read_parquet(folder / "summary.parquet")
        w = read(
            folder / "hills/1/interchange/H.wat.parquet",
            ["SoilWaterTotal", "ProfileWPStore", "frozwt", "Snow-Water", "RM"],
            x.index,
        )
        for stamp in ["1997-01-09", "1997-03-02", "1999-05-03"]:
            t = pd.Timestamp(stamp)
            k = x.index.get_loc(t)
            before = x.iloc[k - 1]
            after = x.iloc[k]
            row = {
                "run": code,
                "date": stamp,
                "opening_soil": before.soil,
                "opening_swe": before.swe,
                "opening_ice": before.ice,
                "snow_columns": int(np.count_nonzero(w["Snow-Water"][k - 1])),
                "ice_columns": int(np.count_nonzero(w["frozwt"][k - 1])),
                "week_surface": x.iloc[k : k + 7].surface.sum(),
                **after.to_dict(),
            }
            stock = w["SoilWaterTotal"][k].astype(float) - w["ProfileWPStore"][k]
            rows.append((row, stock, w["RM"][k]))
    for row, stock, rain in rows:
        ref = next(
            z for z in rows if z[0]["run"] == "1-120" and z[0]["date"] == row["date"]
        )
        i = int(np.argmax(abs(ref[1] - stock)))
        row.update(
            column=i + 1,
            soil_here=stock[i],
            soil_120=ref[1][i],
            liquid_here=rain[i],
            liquid_120=ref[2][i],
        )
    pd.DataFrame([r for r, *_ in rows]).to_csv(
        root / "exceptions.csv", index=False, float_format="%.12g"
    )


if __name__ == "__main__":
    report(Path(sys.argv[1]).resolve())

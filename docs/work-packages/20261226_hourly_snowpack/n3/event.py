"""Read the OFE 3 trace of January 8, 2017 after all preceding years."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from verify import save


def section(path, prefix):
    lines = [
        line for line in path.read_text().splitlines() if line.startswith(prefix + "=")
    ]
    assert len(lines) == 8 * 24
    return [dict(token.split("=") for token in line.split()) for line in lines[48:72]]


def event(root, case):
    trace = root / "jan.log"
    hourly = section(trace, "winter_hour")
    terms = section(trace, "single_layer_hour") if case != "omitted" else None
    wat = pd.read_parquet(root / "output/interchange/H.wat.parquet")
    g = wat[(wat.ofe_id == 3) & (wat.year == 2017) & (wat.julian == 8)]
    assert len(g) == 1
    records = []
    for i, a in enumerate(hourly):
        assert int(a["winter_hour"]) == i + 1
        v = {
            "case": case,
            "hour": i + 1,
            "air_c": float(a["air_c"]),
            "opening_mm": 1000 * float(a["swe_m"]),
            "arrival_mm": 1000 * float(a["arrival_m"]),
        }
        if terms is None:
            assert a["snow"] == "false"
            v["snowfall_mm"] = 0.0
            v["rain_mm"] = v["arrival_mm"]
            v["closing_mm"] = (
                1000 * float(hourly[i + 1]["swe_m"])
                if i < 23
                else g["Snow-Water"].iloc[0]
            )
            # Legacy has nonnegative releases and daily RM of exactly zero.
            # Its final closing stock is rounded to f32 millimetres in H.wat.
            assert g.RM.iloc[0] == 0.0
            v["release_mm"] = 0.0
            np.testing.assert_allclose(
                v["opening_mm"] + v["arrival_mm"],
                v["closing_mm"],
                rtol=np.finfo("f4").eps,
            )
        else:
            assert int(terms[i]["single_layer_hour"]) == i + 1
            for name in [
                "snowfall",
                "rain",
                "melt",
                "refreeze",
                "release",
                "closing_swe",
            ]:
                field = "closing" if name == "closing_swe" else name
                v[field + "_mm"] = 1000 * float(terms[i][name + "_m"])
        records.append(v)
    z = pd.DataFrame(records)
    np.testing.assert_allclose(
        [z.arrival_mm.sum(), z.release_mm.sum(), z.closing_mm.iloc[-1]],
        g.iloc[0][["P", "RM", "Snow-Water"]].to_numpy(dtype=float),
        atol=130.2 * np.finfo("f4").eps,
        rtol=0,
    )
    return records


if __name__ == "__main__":
    work = Path(sys.argv[1])
    data = [
        row
        for k in ("omitted", "hourly", "hp")
        for row in event(work / ("p14-D-" + k), k)
    ]
    print(
        pd.DataFrame(data)
        .groupby("case")[
            [
                "arrival_mm",
                "rain_mm",
                "snowfall_mm",
                "melt_mm",
                "refreeze_mm",
                "release_mm",
            ]
        ]
        .sum()
        .round(4)
        .to_string()
    )
    save(work, "event", data)

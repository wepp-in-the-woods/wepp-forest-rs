"""Feed two years of real donor air to the synthetic R9 daily fixtures."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pyarrow.parquet as pq

wp, cligen, source, work = (Path(s).resolve() for s in sys.argv[1:])
sys.path.insert(0, str(wp))
from wepppy.climates.forest_weather import generate, stage_series

if (
    sha256(cligen.read_bytes()).hexdigest()
    != "7eee9018335c944965ea3c0f9b09a9f3283e34b5c98980480229ea03bcd74a7f"
):
    raise ValueError("Expected pinned R6 generator")
cache = work / "blocks"
result = {}
for provider, n in [("gridmet", 1), ("daymet", 5), ("prism800m", 9)]:
    s = source / f"run_{n}" / "forest-source"
    frame = pq.read_table(s / "daily.parquet").to_pandas()
    frame.index = pd.to_datetime(frame.pop("date"))
    frame.rename(columns={"vp_pa": "vp(Pa)"}, inplace=True)
    mapping = {k: k for k in frame if k not in ["vp(Pa)", "vpdmin", "vpdmax"]}
    forcing = SimpleNamespace(frame=frame, source=provider, columns=mapping)
    outputs = []
    for trial in ("daily", "hourly", "offline"):
        root = work / provider / trial
        root.mkdir(parents=True)
        choice = "daily" if trial == "daily" else "hourly"
        era = {
            "revision": "TVL-20261229",
            "sampling": "nearest",
            "cache": cache,
            "utc_offset_minutes": -480,
        }
        entries = stage_series(
            root,
            {"x": forcing},
            {"x": s / "station.par"},
            {"x": [38.8939, -119.9953]},
            choice=choice,
            seed=17,
            revision="synthetic-R6",
            deficit_unit="hPa" if n == 9 else None,
            era5=era if trial != "daily" else None,
        )
        if trial != "daily":
            info = json.loads((root / "donors.json").read_bytes())
            if n == 1 and trial == "hourly":
                result["acquisition"] = info
            else:
                assert info["requests"] == 0
        record = entries["x"]
        paths = {
            k: root / record[k] for k in ("station", "daily", "hourly") if k in record
        }
        data = generate(root / "job", paths, record, choice, cligen)
        outputs.append(pq.read_table(root / "job/site.cli.parquet"))
        print(provider, trial, data["climate_sha256"], file=sys.stderr, flush=True)
    a, b, c = outputs
    assert b.equals(c)
    assert (work / provider / "hourly/job/site.cli.parquet").read_bytes() == (
        work / provider / "offline/job/site.cli.parquet"
    ).read_bytes()
    assert [k for k in a.column_names if not a[k].equals(b[k])] == [
        "run_id",
        "generation_profile",
    ]
    hourly = pq.read_table(work / provider / "hourly/job/hourly.parquet")
    assert len(hourly) == 17544
    stamps = hourly["timestamp_utc"]
    assert str(stamps[0].as_py()) == "2019-01-01 08:00:00+00:00"
    assert str(stamps[-1].as_py()) == "2021-01-01 07:00:00+00:00"
    errors = [
        max(
            abs(min(r["hourly_air_c"]) - r["tmin_c"]),
            abs(max(r["hourly_air_c"]) - r["tmax_c"]),
        )
        for r in b.to_pylist()
    ]
    result[provider] = {
        "days": len(b),
        "hours": len(hourly),
        "max_abs_range_endpoint_error_c": max(errors),
        "hourly_sha256": data["climate_sha256"],
    }
print(json.dumps(result, indent=2))

"""Independently verify calendar, masks, weather, reconstructed air and Forest acceptance."""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from check import load, sha, x

base = x / "weather"
out = x / "results"
out.mkdir(exist_ok=True)
pins = json.loads((x / "donors.json").read_text())
times = []
kelvin = []
for block in pins["blocks"]:
    cached = json.loads((x / "air" / (block["key"] + ".json")).read_text())
    assert block["sha256"] == hashlib.sha256(cached["body"].encode()).hexdigest()
    sample = json.loads(cached["body"])
    assert (
        sample["utc_offset_seconds"] == 0
        and sample["hourly_units"]["temperature_2m"] == "°C"
    )
    times.extend(sample["hourly"]["time"])
    kelvin.extend(sample["hourly"]["temperature_2m"])
assert len(times) == 403272
series = pd.Series(np.array(kelvin) + 273.15, index=pd.to_datetime(times, utc=True))
assert series.index.equals(
    pd.date_range("1980-01-01", periods=len(series), freq="h", tz="UTC")
)
rows = []
for row in json.loads((x / "pairs.json").read_text()):
    i, src = int(row["hill"]), row["source"]
    name = f"{i}-{src}"
    path = base / (name + ".parquet")
    assert sha(path) == row["input"]
    raw = pq.read_table(path)
    dates = pd.date_range(
        "1981-01-01" if src == "PRISM" else "1980-01-01", "2025-12-31"
    )
    np.testing.assert_array_equal(
        raw["date"].to_numpy(), dates.to_numpy(dtype="datetime64[D]")
    )
    mask = (dates.day_of_year < 366) if src == "Daymet" else np.ones(len(dates), bool)
    pair = []
    for mode in ["daily", "hourly"]:
        folder = base / (name + "-" + mode)
        target = folder / "site.cli.parquet"
        assert sha(target) == row[mode]
        weather = pq.read_table(target)
        for k in raw.column_names:
            if k in weather.column_names:
                assert weather[k].equals(raw[k]), (i, src, mode, k)
        np.testing.assert_array_equal(weather["source_observed"].to_numpy(), mask)
        pair.append(weather)
    a, b = pair
    assert set(b.column_names) - set(a.column_names) == {"hourly_air_c"}
    assert {k for k in a.column_names if not a[k].equals(b[k])} == {
        "run_id",
        "generation_profile",
    }
    t = b["hourly_air_c"].combine_chunks().values.to_numpy().reshape(len(dates), 24)
    assert np.isfinite(t).all()
    np.testing.assert_array_equal(t.min(axis=1), raw["tmin_c"].to_numpy())
    np.testing.assert_array_equal(t.max(axis=1), raw["tmax_c"].to_numpy())
    air = pq.read_table(base / (name + "-hourly") / "hourly.parquet").to_pandas()
    clock = pd.date_range(
        dates[0], periods=len(dates) * 24, freq="h", tz="UTC"
    ) + pd.Timedelta(hours=8)
    np.testing.assert_array_equal(air.timestamp_utc.to_numpy(), clock.to_numpy())
    np.testing.assert_array_equal(air.t2m_k.to_numpy(), series.loc[clock].to_numpy())
    solar = raw["solar_langley_day"].to_numpy()
    assert bool(row["text_error"]) == bool((solar >= 999.5).any())
    row.update(
        max_langley_day=solar.max(),
        overflow_days=int((solar >= 999.5).sum()),
        hourly_samples=t.size,
    )
    rows.append(row)
pd.DataFrame(rows).to_csv(out / "weather.csv", index=False)
files = [
    base / "station.par",
    x / "air.parquet",
    x / "donors.json",
    *sorted(base.glob("*.csv")),
]
for row in rows:
    if row["source"] == "PRISM":
        files.append(Path(os.environ["PRISM"]) / f"p{row['hill']}.prn.parquet")
files.extend(
    Path(os.environ["GRID"]) / (key + ".nc")
    for key in ["pr", "tmmn", "tmmx", "rmin", "rmax", "th", "vs", "srad"]
)
files.append(x / "diagnostic/target/release/cligen")
(out / "sources.sha256").write_text("".join(f"{sha(f)}  {f.name}\n" for f in files))
print("weather pairs", len(rows), flush=True)
controls = []
for row in rows:
    for mode in ["daily", "hourly"]:
        i, src = int(row["hill"]), row["source"]
        dates = pd.date_range(
            "1981-01-01" if src == "PRISM" else "1980-01-01", "2025-12-31"
        )
        folder = x / f"A-{src}-{mode}" / str(i)
        assert sha(folder / "site.cli.parquet") == row[mode]
        rec, _, _, _ = load(folder, i, dates, trace=False)
        controls.append(dict(source=src, mode=mode, **rec))
pd.DataFrame(controls).to_csv(out / "acceptance.csv", index=False)
print("accepted records", len(controls), flush=True)

"""Create standalone v2 forcing and independently read all fields and Forest dates."""

import sys
import io
import shutil
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq
import pandas as pd
import numpy as np
from acquire import PROJECT
from prepare import CAL, digest

SPEC = """cligen_runspec: 1
station: {par: station.par}
mode: observed
generation_profile: observed_parquet_v1
simulation: {begin_year: 1981, years: 45, interpolation: fourier}
observed:
  location: station
  parquet: daily.prn.parquet
  source: blackwood_prism_800m_bilinear_p120
  calendar: gregorian_v1
  humidity: linear_vpd_v1
  columns:
    date: date
    precip_mm: ppt_x120
    tmin_c: tmin
    tmax_c: tmax
    tdew_c: tdmean
    vpdmin_pa: {column: vpdmin, unit: hPa}
    vpdmax_pa: {column: vpdmax, unit: hPa}
    solar_langley_day: {column: soltotal, unit: MJ/m2/day}
    wind_velocity_m_s: wind
    wind_direction_deg: direction
output: {cli: climate.cli, parquet: climate.cli.parquet}
"""


def generate(item):
    name, src, root, cli, forest = item
    stage = root / "build" / name
    stage.mkdir(parents=True, exist_ok=True)
    if not (stage / "daily.prn.parquet").exists():
        shutil.copyfile(src, stage / "daily.prn.parquet")
    assert digest(stage / "daily.prn.parquet") == digest(src)
    (stage / "station.par").write_text(
        (PROJECT / "climate/ca048758_mxpt5_wepp.par").read_text()
    )
    (stage / "inp.yaml").write_text(SPEC)
    out = stage / "climate.cli.parquet"
    if not out.exists():
        with (stage / "cligen.log").open("wb") as log:
            code = subprocess.run(
                [cli, "run", "inp.yaml"],
                cwd=stage,
                stdout=log,
                stderr=subprocess.STDOUT,
            ).returncode
        if code:
            raise RuntimeError(name, (stage / "cligen.log").read_text()[-600:])
    data = pq.read_table(out)
    assert data.schema.metadata[b"cligen.output_schema_version"] == b"2"
    x = data.to_pandas()
    source = pd.read_parquet(src)
    assert pd.DatetimeIndex(source.date).equals(CAL)
    for k, v in dict(
        year=CAL.year,
        month=CAL.month,
        day_of_month=CAL.day,
        precip_mm=source.ppt * 1.2,
        tmax_c=source.tmax,
        tmin_c=source.tmin,
        tdew_c=source.tdmean,
        wind_velocity_m_s=source.wind,
        wind_direction_deg=source.direction,
    ).items():
        np.testing.assert_array_equal(x[k], v)
    np.testing.assert_allclose(
        x.solar_langley_day, source.soltotal * 1e6 / 41840, rtol=1.0e-15, atol=0
    )
    assert x.source_observed.all()
    if "melodist_h4_v1" in SPEC:
        assert x.humidity_method.eq("melodist_h4_v1").all()
        assert x[["vpdmin_pa", "vpdmax_pa"]].isna().all().all()
        np.testing.assert_array_equal(x.rhmin_pct, source.rhmin)
        np.testing.assert_array_equal(x.rhmax_pct, source.rhmax)
    else:
        assert x.humidity_method.eq("linear_vpd_v1").all()
        np.testing.assert_array_equal(x.vpdmin_pa, source.vpdmin * 100)
        np.testing.assert_array_equal(x.vpdmax_pa, source.vpdmax * 100)
        assert x[["rhmin_pct", "rhmax_pct"]].isna().all().all()
    assert x.duration_h[x.precip_mm > 0].gt(0).all()
    target = root / "climate" / f"{name}.cli.parquet"
    if not target.exists():
        shutil.copyfile(out, target)
    assert digest(target) == digest(out)
    check = subprocess.check_output([forest, "forcing", target])
    z = pd.read_csv(io.BytesIO(check), engine="pyarrow")
    assert pd.DatetimeIndex(pd.to_datetime(z[["year", "month", "day"]])).equals(CAL)
    np.testing.assert_array_equal(z.precip_m, x.precip_mm * 0.001)
    np.testing.assert_array_equal(z.duration_s, x.duration_h.clip(upper=23.999) * 3600)
    return dict(
        diagnostics=len((stage / "cligen.log").read_text().splitlines()),
        file=target.name,
        sha256=digest(target),
        days=len(x),
        wet_days=(x.precip_mm > 0).sum(),
        duration_caps=(x.duration_h > 23.999).sum(),
        precip_mm=x.precip_mm.sum(),
        size=target.stat().st_size,
    )


if __name__ == "__main__":
    root, cli, forest = map(lambda x: Path(x).resolve(), sys.argv[1:4])
    (root / "climate").mkdir(exist_ok=True)
    names = sys.argv[4:] or ["pw0"] + [f"p{i}" for i in range(1, 602)]
    jobs = [
        (name, root / f"inputs/{name}.prn.parquet", root, cli, forest) for name in names
    ]
    with ThreadPoolExecutor(3) as pool:
        rows = []
        for i, r in enumerate(pool.map(generate, jobs)):
            rows.append(r)
            if i % 25 == 0:
                print(i, r, flush=True)
    if len(rows) == 602:
        pd.DataFrame(rows).to_csv(
            root / "manifest.csv", float_format="%.10g", index=False
        )
        print(pd.DataFrame(rows).sum(numeric_only=True))

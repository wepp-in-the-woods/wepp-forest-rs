"""Generate small paired software fixtures with the cligen-rs v2 writer."""

import datetime
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


def write(cligen, target, work):
    station = cligen / "fixtures/mt-wilson-ca/ca046006.par"
    shutil.copyfile(station, work / "station.par")
    weather = Path("examples/run-files/p1.cli").read_text().splitlines()[15:380]
    rows = [list(map(float, row.split())) for row in weather]
    assert len(rows) == 365
    # Preserve the example's annual pattern, with an isothermal winter
    # storm for an independent phase check and one sub-text trace.
    rows[0][7:9] = [-1.0, -1.0]
    rows[0][12] = -6.0
    rows[2][3] = 0.02
    date = datetime.date(2021, 1, 1)
    table = pa.table(
        {
            "date": [date + datetime.timedelta(i) for i in range(365)],
            "measured": [False] + [True] * 364,
            **{
                k: [row[i] for row in rows]
                for i, k in [
                    (3, "precip"),
                    (7, "max"),
                    (8, "min"),
                    (9, "solar"),
                    (10, "speed"),
                    (11, "direction"),
                    (12, "dew"),
                ]
            },
            "rh_low": [30.0] * 365,
            "rh_high": [90.0] * 365,
            "vpd_low": [0.0] * 365,
            "vpd_high": [10.0] * 365,
        }
    )
    pq.write_table(table, work / "input.parquet")
    for name, method, pair in [
        ("h4", "melodist_h4_v1", "rhmin_pct: rh_low\n    rhmax_pct: rh_high"),
        ("vpd", "linear_vpd_v1", "vpdmin_pa: vpd_low\n    vpdmax_pa: vpd_high"),
    ]:
        (work / "inp.yaml").write_text(f"""cligen_runspec: 1
station: {{par: station.par}}
mode: observed
generation_profile: observed_parquet_v1
observed:
  location: {{latitude_deg: 40.27, longitude_deg: -105.83, elevation_m: 2554.25}}
  parquet: input.parquet
  source: synthetic
  calendar: masked_gregorian_v1
  humidity: {method}
  columns:
    date: date
    source_observed: measured
    precip_mm: precip
    tmax_c: max
    tmin_c: min
    tdew_c: dew
    solar_langley_day: solar
    wind_velocity_m_s: speed
    wind_direction_deg: direction
    {pair}
output: {{cli: {name}.cli, parquet: {name}.cli.parquet}}
""")
        subprocess.run(
            [cligen / "target/debug/cligen", "run", "inp.yaml"], cwd=work, check=True
        )
        file = work / f"{name}.cli.parquet"
        print(hashlib.sha256(file.read_bytes()).hexdigest(), file.name)
        shutil.copyfile(file, target / file.name)


if __name__ == "__main__":
    out = Path(sys.argv[2])
    out.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        write(Path(sys.argv[1]).resolve(), out, Path(tmp))
